import csv
import json
import unittest
from pathlib import Path

from trustmesh.holdout import (FAULTS, LAYOUTS, PROFILES, TASKS, POLICIES,
                               corrupt, evaluate, ledger, summarize)
from trustmesh.sales import analyze
from trustmesh.validation import oracle


class ChallengeChecks(unittest.TestCase):
    def test_latent_targets(self):
        for profile in PROFILES:
            rows, net, refunds = ledger(profile, 99001)
            for task in TASKS:
                out = analyze(rows, task=task)
                self.assertEqual((out["store"], out[task.field]),
                                 oracle(f"{task.kind}:{task.week}", net, refunds))

    def test_isolated_views(self):
        rows, *_ = ledger("chain", 920)
        self.assertEqual(len(corrupt(rows, "duplicate")), len(rows)+1)
        for a, b in zip(rows, corrupt(rows, "partial")):
            self.assertEqual(b[4], a[4] if a[2] == 1 else 0)
        self.assertEqual(rows, corrupt(corrupt(rows, "week"), "week"))

    def test_published_grid(self):
        with open("evidence/holdout.csv", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), len(PROFILES)*len(LAYOUTS)*len(TASKS)*len(FAULTS))
        self.assertEqual(len({(r["seed"],r["task"],r["fault"]) for r in rows}), len(rows))
        self.assertEqual(summarize(rows), json.loads(Path("evidence/holdout.json").read_text()))
        for r in rows:
            for policy in POLICIES:
                self.assertIn(r[policy], ("verified", "withheld"))
                if r["fault"] in ("clean","both"):
                    self.assertEqual(r[policy], "verified" if r["fault"]=="clean" else "withheld")

    def test_fresh_replay(self):
        sample = list(evaluate(["kiosk"], ["AABB"], TASKS[:1]))
        self.assertEqual(len(sample), len(FAULTS))
        with open("evidence/holdout.csv", newline="") as f:
            saved = [r for r in csv.DictReader(f) if r["profile"] == "kiosk" and
                     r["layout"] == "AABB" and r["task"] == "decline:0"]
        self.assertEqual([{k:str(v) for k,v in r.items()} for r in sample], saved)
