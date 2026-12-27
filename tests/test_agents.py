import unittest
from trustmesh.agents import estimate
from trustmesh.learning import experiment, next_case
from trustmesh.runtime import Run


class Intelligence(unittest.TestCase):
    def test_feedback_scoped_to_context(self):
        run = Run("bad-work").finish()
        self.assertAlmostEqual(estimate(run.reg, "Nova-Test", "refunds")["predicted"], 20/33)
        self.assertAlmostEqual(estimate(run.reg, "Nova-Test", "standard")["predicted"], 10/11)
        self.assertIn("gross sales", next(e["diagnosis"] for e in run.events if e["kind"]=="Rejected"))
        follow = next_case(run, "refunds").finish()
        self.assertEqual(follow.worker, "Orion")
        self.assertEqual(follow.attempt, 1)
        self.assertEqual(run.reg.score("Orion"), 6/7)
        self.assertEqual(next_case(run, "standard").finish().worker, "Nova-Test")

    def test_no_learning_from_stop_or_review(self):
        for scenario in ["fake-reviews", "impersonation"]:
            run = Run(scenario)
            run.step()
            run.step()
            run.stop()
            self.assertEqual(estimate(run.reg, "Nova", "refunds")["seen"], 0)
            with self.assertRaises(ValueError):
                next_case(run, "refunds")

    def test_counterfactual(self):
        r = Run("bad-work").finish()
        self.assertEqual(r.decisions[0]["without"]["Nova-Test"]["name"], "Orion")
        self.assertEqual(r.decisions[1]["without"]["Iris"]["name"], "Vega")
        self.assertEqual(r.decisions[1]["selected"]["winner"]["tier"], 2)

    def test_stream(self):
        adaptive, baseline = experiment(True), experiment(False)
        self.assertTrue(all(x["final"]=="ACCEPTED" for x in adaptive+baseline))
        self.assertEqual(adaptive[9]["worker"], "Orion")
        self.assertEqual(baseline[9]["worker"], "Nova-Test")
        self.assertEqual(adaptive[-1]["worker"], "Nova-Test")
