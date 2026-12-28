import unittest
from unittest.mock import Mock, patch

from trustmesh.dataset import analyze, preview, read_csv


class DatasetTest(unittest.TestCase):
    def setUp(self):
        self.data = read_csv(b'Region,Revenue,Units\r\nWest,"$1,234.50",5\r\nEast,0.10,2\r\n'
                             b'East,0.20,1\r\nWest,,3\r\nNorth,-1,2')

    def ask(self, question, model=None):
        return analyze(*self.data, question, model)

    def test_questions_use_headers(self):
        for question in preview(*self.data)["questions"]:
            self.assertTrue(self.ask(question)["results"])
        self.assertEqual(self.ask("How many rows are there?")["results"], [["", "5", 5]])
        self.assertEqual(self.ask("Count Revenue")["results"], [["", "4", 4]])
        self.assertEqual(self.ask("What is the minimum Revenue?")["results"][0][1], "-1")
        self.assertEqual(self.ask("Maximum units")["results"][0][1], "5")

    def test_group_rank_and_filter(self):
        self.assertEqual(self.ask("Sum Revenue where Region = east")["results"], [["", "0.3", 2]])
        self.assertEqual(self.ask("Which Region had the lowest total Units?")["results"][0][0], "North")
        self.assertEqual(self.ask("Which Region has the highest average Revenue?")["results"][0][0], "West")
        data = self.ask("Average revenue for each region")
        self.assertEqual(data["skipped"], 1)
        self.assertEqual(data["results"][1], ["East", "0.15", 2])
        self.assertEqual(self.ask("Count rows where Region is missing")["results"], [["", "0", 0]])

    def test_bom_delimiters_and_units(self):
        for sep in [";", "\t", ","]:
            names, rows = read_csv(("\ufeffTeam" + sep + "mass_kg\nA" + sep + "42").encode())
            self.assertEqual(analyze(names, rows, "Average mass by team")["results"], [["A", "42", 1]])

    def test_invalid_input(self):
        for payload in [b"", b"\xff", b"a,a\n1,2", b"a,b\n1", b"a,b", b"a,\n1,2",
                        b"name\n" + b"X\n"*50001]:
            with self.assertRaises(ValueError):
                read_csv(payload)
        for q in ["Revenue", "Count unknown", "Average Region", "Sum Revenue by Unknown",
                  "Sum Revenue for 2020", "Median Revenue", "Total Revenue and Units",
                  "Sum Revenue where Region = none", "Average Revenue above 10"]:
            with self.assertRaises(ValueError, msg=q):
                self.ask(q)

    def test_sql_mismatch_withholds(self):
        with patch("trustmesh.dataset.verify", return_value={}):
            with self.assertRaisesRegex(ValueError, "withheld"):
                self.ask("Sum Revenue")

    def test_explicit_wording_wins(self):
        model = Mock()
        model.choose.return_value = "count"
        result = self.ask("Average Revenue where Region = East", model)
        self.assertEqual(result["operation"], "average")
        self.assertEqual(result["inference"]["choice"], "count")
        self.assertNotIn("East", str(model.choose.call_args))
        model.choose.return_value = "maximum"
        self.assertEqual(self.ask("Peak Revenue", model)["operation"], "maximum")

    def test_quoted_and_missing(self):
        data = read_csv(b'City,Sales\n"York, PA",17\nA,NA\nB,NULL')
        result = analyze(*data, "Sum Sales by City")
        self.assertEqual(result["results"], [["York, PA", "17", 1]])
        self.assertEqual(result["skipped"], 2)

    def test_precision_limits(self):
        for v in ["999999999999999999999", "0.0000000000001", "1,20", "1e9"]:
            with self.assertRaises(ValueError):
                analyze(["Amount"], [(v,)], "Sum Amount")
