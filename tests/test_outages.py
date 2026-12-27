import json
from pathlib import Path
import unittest
from trustmesh.outages import compare_routes, sweep


class Outages(unittest.TestCase):
    def test_reproduce(self):
        grid = sweep()
        self.assertEqual(grid, json.loads(Path("evidence/outages.json").read_text()))
        hit = [r for r in grid["feed"]["rows"] if r["fault"] == r["layout"][0]]
        self.assertEqual(len(hit), 16)
        self.assertEqual([sum(r[p]["accepted"] for r in hit)
                          for p in ("owner", "diagnosed")], [8, 14])
        for row in grid["double"]["rows"]:
            self.assertEqual(row["diagnosed"], row["owner"])

    def test_same_observation_different_causes(self):
        outage = compare_routes("AABB", "A", True)
        mimic = compare_routes("AABB", "~NV", True)
        for results in (outage, mimic):
            run = results["diagnosed"]
            self.assertEqual(run["decisions"][1]["feed"], "B")
            self.assertEqual(run["events"][1]["amount"], 30000)
            self.assertEqual(run["decisions"][1]["selected"]["winner"]["name"], "Vega")
        self.assertEqual(outage["diagnosed"]["state"], "ACCEPTED")
        self.assertEqual(mimic["diagnosed"]["state"], "ABSTAINED")
        self.assertEqual(mimic["owner"]["state"], "ACCEPTED")

    def test_non_refund_error(self):
        runs = compare_routes("AABB", "NV")
        self.assertFalse(runs["diverse"]["accepted"])
        self.assertEqual(runs["diagnosed"]["route"], ["Nova", "Orion"])
        self.assertTrue(runs["diagnosed"]["accepted"])
