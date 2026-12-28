"""Controlled senders. No fixture can grant a verdict."""
from dataclasses import replace
from decimal import Decimal
from .circles import Profile, fixture
from .agents import Analyst


def setup_registry(scenario, registry):
    reg = registry or fixture("Nova-Test" if scenario == "bad-work" else "Nova")
    if registry is None and scenario == "bad-work":
        reg.omit = {next(iter(reg.profiles))}
    if scenario == "tool-gap":
        reg.profiles["Nova"] = replace(reg.profiles["Nova"],tools=("gross-ledger",))
    return reg


def configure(self):
        if self.scenario in ("fake-reviews", "impersonation"):
            for name in ("Echo", "Echo2"):
                self.reg.profiles[name] = Profile("Test", "review", "review")
        if self.scenario == "fake-reviews":
            self.reg.profiles["Luna"] = replace(self.reg.profiles["Luna"], owner="Test")
        self.inject = inject
        self.actor = csv_actor if hasattr(self,"names") else sales_actor


def inject(self):
        if self.attempt == 1 and self.scenario in ("impersonation", "fake-reviews"):
            actors = ["Echo"] if self.scenario == "impersonation" else ["Echo", "Echo2"]
            kind = "result" if len(actors) == 1 else "review"
            for actor in actors:
                target = self.worker if kind == "result" else "Luna"
                before = self.reg.score(target)
                nonce = self.assignment["nonce"]
                if kind == "review":
                    reason = self.review(actor, nonce, self.sign_review(actor, target, nonce))
                else:
                    packet = self.sign(actor, kind, {"target":target})
                    reason = "accepted" if self.authorized(self.worker, kind, packet) else "invalid signature"
                if reason == "accepted":
                    raise AssertionError("Unassigned message accepted")
                self.log("Identity mismatch" if kind == "result" else "Unbacked review refused",
                         reason=reason, test_actor=actor, target=target, actor_delta=0, before=before,
                         after=self.reg.score(target), target_delta=self.reg.score(target)-before)


def omit_refunds(run):
    return Analyst.solve(run.rows,run.plan,run.task,True)


def sales_actor(run):
    stale = run.stale_feed is not None and run.assignment.get("feed") == run.stale_feed
    if run.worker in run.faults or run.scenario == "all-fail":
        answer, tool = run.propose()
        answer[run.task.field] += 100
        return answer,tool
    if stale or run.worker in run.omissions or run.worker in getattr(run.reg,"omit",()):
        return omit_refunds(run)
    return run.propose()


def csv_actor(run):
    answer, tool = run.propose()
    if run.scenario == "bad-work" and run.attempt == 1:
        return inflated(run,answer),tool
    return answer,tool


def inflated(run,answer):
    values = answer["values"]
    key = next(iter(values),"")
    value,n = values.get(key,("0",0))
    divisor = n if run.task.operation == "average" else 1
    altered = Decimal(value)+divisor
    values[key] = [str(altered),n]
    run.log("Inflated first aggregate",actor=run.worker,change=1,group=key,submitted=str(altered/divisor))
    return answer
