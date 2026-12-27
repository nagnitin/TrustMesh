"""Repeatable language and end-to-end checks. No remote calls or private data."""
import argparse
import json
from collections import Counter
from pathlib import Path
from random import Random
from .intent import interpret, Clarify
from .runtime import Run

# Authored examples, not a blind sample. None means the planner should clarify.
PROMPTS = {
    "decline:0": ["Where did net sales fall the most?", "Largest revenue dip?",
                  "Which store lost the most sales from week 1 to week 2?",
                  "Which branch saw the biggest decrease in sales after refunds?"],
    "growth:0": ["Which store grew fastest?", "Where did net sales rise the most?",
                 "Largest increase in turnover?", "Which outlet gained the most sales?"],
    "leader:1": ["Who led in sales in the first week?", "Top store by week one revenue"],
    "leader:2": ["Who sold the most in W2?", "Highest net sales in week 2?"],
    "refunds:1": ["Which store refunded the most in wk 1?", "Top branch by first week refunds"],
    "refunds:2": ["Largest refund total by store in week two?", "Which outlet led on refunds in W2?"],
    "total:1": ["How much did we sell in week 1?", "Week one net sales across all stores"],
    "total:2": ["Sum sales for the second week", "Combined revenue W2"],
    "refund_total:1": ["How much did we refund in W1?", "Total reimbursements in week one"],
    "refund_total:2": ["Sum refunds in the second week", "How much was refunded across stores in wk2?"],
    "clarify": ["What about refunds?", "Highest revenue?", "Compare sales", "Who won week 2?",
                "Top revenue in week 3", "Predict next week's sales", "Revenue per store week 2",
                "Lowest refunds in week 1", "Total sales in week 1 and week 2",
                "Sales drop and growth", "Which store grew by the highest percentage?",
                "Top store for profit W2", "Total net sales and refunds W2",
                "Revenue drop in week 1", "Top store by gross sales week 2",
                "Send the refund report to my boss", "Total sales for store C in week 2",
                "Largest increase in refunds?", "How many stores had sales in week 2?",
                "Average sales in week 1", "Total sales from week 2 to week 1",
                "Find sales in week 2", "Which store sold the least in week two?", ""]
}


def language():
    rows = []
    for expected, questions in PROMPTS.items():
        for question in questions:
            try:
                plan = interpret(question)
                actual = f"{plan.kind}:{plan.week}"
            except Clarify:
                actual = "clarify"
            rows.append(dict(question=question, expected=expected, actual=actual))
    return rows


def generate(seed, i):
    # Latent net and refund values are chosen before producing raw transactions.
    rng = Random(seed * 10000 + i)
    rows, net, refunds = [], {}, {}
    for k in range(rng.randint(2, 8)):
        shop = chr(65 + k)
        a, b = rng.randint(0, 50000), rng.randint(0, 50000)
        if i % 5 == 0:
            b = a
        if i % 5 == 1:
            a, b = 20000, 30000
        net[shop] = (a, b)
        refunds[shop] = (0, 0) if i % 5 == 2 else (rng.randint(0, 5000), rng.randint(0, 5000))
        for w in (0, 1):
            n, f = net[shop][w], refunds[shop][w]
            x, y = rng.randint(0, n), rng.randint(0, f)
            rows.extend([(f"{shop}{w}a", shop, w+1, x+y, y),
                         (f"{shop}{w}b", shop, w+1, n-x+f-y, f-y)])
    rng.shuffle(rows)
    return rows, net, refunds


def oracle(label, net, refunds):
    kind, week = label.split(":")
    data = refunds if kind in ("refunds", "refund_total") else net
    if week == "0":
        sign = 1 if kind == "growth" else -1
        scores = {s: (b-a)*sign for s, (a,b) in data.items()}
        if max(scores.values()) <= 0:
            return ("NO_" + kind.upper(), 0)
    else:
        scores = {s: pair[int(week)-1] for s, pair in data.items()}
    if kind in ("total", "refund_total"):
        return ("ALL", sum(scores.values()))
    top = max(scores.values())
    return min(s for s in scores if scores[s] == top), top


def evaluate(seeds=(11, 42, 97), worlds=10):
    prompts = language()
    stats, examples = {}, []
    scenarios = {"clean": ((), 1), "first fault": (("Nova",), 1),
                 "retry off": (("Nova",), 0), "all fail": (("Nova","Orion","Vega","Luna"), 1)}
    for seed in seeds:
        for i in range(worlds):
            rows, net, refunds = generate(seed, i)
            for label, questions in PROMPTS.items():
                if label == "clarify":
                    continue
                truth = oracle(label, net, refunds)
                question = questions[i % len(questions)]
                for name, (faults, budget) in scenarios.items():
                    batch = stats.setdefault(name, Counter())
                    batch["runs"] += 1
                    try:
                        plan = interpret(question)
                        run = Run(rows=rows, faults=faults, retries=budget, task=plan).finish()
                        output = run.output
                        batch["attempts"] += run.attempt
                        if output:
                            actual = output["store"], output[plan.field]
                            status = "correct" if actual == truth and f"{plan.kind}:{plan.week}" == label else "wrong"
                        else:
                            status = "withheld"
                    except Clarify:
                        status = "clarified"
                    batch[status] += 1
                    expected = "correct" if name in ("clean","first fault") else "withheld"
                    if status != expected:
                        examples.append(dict(seed=seed, world=i, label=label, scenario=name, outcome=status))
    return dict(seeds=list(seeds), worlds_per_seed=worlds, prompts=prompts,
                exact=sum(r["actual"] == r["expected"] for r in prompts),
                false_accept=sum(r["expected"]=="clarify" and r["actual"]!="clarify" for r in prompts),
                cases=stats, unexpected=examples)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--worlds", type=int, default=10)
    args = parser.parse_args()
    if args.worlds < 1:
        parser.error("worlds must be positive")
    report = evaluate(worlds=args.worlds)
    Path("results").mkdir(exist_ok=True)
    Path("results/validation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(report["exact"], "/", len(report["prompts"]), "prompt checks matched")
    print([r for r in report["prompts"] if r["actual"] != r["expected"]])
    print(report["cases"], len(report["unexpected"]), "unexpected outcomes")
