import unittest
from dataclasses import replace
from trustmesh.circles import fixture
from trustmesh.sales import SALES, analyze, audit, validate


class Core(unittest.TestCase):
    def test_sales(self):
        validate(SALES)
        self.assertEqual(analyze(SALES), audit(SALES))
        self.assertEqual(analyze(SALES)["drop"], 50000)
        self.assertEqual(analyze(SALES, True)["drop"], 30000)
        self.assertEqual(audit(SALES)["store"], "C")

    def test_boundary(self):
        rows = (("x","A",1,10,0), ("y","A",2,10,0))
        self.assertEqual(audit(rows)["store"], "NO_DECLINE")
        with self.assertRaises(ValueError):
            validate(rows[:1])
        with self.assertRaises(ValueError):
            validate(rows + rows)
        rows += (("a","B",1,30,0), ("b","B",2,30,10))
        self.assertEqual(analyze(rows)["store"], "B")
        self.assertEqual(analyze(rows, True)["store"], "NO_DECLINE")
        self.assertEqual(audit(rows), analyze(rows))

    def test_paths(self):
        r = fixture()
        self.assertEqual(r.discover()["winner"]["name"], "Nova")
        self.assertEqual(r.discover(False)["winner"]["name"], "Vega")
        self.assertEqual(r.discover(floor=2)["winner"]["path"], ["Atlas","Iris","Orion"])
        r.profiles["Nova"] = replace(r.profiles["Nova"], permission="read")
        self.assertEqual(r.discover()["winner"]["name"], "Orion")
        del r.receipts["bridge"]
        self.assertEqual(r.discover()["winner"]["name"], "Vega")
        self.assertEqual(r.discover(floor=4)["winner"]["name"], "Orion")
        self.assertEqual(r.discover(floor=4, blocked={"Orion"})["winner"]["name"], "Luna")

