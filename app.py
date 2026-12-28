"""Loopback-only console for one local operator. No external requests."""
import json
import threading
from secrets import token_hex
from trustmesh.local import startup, decide, NAME, TASKS
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from hashlib import sha256
from urllib.parse import urlsplit, unquote
from trustmesh.dataset import CSVJob, LIMIT
from trustmesh.outages import compare_routes, FAULTS, LAYOUTS
from trustmesh.sales import SALES
from trustmesh.streams import schedule, stream
from trustmesh.learning import next_case
from trustmesh.intent import interpret, Clarify, Task
from trustmesh.runtime import Run, SCENARIOS

ROOT = Path(__file__).resolve().parent


class PlanningJob:
    def __init__(self, model, question, rows):
        self.id = token_hex(12)
        self.rows = rows
        self.cancel = threading.Event()
        self.result = None
        self.thread = threading.Thread(target=self.compute, args=(model, question), daemon=True)
        self.thread.start()

    def compute(self, model, question):
        try:
            self.result = decide(model, question, self.rows, self.cancel.is_set)
        except Clarify as error:
            self.result = {"clarify": str(error)}
        except Exception:
            self.result = {"clarify": "Local model unavailable. Turn off Qwen to use basic analysis."}


def parse_rows(fields):
    if not isinstance(fields, list) or len(fields) != 12 or any(
            type(v) is not int or not 0 <= v <= 99999999 for v in fields):
        raise ValueError
    return tuple((*row[:3], fields[2*i], fields[2*i+1]) for i, row in enumerate(SALES))


class Handler(BaseHTTPRequestHandler):
    def reply(self, data, mime="application/json"):
        self.send_response(200)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/":
            self.reply((ROOT/"console.html").read_bytes(), "text/html")
        elif path in ("/studio.jpg", "/manrope.woff2"):
            payload = (ROOT / "assets" / path[1:]).read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "image/jpeg" if path.endswith(".jpg") else "font/woff2")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        elif path in ("/dataset.js", "/glass.js", "/glass.css", "/foundation.css", "/simple.js", "/simple.css", "/mesh.js", "/mesh.css", "/lab.js", "/playback.js", "/outages.js", "/outages.css"):
            self.reply((ROOT/path[1:]).read_bytes(), "text/javascript" if path.endswith(".js") else "text/css")
        elif path == "/holdout":
            self.reply((ROOT/"evidence"/"holdout.json").read_bytes())
        elif path == "/outages":
            self.reply((ROOT/"evidence"/"outages.json").read_bytes())
        elif path.startswith("/replay/"):
            parts = path.split("/")
            if len(parts) != 4 or parts[2] not in LAYOUTS or parts[3] not in FAULTS:
                return self.send_error(404)
            self.reply(json.dumps(compare_routes(*parts[2:], traces=True)).encode())
        elif path == "/streams":
            self.reply((ROOT/"evidence"/"streams.json").read_bytes())
        elif path == "/validation":
            self.reply((ROOT/"evidence"/"validation.json").read_bytes())
        elif path == "/learning":
            self.reply((ROOT/"evidence"/"learning.json").read_bytes())
        elif path == "/summary":
            self.reply((ROOT/"evidence"/"summary.json").read_bytes())
        elif path == "/trace":
            self.reply(json.dumps(dict(**self.server.run.trace(), rows=self.server.run.rows)).encode())
        else:
            self.send_error(404)

    def csv_request(self):
        token = self.headers.get("X-CSV-ID", "")
        if len(token) != 32 or any(c not in "0123456789abcdef" for c in token):
            return self.send_error(400)
        current, job = self.server.csv_job
        session, digest, registry = self.server.csv_session
        if self.path == "/csv/close":
            if session == token:
                self.server.csv_session = (None, None, None)
                if job:
                    job.stop()
                    self.server.csv_job = (None, None)
            return self.reply(b'{"closed":true}')
        if self.path == "/csv":
            try:
                size = int(self.headers.get("Content-Length", 0))
            except ValueError:
                return self.send_error(400)
            if not 0 < size <= LIMIT:
                return self.send_error(413)
            question = self.headers.get("X-Question")
            if question is not None:
                question = unquote(question)
            model = self.server.model if self.headers.get("X-Model") == "yes" else None
            if self.headers.get("X-Model") == "yes" and not model:
                return self.send_error(409)
            payload = self.rfile.read(size)
            scenario = self.headers.get("X-Scenario", "normal")
            fingerprint = sha256(payload).digest()
            if question is None:
                registry = None
                self.server.csv_session = (token, fingerprint, None)
            elif (not registry or session != self.headers.get("X-CSV-Session")
                  or digest != fingerprint):
                return self.reply(b'{"error":"This file session changed. Please reopen the CSV."}')
            if job:
                job.stop()
            self.server.csv_job = (token, CSVJob(payload, question, model, scenario, registry))
            return self.reply(b'{"pending":true}')
        if not job or token != current:
            return self.send_error(409)
        if self.path == "/csv/cancel":
            job.stop()
            self.server.csv_job = (None, None)
            return self.reply(b'{"cancelled":true}')
        if job.result is None:
            job.advance.set()
            return self.reply(json.dumps(dict(pending=True, progress=job.progress)).encode())
        if job.registry:
            self.server.csv_session = (session, digest, job.registry)
        self.server.csv_job = (None, None)
        return self.reply(json.dumps(job.result).encode())

    def do_POST(self):
        if self.headers.get("X-TrustMesh") != "local":
            return self.send_error(403)
        if self.path in ("/csv", "/csv/status", "/csv/cancel", "/csv/close"):
            return self.csv_request()
        if self.path.startswith("/proof/"):
            from trustmesh.proof import check
            try:
                return self.reply(json.dumps(check(self.path.split("/")[-1])).encode())
            except ValueError:
                return self.send_error(400)
        parts = self.path.split("/")
        if len(parts) == 4 and parts[1] == "trial":
            _, _, regime, seed = parts
            if (regime not in ("uniform", "specialists", "reversal") or
                    not seed.isascii() or not seed.isdigit() or len(seed) > 6):
                return self.send_error(400)
            world = list(schedule(int(seed), regime, 20))
            result = dict(seed=int(seed), condition=regime, tasks=len(world),
                          lifetime=stream(world, False), adaptive=stream(world, True))
            return self.reply(json.dumps(result).encode())
        if self.path == "/think":
            if self.server.model is None:
                return self.send_error(409)
            try:
                size = int(self.headers.get("Content-Length", 0))
                if not 0 < size <= 2048:
                    return self.send_error(413)
                data = json.loads(self.rfile.read(size))
                rows = parse_rows(data["fields"])
                question = data["question"]
            except (TypeError, KeyError, ValueError, RecursionError):
                return self.send_error(400)
            if self.server.job:
                self.server.job.cancel.set()
            self.server.job = PlanningJob(self.server.model, question, rows)
            return self.reply(json.dumps({"id": self.server.job.id}).encode())
        if len(parts) == 3 and parts[1] == "apply":
            job = self.server.job
            if not job or job.id != parts[2] or job.cancel.is_set():
                return self.send_error(409)
            if job.result is None:
                return self.reply(b'{"pending":true}')
            self.server.job = None
            if "clarify" in job.result:
                return self.reply(json.dumps(job.result).encode())
            self.server.run = Run(rows=job.rows, task=TASKS[job.result["task"]], inference=job.result)
        if self.path == "/stop" or self.path.startswith(("/reset/", "/next/")):
            if self.server.job:
                self.server.job.cancel.set()
                self.server.job = None
        if len(parts) == 4 and parts[1] == "reset" and parts[2] in SCENARIOS:
            try:
                size = int(self.headers.get("Content-Length", 0))
            except ValueError:
                return self.send_error(400)
            if not 0 <= size <= 1024:
                return self.send_error(413)
            task = self.server.run.task
            rows = SALES
            if size and self.headers.get_content_type() == "application/json":
                try:
                    fields = json.loads(self.rfile.read(size))
                    rows = parse_rows(fields)
                    task = Task()
                except (ValueError, UnicodeDecodeError, RecursionError):
                    return self.send_error(400)
            elif size:
                try:
                    task = interpret(self.rfile.read(size).decode("utf-8"))
                except (Clarify, UnicodeDecodeError) as exc:
                    return self.reply(json.dumps({"clarify": str(exc)}).encode())
            self.server.run = Run(parts[2], retries=int(parts[3] == "1"), task=task, rows=rows)
        if len(parts) == 3 and parts[1] == "next":
            try:
                self.server.run = next_case(self.server.run, parts[2])
            except ValueError:
                return self.send_error(409)
        r = self.server.run
        if self.path == "/step":
            r.step()
        elif self.path == "/stop":
            r.stop()
        elif not self.path.startswith(("/reset/", "/next/", "/apply/")) and self.path != "/state":
            return self.send_error(404)
        profiles = [dict(name=n, **asdict(p), score=r.reg.score(n, p.skill),
                         count=len(r.reg.history(n, p.skill)))
                    for n, p in r.reg.profiles.items()]
        for p in profiles:
            if p["skill"] != "net-sales":
                p["tools"] = []
        links = {}
        for receipt in r.reg.receipts.values():
            if receipt.passed and receipt.issuer in r.reg.profiles:
                pair = receipt.issuer, receipt.worker
                links[pair] = links.get(pair, 0) + 1
        edges = [dict(source=a, target=b, count=n) for (a,b), n in links.items()]
        preview = r.planner.snapshot(r.floor, r.blocked) if r.state == "DISCOVER" or not r.decisions else None
        self.reply(json.dumps(dict(**r.trace(), model=NAME if self.server.model else None, rows=r.rows, profiles=profiles, edges=edges, preview=preview)).encode())


def server(port=8768, model=None):
    httpd = HTTPServer(("127.0.0.1", port), Handler)
    httpd.model, httpd.job = model, None
    httpd.csv_session = (None, None, None)
    httpd.csv_job = (None, None)
    httpd.run = Run()
    return httpd


if __name__ == "__main__":
    with server(model=startup()) as httpd:
        print("TrustMesh at http://127.0.0.1:8768", flush=True)
        httpd.serve_forever()
