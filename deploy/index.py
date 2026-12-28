"""Stateless Vercel adapter. Replay bounded inputs, never accept scores or receipts."""
import json
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

from app import Handler, Run, SCENARIOS, Task, parse_rows, interpret, Clarify, next_case
from trustmesh.dataset import CSVRun, read_csv, preview
from trustmesh.runtime import TERMINAL


def sales(events):
    if not isinstance(events, list) or len(events) > 100:
        raise ValueError
    run = Run()
    for i, (path, body) in enumerate(events):
        parts = path.split('/')
        if not i and len(parts) == 3 and parts[0] == 'reset' and parts[1] in SCENARIOS:
            kwargs = {}
            if isinstance(body, list):
                kwargs.update(rows=parse_rows(body), task=Task())
            elif body:
                if not isinstance(body, str) or len(body) > 1024:
                    raise ValueError
                kwargs.update(task=interpret(body))
            run = Run(parts[1], retries=int(parts[2] == '1'), **kwargs)
        elif path == 'step':
            run.step()
        elif path == 'stop':
            run.stop()
        elif len(parts) == 2 and parts[0] == 'next':
            run = next_case(run, parts[1])
        else:
            raise ValueError
    return run


def dataset(payload, history, steps):
    names, rows = read_csv(payload)
    if not history:
        return preview(names, rows)
    if not isinstance(history, list) or len(history) > 10:
        raise ValueError('Reopen the file after ten questions to start a fresh history.')
    registry = None
    for i, (question, scenario) in enumerate(history):
        if not isinstance(question, str) or len(question) > 300:
            raise ValueError
        run = CSVRun(names, rows, question, scenario=scenario, registry=registry)
        if i + 1 < len(history):
            run.finish()
            registry = run.reg
    for _ in range(min(steps, 15)):
        if run.state in TERMINAL:
            break
        run.step()
    if run.state in TERMINAL:
        return run.response()
    return dict(pending=True, progress={'DISCOVER':'Finding an analyst', 'WORK':'Computing the result'}.get(run.state,'Checking the answer'))


class handler(Handler):
    def do_GET(self):
        self.path = parse_qs(urlsplit(self.path).query).get('route', [''])[0]
        if not self.path.startswith('/replay/'):
            return self.send_error(404)
        super().do_GET()

    def do_POST(self):
        if self.headers.get('X-TrustMesh') != 'local':
            return self.send_error(403)
        self.path = parse_qs(urlsplit(self.path).query).get('route', [''])[0]
        if self.path.startswith(('/proof/', '/trial/')):
            return super().do_POST()
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= (1100000 if self.path == '/csv' else 16384):
                return self.send_error(413)
            raw = self.rfile.read(size)
            if self.path == '/csv':
                meta, payload = raw.split(b'\n', 1)
                questions, steps = json.loads(meta)
                result = dataset(payload, questions, int(steps))
                return self.reply(json.dumps(result).encode())
            if self.path != '/sales':
                return self.send_error(404)
            run = sales(json.loads(raw))
        except Clarify as err:
            return self.reply(json.dumps(dict(clarify=str(err))).encode())
        except (ValueError, TypeError, AttributeError, KeyError, RecursionError) as err:
            return self.reply(json.dumps(dict(error=str(err) or 'Invalid input. Start a new run.')).encode())
        original = self.server
        try:
            self.server = SimpleNamespace(model=None, run=run)
            self.path = '/state'
            super().do_POST()
        finally:
            self.server = original
