import threading
import unittest
from unittest.mock import Mock
from app import PlanningJob
from trustmesh.intent import Clarify, Task
from trustmesh.local import TASKS, decide
from trustmesh.runtime import Run
from trustmesh.sales import SALES


class LocalTests(unittest.TestCase):
    def test_plan_changes_signed_tool(self):
        for key, task in TASKS.items():
            model = Mock()
            code = ("top_store" if task.kind in ("leader","refunds") else "combined_sum" if task.week else key)
            model.choose.side_effect = [code, "split"]
            result = decide(model, task.label.replace(" · Week 1 to 2",""), SALES)
            self.assertEqual([(c["role"], c["output"]) for c in result["calls"]],
                             [("Atlas", code), ("Analyst", "split")])
            run = Run(task=task, inference=result)
            run.step()
            self.assertEqual(run.assignment["plan"]["source"], "split-ledgers")
            self.assertIn("weekly reconciliation", run.plan.checks)
            self.assertEqual(run.finish().output, Run(task=task).finish().output)
            self.assertEqual(run.trace()["inference"]["task"], key)

    def test_invalid_and_conflicting_answers(self):
        for label in ["clarify", "growth", "delete", "<script>"]:
            model = Mock()
            model.choose.return_value = label
            with self.assertRaises(Clarify):
                decide(model, "Which store lost the most sales?", SALES)
            self.assertEqual(model.choose.call_count, 1)
        model = Mock()
        model.choose.side_effect = ["decline", "shell"]
        with self.assertRaises(ValueError):
            decide(model, "Which store lost the most sales?", SALES)

    def test_cancellation(self):
        model = Mock()
        model.choose.return_value = "decline"
        with self.assertRaises(InterruptedError):
            decide(model, "Which store lost the most sales?", SALES, lambda: True)
        self.assertEqual(model.choose.call_count, 1)

    def test_no_permission_to_release(self):
        model = Mock()
        model.choose.side_effect = ["decline", "direct"]
        plan = decide(model, "Which store lost the most sales?", SALES)
        run = Run("all-fail", task=Task(), inference=plan).finish()
        self.assertIsNone(run.output)
        self.assertEqual(run.state, "ABSTAINED")

    def test_model_failure(self):
        completed = threading.Event()
        model = Mock()
        def broken(*args):
            completed.set()
            raise TimeoutError()
        model.choose.side_effect = broken
        job = PlanningJob(model, "Largest sales decline?", SALES)
        self.assertTrue(completed.wait(2))
        job.thread.join(timeout=2)
        self.assertIn("clarify",job.result)
