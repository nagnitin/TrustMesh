"""Single-user loopback analyst. Only a public key crosses the startup pipe."""
import json
import subprocess
from pathlib import Path
import sys
import time
from http.client import HTTPConnection, HTTPException
from http.server import HTTPServer, BaseHTTPRequestHandler
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from .runtime import encode
from .intent import Task
from .plan import Plan
from .dataset import aggregate, packet_values


def solve(a, rows):
    t = a["task"]
    if a["skill"] == "csv-analysis":
        values, scale, selected, skipped = aggregate(rows,t["operation"],t["metric"],t["group"],t["condition"])
        return {"values":packet_values(values),"scale":scale,"selected":selected,"skipped":skipped}
    return Plan(**a["plan"]).execute(rows,Task(**t))


def serve(mode):
    key = Ed25519PrivateKey.generate()
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            if mode == "crash":
                sys.exit(2)
            if mode == "timeout":
                time.sleep(3)
            a, rows = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if mode == "replay":
                a["nonce"] = "old"
            body = dict(assignment=a,kind="result",payload=solve(a,rows))
            signer = Ed25519PrivateKey.generate() if mode == "wrong-key" else key
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"!" if mode == "malformed" else encode([body,signer.sign(encode(body)).hex()]))
    with HTTPServer(("127.0.0.1",0),Handler) as server:
        print(server.server_port,key.public_key().public_bytes_raw().hex(),flush=True)
        server.handle_request()


def request(run, mode):
    p = subprocess.Popen([sys.executable,"-m","trustmesh.remote",mode],
                         cwd=Path(__file__).resolve().parents[1],
                         stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
    try:
        from concurrent.futures import ThreadPoolExecutor
        pool = ThreadPoolExecutor(1)
        port,key = pool.submit(p.stdout.readline).result(timeout=8).decode().split()
        run.pinned[run.worker] = Ed25519PublicKey.from_public_bytes(bytes.fromhex(key))
        owner = run.reg.profiles[run.worker].owner
        if run.owners.issue(owner,run.worker,run.pinned[run.worker]) != "certified":
            return "unknown owner"
        run.keys.pop(run.worker,None)
        conn = HTTPConnection("127.0.0.1",int(port),timeout=run.remote_timeout)
        try:
            conn.request("POST","/",encode([run.assignment,run.rows]))
            body,sig = json.loads(conn.getresponse().read())
            if not isinstance(body,dict) or not isinstance(body.get("payload"),dict):
                raise ValueError
            return body,bytes.fromhex(sig)
        finally:
            conn.close()
    except TimeoutError:
        return "timeout"
    except (OSError,HTTPException):
        return "disconnected"
    except (ValueError,TypeError):
        return "malformed"
    finally:
        if p.poll() is None:
            p.kill()
        p.wait()
        pool.shutdown()
        p.stdout.close()


if __name__ == "__main__":
    serve(sys.argv[1])
