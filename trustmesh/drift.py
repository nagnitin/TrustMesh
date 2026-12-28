"""Controlled change in task mix. Hold the social graph fixed across runs."""
from .runtime import Run
from .circles import fixture, Receipt, SKILL, Profile
from .sales import SALES


def experiment(window=None):
    # Nova-Test ignores refunds. Before the shift its calculation is correct.
    history = {"Nova-Test": [True]*9, "Peer": [True]*4}
    choices = []
    for i in range(40):
        reg = fixture("Nova-Test", (0, 4, 18))
        reg.omit = {next(iter(history))}
        reg.profiles["Peer"] = Profile("Peer")
        for worker, outcomes in history.items():
            observed = outcomes[-window:] if window else outcomes
            for j, ok in enumerate(observed):
                reg.receipts[f"prior-{worker}-{j}"] = Receipt("Atlas", worker, SKILL, ok)
        rows = SALES if i >= 20 else tuple((*r[:4], 0) for r in SALES)
        r = Run(adaptive=False, rows=rows, registry=reg).finish()
        chosen = r.decisions[0]["selected"]["winner"]["name"]
        ok = next(e for e in r.events if "mismatches" in e)["kind"] == "Verified"
        history[chosen].append(ok)
        choices.append(dict(task=i+1, refunds=i>=20, chosen=chosen,
                            first_ok=ok, final=r.state))
    return choices


if __name__ == "__main__":
    for w in [None, 5]:
        stream = experiment(w)
        print("Window", w or "lifetime")
        for row in stream[19:27]:
            print(row)
        print("First-pass errors:", sum(not r["first_ok"] for r in stream))

