import unittest
from trustmesh.streams import compare


class PolicyStreams(unittest.TestCase):
    def test_pairs(self):
        report = compare(3, 4)
        self.assertEqual(report, compare(3, 4))
        for row in report.values():
            for name in ("adaptive","lifetime"):
                counts = row[name]
                self.assertEqual(counts["wrong"], 0)
                self.assertEqual(counts["correct"]+counts["withheld"], 12)
                self.assertLessEqual(counts["attempts"], 12+counts["first_errors"])
            self.assertEqual(len(row["pairs"]), 3)
