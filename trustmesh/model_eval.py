"""Small authored smoke suite for a real installed local model."""
import json
from pathlib import Path
from .intent import Clarify
from .local import LocalModel, decide, TASKS
from .runtime import Run
from .sales import SALES

EXAMPLES = [
    ("Which store lost the most sales?", "decline"),
    ("Which outlet took the biggest hit to its takings?", "decline"),
    ("Which shop saw the best improvement in sales?", "growth"),
    ("Which store led sales in week 2?", "leader_2"),
    ("Who was the sales champion in the first week?", "leader_1"),
    ("How much did we sell in week 2?", "total_2"),
    ("What was the overall revenue in week 1?", "total_1"),
    ("Which store issued the most refunds in week 2?", "refunds_2"),
    ("Which store had the highest refunds in week 1?", "refunds_1"),
    ("What were total refunds in week 1?", "refund_total_1"),
    ("Audit the total refunds for week 2", "refund_total_2"),
    ("Forecast our profit next year", "clarify"),
    ("Who won?", "clarify"),
    ("What is the capital of Canada?", "clarify"),
]

FOLLOWUP = [
    ("Which shop's revenue slipped the most?", "decline"),
    ("Which store gained the most ground?", "growth"),
    ("What did all stores sell in the second week?", "total_2"),
    ("Which outlet sold the most during week one?", "leader_1"),
    ("Give me the combined reimbursements for week two", "refund_total_2"),
    ("Who paid out the most refunds in week one?", "refunds_1"),
    ("Give me the average revenue for week 2", "clarify"),
    ("What were the refunds?", "clarify"),
]

if __name__ == "__main__":
    model = LocalModel()
    records = []
    try:
        for question, expected in EXAMPLES + FOLLOWUP:
            try:
                decision = decide(model, question, SALES)
                key = decision["task"]
                run = Run(task=TASKS[key], inference=decision).finish()
                row = dict(question=question, expected=expected, actual=key,
                           decision=decision, state=run.state)
            except Clarify:
                row = dict(question=question, expected=expected, actual="clarify")
            row["set"] = "development" if len(records) < len(EXAMPLES) else "followup"
            records.append(row)
            print(row, flush=True)
    finally:
        model.close()
    Path("results").mkdir(exist_ok=True)
    Path("results/local.json").write_text(json.dumps(records, indent=2))
    print(sum(r["actual"] == r["expected"] for r in records), "/", len(records))
