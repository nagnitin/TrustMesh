"""Transparent agent policies. Learning consumes audited outcomes only."""
from copy import copy
from dataclasses import replace
from .sales import audit
from .plan import build
from .intent import Task


def context(rows):
    return "refunds" if any(row[4] for row in rows) else "standard"


def estimate(registry, name, segment):
    """Beta posterior mean with two pseudo-observations from calibration."""
    receipts = [r for r in registry.receipts.values()
                if r.worker == name and r.skill == registry.analysis_skill]
    baseline = [r.passed for r in receipts if not r.segment]
    history = [r.passed for r in receipts if r.segment == segment]
    prior = (sum(baseline) + 1) / (len(baseline) + 2)
    return dict(prior=prior, seen=len(history), successes=sum(history),
                predicted=(2 * prior + sum(history)) / (2 + len(history)))


class Planner:
    def __init__(self, reg, rows, social=True, adaptive=True):
        self.plan = build(Task(), rows)
        self.reg, self.segment = reg, context(rows)
        self.social, self.adaptive = social, adaptive
        self.feeds = {}
        self.avoid_feed = None

    def decompose(self, task, rows, errors=()):
        self.plan = build(task, rows, errors)
        return self.plan

    def eligible(self, reg, social, floor, blocked):
        decision = reg.discover(social, floor, blocked)
        allowed = []
        for candidate in decision["candidates"]:
            name = candidate["name"]
            if self.plan.source in reg.profiles[name].tools:
                allowed.append(candidate)
            else:
                decision["excluded"][name] = "missing " + self.plan.source
        decision.update(candidates=allowed, winner=allowed[0] if allowed else None)
        return decision

    def rank(self, floor, blocked, removed=None):
        reg = self.reg
        if removed:
            # Simulate loss of a bridge too. Do not mutate the live registry.
            profiles = dict(reg.profiles)
            profiles[removed] = replace(profiles[removed], active=False)
            reg = replace(reg, profiles=profiles)
        decision = self.eligible(reg, self.social, floor, blocked)
        candidates = decision["candidates"]
        for item in candidates:
            item.update(estimate(reg, item["name"], self.segment))
        if self.adaptive:
            candidates.sort(key=lambda c: (c["tier"] if self.social else 0,
                                           -c["predicted"], -c["n"], -reg.review_score(c["name"]), c["name"]))
        # Stable sort preserves the social ranking within each feed group.
        if self.avoid_feed:
            candidates.sort(key=lambda c: self.feeds.get(c["name"]) == self.avoid_feed)
        decision["winner"] = candidates[0] if candidates else None
        return decision

    def snapshot(self, floor, blocked):
        selected = self.rank(floor, blocked)
        global_choice = copy(self)
        global_choice.social = False
        alternatives = {}
        for name, profile in self.reg.profiles.items():
            if profile.skill in (self.reg.analysis_skill, "refer"):
                alternatives[name] = self.rank(floor, blocked, name)["winner"]
        return dict(selected=selected, global_policy=global_choice.rank(1, blocked),
                    without=alternatives, segment=self.segment, adaptive=self.adaptive,
                    lifetime=self.eligible(self.reg, self.social, floor, blocked)["winner"])


class Analyst:
    @staticmethod
    def solve(rows, plan, task, omit_refunds=False):
        answer = plan.execute(rows, task, omit_refunds)
        return answer, ("refunds omitted" if omit_refunds else plan.source)


class Auditor:
    GROSS_MATCH = "Matches gross sales exactly. Recalculate after refunds."
    REFUNDS_MISSING = "Refunds omitted. Use the refund ledger."

    @staticmethod
    def inspect(rows, answer, tier, task=Task(), reconcile=False):
        truth = audit(rows, task)
        differences = [key for key in truth if truth[key] != answer.get(key)]
        diagnosis = "SQL agrees with the submitted calculation"
        if differences:
            diagnosis = "Independent SQL totals or row evidence disagree"
            if context(rows) == "refunds" and answer == audit([(*row[:4], 0) for row in rows], task):
                diagnosis = (Auditor.REFUNDS_MISSING if task.refund_metric else Auditor.GROSS_MATCH)
        if (tier == 4 or reconcile) and not differences:
            for week in (1, 2):
                actual = sum(pair[week-1] for pair in answer["totals"].values())
                if actual != sum((r if task.refund_metric else g-r) for _, _, w, g, r in rows if w == week):
                    differences.append("conservation")
                    diagnosis = "Week totals failed reconciliation"
        return truth, differences, diagnosis
