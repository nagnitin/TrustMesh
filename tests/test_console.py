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

    def test_trial_is_repeatable_and_isolated(self):
        before = self.post("/reset/bad-work/1")
        trial = self.post("/trial/specialists/2026")
        self.assertEqual(trial, self.post("/trial/specialists/2026"))
        self.assertEqual(trial["tasks"], 20)
        self.assertEqual([trial[k]["correct"] for k in ("lifetime", "adaptive")], [19, 20])
        self.assertEqual(self.post("/state")["state"], before["state"])
        for invalid in ["unknown/1", "uniform/-1", "reversal/1000000"]:
            self.post("/trial/" + invalid, 400)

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

    def test_edit_ledger(self):
        start = self.post("/state")
        values = [v for row in start["rows"] for v in row[3:]]
        values[2] = 10025
        for payload, status in [(values[:-1],400), ([-1]+values[1:],400),
                                ([True]+values[1:],400), (values,200)]:
            with self.subTest(payload=payload):
                conn = HTTPConnection("127.0.0.1", self.http.server_port, timeout=3)
                try:
                    conn.request("POST", "/reset/normal/1", body=json.dumps(payload),
                                 headers={"X-TrustMesh":"local","Content-Type":"application/json"})
                    result = conn.getresponse()
                    self.assertEqual(result.status, status)
                    result.read()
                finally:
                    conn.close()
                if status == 400:
                    self.assertEqual(self.post("/state")["run"], start["run"])
        for _ in range(3):
            data = self.post("/step")
        self.assertNotEqual(start["input_digest"], data["input_digest"])
        self.assertEqual(data["output"]["store"], "A")
        self.assertEqual(data["output"]["drop"], 99975)

    def test_ask(self):
        initial = self.post("/reset/normal/1", body="Total sales week 2?")
        self.assertEqual(initial["task"]["kind"], "total")
        self.assertIn("clarify", self.post("/reset/normal/1", body="Total sales?"))
        self.assertEqual(self.post("/state")["run"], initial["run"])
        for _ in range(3):
            final = self.post("/step")
        self.assertEqual(final["output"]["amount"], 195000)
        self.assertEqual(self.post("/next/standard")["task"], initial["task"])
