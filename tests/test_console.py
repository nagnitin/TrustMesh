import json
import threading
import unittest
from http.client import HTTPConnection
from app import server


class Console(unittest.TestCase):
    def setUp(self):
        self.http = server(0)
        self.addCleanup(self.http.server_close)
        thread = threading.Thread(target=self.http.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(self.http.shutdown)

    def post(self, path, expected=200, body=None):
        conn = HTTPConnection("127.0.0.1", self.http.server_port, timeout=3)
        try:
            conn.request("POST", path, body=body, headers={"X-TrustMesh": "local"})
            response = conn.getresponse()
            self.assertEqual(response.status, expected)
            if expected == 200:
                return json.loads(response.read())
        finally:
            conn.close()

    def test_history_and_reset(self):
        start = self.post("/reset/bad-work/1")
        self.post("/next/standard", 409)
        for _ in range(6):
            result = self.post("/step")
        self.assertEqual(result["state"], "ACCEPTED")
        self.assertEqual(result["decisions"][1]["without"]["Iris"]["name"], "Vega")
        self.assertIn(dict(source="Atlas", target="Orion", count=1), result["edges"])
        follow = self.post("/next/refunds")
        self.assertEqual(follow["preview"]["selected"]["winner"]["name"], "Orion")
        self.post("/stop")
        self.post("/next/refunds", 409)
        fresh = self.post("/reset/bad-work/1")
        self.assertEqual(start["edges"], fresh["edges"])
        self.assertEqual(start["preview"], fresh["preview"])

    def test_ask(self):
        initial = self.post("/reset/normal/1", body="Total sales week 2?")
        self.assertEqual(initial["task"]["kind"], "total")
        self.assertIn("clarify", self.post("/reset/normal/1", body="Total sales?"))
        self.assertEqual(self.post("/state")["run"], initial["run"])
        for _ in range(3):
            final = self.post("/step")
        self.assertEqual(final["output"]["amount"], 195000)
        self.assertEqual(self.post("/next/standard")["task"], initial["task"])
