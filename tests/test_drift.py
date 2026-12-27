import unittest
from trustmesh.drift import experiment


class Shift(unittest.TestCase):
    def test_change(self):
        for window in (None, 5):
            rows = experiment(window)
            self.assertTrue(all(x["first_ok"] for x in rows[:20]))
            self.assertFalse(rows[20]["first_ok"])
            self.assertTrue(all(x["final"] == "ACCEPTED" for x in rows))
            self.assertEqual(rows[-1]["chosen"], "Peer")
