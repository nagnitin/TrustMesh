"""Post-design synthetic challenge. Run unchanged routing, tools and verifier."""
import csv
import json
from collections import Counter
from itertools import product
from pathlib import Path
from random import Random

from .intent import Task
from .outages import NAMES, POLICIES
from .runtime import Run
from .validation import oracle

BASE = "0cf7a016ced2f01efac56e6bd77f0c8311e30c8d"
PROFILES = ("kiosk", "chain", "wholesale", "returns", "seasonal", "ties")
FAULTS = ("clean", "full", "partial", "rounding", "week", "duplicate", "both", "local")
TASKS = [Task("decline"), Task("growth")] + [
    Task(k, w) for k in ("leader", "refunds", "total", "refund_total") for w in (1, 2)]
LAYOUTS = ["A" + "".join(x) for x in product("AB", repeat=3)]


def ledger(profile, seed):
    rng = Random(seed)
    rows, net, refunds = [], {}, {}
    stores = dict(kiosk=2, chain=32, wholesale=5, returns=9, seasonal=6, ties=4)
    for i in range(stores[profile]):
        name = f"S{i:02}"
        # Split each weekly total over multiple transactions. Keep reference
        # values before producing rows so the oracle never reads agent output.
        ns, rs = [], []
        for week in (1, 2):
            n = rng.randint(100, 99999)
            r = rng.randint(25, 5000)
            if profile == "wholesale":
                n *= 100003
            if profile == "returns":
                r *= 50
            if profile == "seasonal" and week == 1:
                n = 0
            if profile == "ties":
                n, r = 10007 * week, 509 * week
            ns.append(n)
            rs.append(r)
            a, b = rng.randrange(n+1), rng.randrange(r+1)
            rows.extend([(f"{name}-{week}-a", name, week, a+b, b),
                         (f"{name}-{week}-b", name, week, n-a+r-b, r-b)])
        net[name], refunds[name] = ns, rs
    rng.shuffle(rows)
    return tuple(rows), net, refunds


def corrupt(rows, mode):
    if mode == "duplicate":
        key, *tail = rows[0]
        return rows + ((key+"-copy", *tail),)
    changed = []
    for key, store, week, gross, refund in rows:
        if mode in ("full", "both", "local") or (mode == "partial" and week == 2):
            refund = 0
        elif mode == "rounding":
            gross -= gross % 100
        elif mode == "week":
            week = 3 - week
        changed.append((key, store, week, gross, refund))
    return tuple(changed)


class Challenge(Run):
    def work(self):
        # Only the worker sees a faulty view. Restore the original even on failure.
        source = self.rows
        try:
            affected = (self.worker == "Nova" if self.mode == "local" else
                        self.mode == "both" or self.assignment["feed"] == "A")
            if affected and self.mode != "clean":
                self.rows = corrupt(source, self.mode)
            super().work()
        finally:
            self.rows = source


def run_case(rows, task, layout, mode, policy, expected):
    run = Challenge(rows=rows, task=task, feeds=dict(zip(NAMES, layout)), policy=policy)
    run.mode = mode
    run.finish()
    outcome = "withheld"
    if run.output:
        actual = run.output["store"], run.output[task.field]
        outcome = "verified" if actual == expected else "wrong"
    return outcome, ">".join(d["selected"]["winner"]["name"] for d in run.decisions)


def evaluate(profiles=PROFILES, layouts=LAYOUTS, tasks=TASKS):
    for profile in profiles:
        for layout in layouts:
            seed = 84100 + 10*PROFILES.index(profile) + LAYOUTS.index(layout)
            rows, net, refunds = ledger(profile, seed)
            for task in tasks:
                label = f"{task.kind}:{task.week}"
                expected = oracle(label, net, refunds)
                for mode in FAULTS:
                    record = dict(profile=profile, seed=seed, layout=layout, task=label, fault=mode)
                    for policy in POLICIES:
                        record[policy], record[policy+"_route"] = run_case(
                            rows, task, layout, mode, policy, expected)
                    yield record


def summarize(records):
    def count(batch):
        totals = Counter()
        for row in batch:
            for p in POLICIES:
                totals[p] += row[p] == "verified"
                totals["wrong"] += row[p] == "wrong"
        return dict(cases=len(batch), **totals)
    return dict(base=BASE, overall=count(records), **{
        key: {value: count([r for r in records if r[key] == value])
              for value in sorted({r[key] for r in records})}
        for key in ("fault", "profile", "task")})


if __name__ == "__main__":
    records = list(evaluate())
    result = summarize(records)
    Path("results").mkdir(exist_ok=True)
    with open("results/holdout.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=records[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    Path("results/holdout.json").write_text(json.dumps(result, indent=2))
    print(result["overall"], result["fault"])
