import unittest
from trustmesh.evaluate import trials, summarize


class Benchmark(unittest.TestCase):
    def test_paired(self):
        data = list(trials(42, 5))
        self.assertEqual(len(data), 80)
        for a,b,c,d in zip(*[iter(data)]*4):
            self.assertEqual(a["first"], c["first"])
            self.assertEqual(b["first"], d["first"])
            self.assertNotEqual(a["first"], b["first"])
        for row in summarize(data):
            self.assertEqual(row["wrong"], 0)
            self.assertEqual(row["correct"] + row["abstained"], row["n"])
            if row["condition"] == "universal":
                self.assertEqual(row["correct"], 0)
            elif row["policy"] in ("C", "D"):
                self.assertEqual(row["correct"], row["n"])
