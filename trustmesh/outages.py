"""Exhaustive two-feed stress test on the six-row store ledger."""
from itertools import combinations, product
from pathlib import Path
import json
from .runtime import Run

NAMES = ("Nova", "Orion", "Vega", "Luna")
LAYOUTS = ["".join(row) for row in product("AB", repeat=4)]
FAULTS = {"A": (), "B": ()}
for size in (1, 2):
    for group in combinations(NAMES, size):
        FAULTS["".join(n[0] for n in group)] = group


for group in combinations(NAMES, 2):
    FAULTS["~" + "".join(n[0] for n in group)] = group

POLICIES = ("owner", "diverse", "diagnosed")


def compare_routes(layout, fault, traces=False):
    feeds = dict(zip(NAMES, layout, strict=True))
    results = {}
    for policy in POLICIES:
        run = Run(feeds=feeds, stale_feed=fault if fault in ("A", "B") else None,
                  policy=policy, omissions=FAULTS[fault] if fault.startswith("~") else (),
                  faults=() if fault.startswith("~") else FAULTS[fault]).finish()
        if run.output and (run.output["store"], run.output["drop"]) != ("C", 50000):
            raise AssertionError("Incorrect release")
        results[policy] = run.trace() if traces else {
            "route": [d["selected"]["winner"]["name"] for d in run.decisions],
            "accepted": bool(run.output),
        }
    return results


def sweep():
    groups = {}
    for label, keys in (("feed", list(FAULTS)[:2]), ("single", list(FAULTS)[2:6]),
                        ("double", list(FAULTS)[6:12]), ("mimic", list(FAULTS)[12:])):
        rows = [dict(layout=layout, fault=key, **compare_routes(layout, key))
                for key in keys for layout in LAYOUTS]
        delta = [r["diagnosed"]["accepted"] - r["owner"]["accepted"] for r in rows]
        groups[label] = dict(cases=len(rows), gains=delta.count(1), losses=delta.count(-1),
                             **{p: sum(r[p]["accepted"] for r in rows) for p in POLICIES},
                             rows=rows)
    return groups


if __name__ == "__main__":
    data = sweep()
    Path("results").mkdir(exist_ok=True)
    Path("results/outages.json").write_text(json.dumps(data, indent=2))
    for key, group in data.items():
        print(key, {k: v for k, v in group.items() if k != "rows"})
