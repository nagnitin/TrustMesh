"""Matched worlds, independent synthetic truth and no hidden failures."""
import argparse
import csv
import json
from pathlib import Path
from random import Random
from statistics import mean, median

from .circles import fixture
from .runtime import Run

POLICIES = {"A": (False, 0), "B": (True, 0), "C": (False, 1), "D": (True, 1)}
FAULTS = {"clean": (), "local": ("Nova",), "distant": ("Vega",),
          "universal": ("Nova", "Orion", "Vega", "Luna")}


def world(rng):
    rows, declines = [], {}
    for i in range(rng.randint(3, 10)):
        store = chr(65+i)
        first, second = rng.randint(1, 99000), rng.randint(1, 99000)
        declines[store] = first - second
        for week, net in enumerate((first, second), 1):
            refund = rng.randint(0, 9000)
            rows.append((store+str(week), store, week, net+refund, refund))
    best = max(declines, key=declines.get)
    expected = (best, declines[best]) if declines[best] > 0 else ("NO_DECLINE", 0)
    counts = (rng.randint(6, 12), rng.randint(1, 5), rng.randint(14, 24))
    return rows, expected, counts


def trials(seed, cases):
    rng = Random(seed)
    for case in range(cases):
        rows, truth, counts = world(rng)
        for condition, faults in FAULTS.items():
            for policy, (social, retries) in POLICIES.items():
                run = Run(adaptive=False, rows=rows, registry=fixture(counts=counts), faults=faults,
                          social=social, retries=retries).finish()
                answer = run.output
                picks = [e for e in run.events if e["kind"] == "Partner selected"]
                checks = [e for e in run.events if "mismatches" in e]
                correct = bool(answer and (answer["store"], answer["drop"]) == truth)
                yield dict(seed=seed, case=case, condition=condition, policy=policy,
                           first=picks[0]["name"], first_failed=int(bool(checks[0]["mismatches"])),
                           paths=" | ".join(" > ".join(e["path"]) for e in picks),
                           verdicts=" | ".join(",".join(e["mismatches"]) or "ok" for e in checks),
                           state=run.state, correct=int(correct), wrong=int(bool(answer and not correct)),
                           attempts=run.attempt, discovery_us=sum(e["discovery_us"] for e in picks),
                           audit_us=sum(e["audit_us"] for e in checks))


def summarize(data):
    result = []
    for condition in FAULTS:
        for p in POLICIES:
            group = [x for x in data if x["condition"] == condition and x["policy"] == p]
            failed = [x for x in group if x["first_failed"]]
            result.append(dict(condition=condition, policy=p, n=len(group),
                               correct=sum(x["correct"] for x in group),
                               wrong=sum(x["wrong"] for x in group),
                               abstained=sum(x["state"] == "ABSTAINED" for x in group),
                               recovered=sum(x["correct"] for x in failed) if POLICIES[p][1] else None,
                               failures=len(failed), attempts=mean(x["attempts"] for x in group),
                               median_audit_us=median(x["audit_us"] for x in group)))
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cases", type=int, default=50)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    if args.cases < 1:
        parser.error("cases must be positive")
    data = list(trials(args.seed, args.cases))
    out = Path("results")
    out.mkdir(exist_ok=True)
    with (out/"trials.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=data[0])
        writer.writeheader()
        writer.writerows(data)
    summary = summarize(data)
    (out/"summary.json").write_text(json.dumps(summary, indent=2))
    for row in summary:
        print(row["condition"], row["policy"], row["correct"], row["wrong"],
              row["abstained"], row["attempts"])


if __name__ == "__main__":
    main()
