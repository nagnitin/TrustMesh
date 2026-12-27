import unittest
from dataclasses import replace
from trustmesh.intent import Task
from trustmesh.runtime import Run
from trustmesh.sales import SALES, audit


class Autonomy(unittest.TestCase):
    def test_choice_and_fallback(self):
        for kind in ("decline", "growth", "leader", "refunds", "total", "refund_total"):
            task = Task(kind, 0 if kind in ("decline","growth") else 2)
            run = Run("bad-work", task=task).finish()
            first, second = run.decisions
            self.assertEqual(first["plan"]["source"], "refund-ledger" if task.refund_metric else "net-ledger")
            self.assertEqual(second["plan"]["source"], "split-ledgers")
            self.assertIn("weekly reconciliation", second["plan"]["checks"])
            self.assertEqual(run.output, audit(SALES, task))
        r = Run(rows=[(*row[:4], 0) for row in SALES]).finish()
        self.assertEqual(r.plan.source, "gross-ledger")

    def test_route_around_missing_tool(self):
        r = Run("tool-gap").finish()
        self.assertEqual(r.worker, "Orion")
        self.assertEqual(r.attempt, 1)
        self.assertIn("missing", r.decisions[0]["selected"]["excluded"]["Nova"])
        self.assertEqual(r.reg.score("Nova"), 10/11)

    def test_no_recovery_tool(self):
        r = Run("bad-work")
        for name, p in r.reg.profiles.items():
            r.reg.profiles[name] = replace(p, tools=("net-ledger",))
        self.assertEqual(r.finish().state, "ABSTAINED")
        self.assertEqual(r.attempt, 1)
        self.assertIsNone(r.output)

    def test_review_ownership(self):
        r = Run("fake-reviews").finish()
        events = [e for e in r.events if e["kind"] == "Unbacked review refused"]
        self.assertEqual(len(events), 2)
        for e in events:
            self.assertEqual(r.reg.profiles[e["target"]].owner, r.reg.profiles[e["test_actor"]].owner)
            self.assertEqual((e["before"], e["after"]), (.5,.5))
        self.assertEqual(r.reg.history("Luna","net-sales"), [])

    def test_plan_bound_to_signature(self):
        r = Run()
        r.step()
        r.step()
        r.packet[0]["assignment"]["plan"]["source"] = "gross-ledger"
        self.assertEqual(r.finish().state, "ABSTAINED")
