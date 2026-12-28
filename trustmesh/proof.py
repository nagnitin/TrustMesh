"""Reproducible checks shared by the browser and CLI."""
from .runtime import Run
from .team import combine
from .dataset import CSVRun, read_csv


def check(action, data=None):
    def fresh(s="normal"):
        return CSVRun(*data,scenario=s) if data else Run(s)
    if action == "review":
        run = fresh().finish()
        key = list(run.reg.receipts)[-1]
        valid = run.review("Atlas",key,run.sign_review("Atlas",run.worker,key))
        fake = fresh("fake-reviews").finish()
        echo = fresh("impersonation").finish()
        return [("Requester review",valid),("Audit trust",f"{run.reg.score(run.worker):.1%}"),
                ("Separate rating",run.reg.review_score(run.worker))]+[
                (e["kind"]+" / "+e["test_actor"],e["reason"]) for r in (fake,echo)
                for e in r.events if "test_actor" in e]
    if action in ("normal","crash","cold"):
        r = fresh()
        if action=="cold":
            r.cold_start()
        else:
            r.use_process(action)
        r.finish()
        return [(e["kind"],e.get("reason") or e.get("name") or e.get("actor") or e["kind"])
                for e in r.events]+[("Outcome",r.state),("Trust",f"{r.reg.score(r.worker):.1%}")]
    if action in ("team","dishonest"):
        result = combine(dishonest="refunds" if action=="dishonest" else None)
        return [(e["agent"]+" / "+e["role"], e["reason"]+f' · {e["trust"]:.1%} trust') for e in result["inputs"]]+[
            (e["role"],f'₹{e["amount"]/100:,.2f}') for e in result["inputs"] if e["amount"] is not None]+[
            ("Verified net",f'₹{result["net"]/100:,.2f}' if result["net"] is not None else "Withheld")]
    raise ValueError


if __name__ == "__main__":
    import sys,json
    from pathlib import Path
    data = (*read_csv(Path(sys.argv[2]).read_bytes()),sys.argv[3]) if len(sys.argv)==4 else None
    print(json.dumps(check(sys.argv[1],data)))
