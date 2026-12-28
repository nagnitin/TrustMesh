"""Optional integration check. Start and stop only this test's own llama.cpp process."""
from app import PlanningJob
from trustmesh.local import LocalModel
from trustmesh.sales import SALES


def ask(model):
    job = PlanningJob(model, "Audit the total refunds for week 2", SALES)
    job.thread.join(timeout=80)
    if job.result is None:
        raise TimeoutError("Planning did not finish")
    return job.result


if __name__ == "__main__":
    model = LocalModel()
    try:
        plan = ask(model)
        print("Running", plan)
        assert plan.get("task") == "refund_total_2"
        assert [c["role"] for c in plan["calls"]] == ["Atlas", "Analyst"]
    finally:
        model.close()
    failure = ask(model)
    print("Stopped", failure)
    assert list(failure) == ["clarify"] and "unavailable" in failure["clarify"]
