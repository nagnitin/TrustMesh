"""Paired policy comparison. Each stream has its own ledger and fault schedule."""
from collections import Counter
from math import sqrt
from random import Random
from statistics import mean, stdev
import json
from pathlib import Path

from .circles import fixture
from .runtime import Run
from .validation import generate, oracle

WORKERS = ("Nova", "Orion", "Vega", "Luna")


def schedule(seed, regime, steps):
    rng = Random(seed)
    for i in range(steps):
        rows, net, refunds = generate(seed, i)
        complex_case = rng.random() < 0.5
        if not complex_case:
            rows = [(*row[:3], row[3]-row[4], 0) for row in rows]
        elif not any(row[4] for row in rows):
            # Keep latent net sales unchanged when adding a refund.
            key, name, week, gross, _ = rows[0]
            rows[0] = (key, name, week, gross+100, 100)
        if regime == "uniform":
            risks = (.20, .20, .20, .20)
        else:
            reverse = regime == "reversal" and i >= steps//2
            risks = (.65,.05,.25,.25) if complex_case != reverse else (.05,.65,.25,.25)
        faults = [name for name, risk in zip(WORKERS, risks) if rng.random() < risk]
        yield rows, faults, oracle("decline:0", net, refunds)


def stream(world, adaptive):
    registry = fixture()
    counts = Counter()
    for rows, faults, expected in world:
        run = Run(rows=rows, registry=registry, adaptive=adaptive, faults=faults).finish()
        check = next(e for e in run.events if "mismatches" in e)
        counts["first_errors"] += int(bool(check["mismatches"]))
        counts["attempts"] += run.attempt
        if not run.output:
            counts["withheld"] += 1
        elif (run.output["store"], run.output["drop"]) == expected:
            counts["correct"] += 1
        else:
            counts["wrong"] += 1
    return {k: counts[k] for k in ("first_errors","attempts","correct","withheld","wrong")}


def compare(n=30, steps=20):
    result = {}
    for regime in ("uniform", "specialists", "reversal"):
        pairs = []
        for seed in range(100, 100+n):
            world = list(schedule(seed, regime, steps))
            pairs.append(dict(seed=seed, lifetime=stream(world, False), adaptive=stream(world, True)))
        # Independent sample unit is the stream, not the consecutive jobs in it.
        delta = [100*(p["lifetime"]["first_errors"]-p["adaptive"]["first_errors"])/steps
                 for p in pairs]
        totals = {policy: {k: sum(p[policy][k] for p in pairs) for k in pairs[0][policy]}
                  for policy in ("lifetime","adaptive")}
        result[regime] = dict(tasks=n*steps, **totals, improvement_pp=round(mean(delta),2),
                              paired_se_pp=round(stdev(delta)/sqrt(n),2), pairs=pairs)
    return result


if __name__ == "__main__":
    results = compare()
    Path("results").mkdir(exist_ok=True)
    Path("results/streams.json").write_text(json.dumps(results, indent=2))
    for name, row in results.items():
        print(name, {k:v for k,v in row.items() if k != "pairs"})
