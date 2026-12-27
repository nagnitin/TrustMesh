import unittest
from dataclasses import replace
from trustmesh.runtime import Run


class Workflow(unittest.TestCase):
    def test_recovery(self):
        r = Run("bad-work").finish()
        self.assertEqual(r.output["drop"], 50000)
        self.assertEqual([d["selected"]["winner"]["name"] for d in r.decisions],
                         ["Nova-Test", "Orion"])
        self.assertEqual(r.decisions[0]["global_policy"]["winner"]["name"], "Vega")
        self.assertEqual(r.reg.score("Nova-Test"), 10/12)
        self.assertEqual(r.reg.score("Orion"), 6/7)
        self.assertEqual(r.decisions[0]["selected"]["winner"]["score"], 10/11)
        self.assertEqual(Run("bad-work", retries=0).finish().state, "ABSTAINED")

    def test_abstain(self):
        r = Run("all-fail").finish()
        self.assertEqual((r.attempt, r.state, r.output), (2, "ABSTAINED", None))
        r = Run()
        r.reg.profiles["Sentinel"] = replace(r.reg.profiles["Sentinel"], owner="Nova")
        self.assertEqual(r.finish().state, "ABSTAINED")

    def test_attacks(self):
        for scenario, count in [("impersonation", 1), ("fake-reviews", 2)]:
            r = Run(scenario)
            initial = r.reg.receipts.copy()
            r.step()
            r.step()
            self.assertEqual(initial, r.reg.receipts)
            self.assertEqual(len([e for e in r.events if e.get("actor_delta")==0]), count)
            self.assertEqual(r.finish().state, "ACCEPTED")

    def test_cancel_and_replay(self):
        r = Run()
        r.step()
        r.step()
        r.stop()
        self.assertFalse(r.authorized("Nova", "result", r.packet))
        self.assertEqual(r.finish().state, "STOPPED")
        self.assertIsNone(r.output)
        self.assertEqual(r.reg.score("Nova"), 10/11)
        r = Run()
        r.step()
        r.step()
        self.assertTrue(r.authorized("Nova", "result", r.packet))
        self.assertFalse(r.authorized("Nova", "result", r.packet))

    def test_tampered_result(self):
        r = Run()
        r.step()
        r.step()
        r.packet[0]["payload"]["drop"] = 1
        self.assertEqual(r.finish().state, "ABSTAINED")
        self.assertEqual(r.reg.score("Nova"), 10/11)
