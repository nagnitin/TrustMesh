"""Loopback-only console for one local operator. No external requests."""
import json
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlsplit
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
        elif path == "/summary":
            self.reply((ROOT/"evidence"/"summary.json").read_bytes())
        elif path == "/trace":
            self.reply(json.dumps(self.server.run.trace()).encode())
        else:
            self.send_error(404)

    def do_POST(self):
        if self.headers.get("X-TrustMesh") != "local":
            return self.send_error(403)
        parts = self.path.split("/")
        if len(parts) == 4 and parts[1] == "reset" and parts[2] in SCENARIOS:
            self.server.run = Run(parts[2], retries=int(parts[3] == "1"))
        r = self.server.run
        if self.path == "/step":
            r.step()
        elif self.path == "/stop":
            r.stop()
        elif not self.path.startswith("/reset/") and self.path != "/state":
            return self.send_error(404)
        profiles = [dict(name=n, **asdict(p), score=r.reg.score(n, p.skill),
                         count=len(r.reg.history(n, p.skill)))
                    for n, p in r.reg.profiles.items()]
        self.reply(json.dumps(dict(**r.trace(), profiles=profiles)).encode())


def server(port=8765):
    httpd = HTTPServer(("127.0.0.1", port), Handler)
    httpd.run = Run()
    return httpd


if __name__ == "__main__":
    with server() as httpd:
        print("TrustMesh at http://127.0.0.1:8765", flush=True)
        httpd.serve_forever()
