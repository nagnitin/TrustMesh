"""Loopback-only console for one local operator. No external requests."""
import json
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from trustmesh.outages import compare_routes, FAULTS, LAYOUTS
from trustmesh.sales import SALES
from trustmesh.learning import next_case
from trustmesh.intent import interpret, Clarify, Task
from trustmesh.runtime import Run, SCENARIOS

ROOT = Path(__file__).resolve().parent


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
        elif path in ("/simple.js", "/simple.css", "/mesh.js", "/mesh.css", "/lab.js", "/playback.js", "/outages.js", "/outages.css"):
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

    def do_POST(self):
        if self.headers.get("X-TrustMesh") != "local":
            return self.send_error(403)
        parts = self.path.split("/")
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
                    if not isinstance(fields, list) or len(fields) != 12 or any(
                            type(v) is not int or not 0 <= v <= 99999999 for v in fields):
                        raise ValueError
                    rows = tuple((*row[:3], fields[2*i], fields[2*i+1])
                                 for i, row in enumerate(SALES))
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
        elif not self.path.startswith(("/reset/", "/next/")) and self.path != "/state":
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
        self.reply(json.dumps(dict(**r.trace(), rows=r.rows, profiles=profiles, edges=edges, preview=preview)).encode())


def server(port=8768):
    httpd = HTTPServer(("127.0.0.1", port), Handler)
    httpd.run = Run()
    return httpd


if __name__ == "__main__":
    with server() as httpd:
        print("TrustMesh at http://127.0.0.1:8768", flush=True)
        httpd.serve_forever()
