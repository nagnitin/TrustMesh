import json
import time
import unittest
from http.client import HTTPConnection
from threading import Thread
from unittest.mock import patch

from app import server
from trustmesh.dataset import CSVRun, read_csv


FILE = b"Region,Amount\nWest,12.75\nEast,3\nEast,4\nWest,\n"
QUERY = "Average Amount by Region"


class CSVNetworkTest(unittest.TestCase):
    def make(self, scenario="normal", registry=None, question=QUERY):
        return CSVRun(*read_csv(FILE), question, scenario=scenario, registry=registry)

    def test_attack_packets_never_produce_receipts(self):
        for scenario, count in [("impersonation", 1), ("fake-reviews", 2)]:
            run = self.make(scenario)
            initial = len(run.reg.receipts)
            run.finish()
            blocked = [e for e in run.events if "test_actor" in e]
            self.assertEqual(len(blocked), count)
            self.assertEqual(len(run.reg.receipts), initial+1)
            for e in blocked:
                self.assertEqual((e["actor_delta"],e["target_delta"]), (0,0))
            self.assertEqual(run.response()["results"], [["West","12.75",1],["East","3.5",2]])

    def test_bad_work_changes_next_assignment(self):
        run = self.make("bad-work").finish()
        self.assertEqual([d["selected"]["winner"]["name"] for d in run.decisions], ["Nova","Orion"])
        self.assertEqual(run.decisions[1]["selected"]["winner"]["path"], ["Atlas","Iris","Orion"])
        self.assertLess(run.reg.score("Nova"), 10/11)
        self.assertGreater(run.reg.score("Orion"), 5/6)
        self.assertEqual(self.make(registry=run.reg).finish().worker, "Orion")
        self.assertEqual(self.make().finish().worker, "Nova")
        self.assertEqual(run.response()["results"], self.make().finish().response()["results"])

    def test_repeated_recovery_keeps_owner_block(self):
        reg = None
        for query in (QUERY, "Maximum Amount", "Sum Amount", "Minimum Amount",
                      "Count rows where Region = X", "Sum Amount where Region = East"):
            run = self.make("bad-work", reg, query).finish()
            reg = run.reg
            self.assertEqual(run.state, "ACCEPTED")
            owners = {reg.profiles[d["selected"]["winner"]["name"]].owner for d in run.decisions}
            self.assertEqual(len(owners), 2)
            self.assertEqual(run.response()["results"], self.make(question=query).finish().response()["results"])

    def test_withhold_after_two_failures(self):
        with patch("trustmesh.dataset.verify", return_value={}):
            run = self.make().finish()
        self.assertEqual(run.attempt, 2)
        self.assertIsNone(run.output)
        self.assertNotIn("results", run.response())

    def test_stop_and_file_binding(self):
        with server(0) as http:
            Thread(target=http.serve_forever, daemon=True).start()
            def post(path, token, body=None, **headers):
                conn = HTTPConnection("127.0.0.1", http.server_port, timeout=5)
                try:
                    conn.request("POST", "/csv"+path, body, {"X-TrustMesh":"local","X-CSV-ID":token,**headers})
                    response = conn.getresponse()
                    self.assertEqual(response.status, 200)
                    return json.loads(response.read())
                finally:
                    conn.close()
            try:
                session, token = "a"*32, "b"*32
                post("", session, FILE)
                for _ in range(100):
                    if not post("/status",session).get("pending"):
                        break
                    time.sleep(.01)
                registry = http.csv_session[2]
                baseline = registry.receipts.copy()
                args = {"X-Question":QUERY,"X-Scenario":"bad-work","X-CSV-Session":session}
                self.assertIn("error",post("",token,FILE+b"West,4\n",**args))
                post("",token,FILE,**args)
                for _ in range(100):
                    if "replacement" in post("/status",token).get("progress",""):
                        break
                    time.sleep(.01)
                else:
                    self.fail("No recovery stage")
                post("/cancel",token)
                self.assertEqual(http.csv_session[2].receipts,baseline)
                post("/close",session)
                self.assertIsNone(http.csv_session[2])
            finally:
                http.shutdown()
