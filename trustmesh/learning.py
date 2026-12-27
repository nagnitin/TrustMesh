"""Matched streams with persistent verified evidence, independent per policy."""
from copy import deepcopy
from .runtime import Run
from .sales import SALES


def next_case(previous, segment, adaptive=None):
    if previous.state not in ("ACCEPTED", "ABSTAINED"):
        raise ValueError("Finish the current case before continuing")
    if segment not in ("refunds", "standard"):
        raise ValueError("Unknown sales context")
    rows = tuple((*r[:4], r[4] if segment == "refunds" else 0) for r in SALES)
    return Run(previous.scenario, task=previous.task, rows=rows, registry=deepcopy(previous.reg),
               retries=previous.retries, social=previous.social,
               adaptive=previous.planner.adaptive if adaptive is None else adaptive)


def experiment(adaptive):
    run = Run("bad-work", adaptive=adaptive, rows=[(*r[:4], 0) for r in SALES])
    records = []
    for segment in ["standard"] * 8 + ["refunds"] * 4 + ["standard"] * 2:
        if records:
            run = next_case(run, segment)
        run.finish()
        choice = run.decisions[0]["selected"]["winner"]
        records.append(dict(context=segment, worker=choice["name"], attempts=run.attempt,
                            first_ok=not next(e["mismatches"] for e in run.events if "mismatches" in e),
                            final=run.state))
    return records


if __name__ == "__main__":
    import json
    print(json.dumps({name: experiment(enabled) for name, enabled in
                      [("lifetime", False), ("adaptive", True)]}, indent=2))
