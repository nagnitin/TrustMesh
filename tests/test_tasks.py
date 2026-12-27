import unittest
from trustmesh.intent import Task, interpret, Clarify
from trustmesh.sales import SALES, analyze, audit
from trustmesh.runtime import Run
from trustmesh.validation import evaluate
from trustmesh.learning import next_case


class Tasks(unittest.TestCase):
    def test_answers(self):
        for kind, week, store, value in [
            ("decline",0,"C",50000), ("growth",0,"NO_GROWTH",0),
            ("leader",1,"B",120000), ("leader",2,"B",95000),
            ("total",1,"ALL",290000), ("total",2,"ALL",195000),
            ("refunds",1,"A",10000), ("refunds",2,"A",20000),
            ("refund_total",1,"ALL",10000), ("refund_total",2,"ALL",40000)
        ]:
            with self.subTest(kind=kind, week=week):
                plan = Task(kind, week)
                answer = analyze(SALES, task=plan)
                self.assertEqual(answer, audit(SALES, plan))
                self.assertEqual((answer["store"],answer[plan.field]), (store,value))
                r = Run("bad-work", task=plan).finish()
                self.assertEqual(r.output, answer)
                self.assertEqual(r.attempt, 2)

    def test_clarify(self):
        for query in ("Highest refunds by week", "Gross sales change", "Week 1 net sales",
                      "Which store had the top sales in week 9?", "total revenue W1 or W2",
                      "Which store had the greatest drop in orders?", "x"*241):
            with self.assertRaises(Clarify, msg=query):
                interpret(query)

    def test_task_binding(self):
        plan = interpret("Total refunds for week 2?")
        r = Run(task=plan)
        r.step()
        self.assertEqual(r.assignment["task"], {"kind":"refund_total","week":2})
        r.step()
        r.packet[0]["assignment"]["task"]["week"] = 1
        self.assertEqual(r.finish().state, "ABSTAINED")
        self.assertEqual(next_case(r, "standard").task, plan)

    def test_metrics(self):
        report = evaluate((42,), 3)
        self.assertEqual(report["exact"], len(report["prompts"]))
        self.assertEqual(report["false_accept"], 0)
        self.assertFalse(report["unexpected"])
        self.assertEqual(report["cases"]["first fault"]["correct"], 30)

    def test_zero_refunds(self):
        rows = [(*r[:4], 0) for r in SALES]
        plan = Task("refund_total", 1)
        self.assertEqual(Run(rows=rows, task=plan).finish().output["amount"], 0)
