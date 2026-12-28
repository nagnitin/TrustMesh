"""Receipt-based discovery. Every call returns a new decision snapshot."""
from dataclasses import dataclass, field

SKILL = "net-sales"


@dataclass(frozen=True)
class Profile:
    owner: str
    skill: str = SKILL
    permission: str = "analyze"
    active: bool = True
    vetted: bool = False
    tools: tuple[str, ...] = ("net-ledger", "gross-ledger", "refund-ledger", "split-ledgers")


@dataclass(frozen=True)
class Receipt:
    issuer: str
    worker: str
    skill: str
    passed: bool
    segment: str = ""


@dataclass
class Registry:
    profiles: dict[str, Profile]
    receipts: dict[str, Receipt] = field(default_factory=dict)

    analysis_skill: str = SKILL

    reviews: dict = field(default_factory=dict)

    def review_score(self, name):
        ratings = [v for n,v in self.reviews.values() if n == name]
        return sum(ratings)/len(ratings) if ratings else 0

    def history(self, name, skill):
        return [r.passed for r in self.receipts.values()
                if r.worker == name and r.skill == skill]

    def score(self, name, skill=None):
        h = self.history(name, skill or self.analysis_skill)
        return (sum(h) + 1) / (len(h) + 2)

    def discover(self, social=True, floor=1, blocked=(), skill=None):
        skill = skill or self.analysis_skill
        permission = "analyze" if skill == self.analysis_skill else ("verify" if skill == "audit" else "provide")
        edges = {}
        for key, r in self.receipts.items():
            if r.passed and (r.skill == skill or r.issuer == "Atlas" and r.skill == "refer"):
                edges.setdefault((r.issuer, r.worker), key)
        eligible, excluded = [], {}
        for name, p in sorted(self.profiles.items()):
            if not p.active or p.owner in blocked:
                excluded[name] = "inactive or excluded owner"
                continue
            if (p.skill, p.permission) != (skill, permission):
                excluded[name] = "skill or permission"
                continue
            tier, path, evidence = (3 if p.vetted else 4), [name], []
            if ("Atlas", name) in edges:
                tier, path = 1, ["Atlas", name]
                evidence = [edges["Atlas", name]]
            else:
                for mid, bridge in sorted(self.profiles.items()):
                    if mid in ("Atlas", name) or not bridge.active or bridge.owner in blocked:
                        continue
                    if ("Atlas", mid) in edges and (mid, name) in edges:
                        tier, path = 2, ["Atlas", mid, name]
                        evidence = [edges["Atlas", mid], edges[mid, name]]
                        break
            if social and tier < floor:
                excluded[name] = "inside failed circle"
                continue
            eligible.append(dict(name=name, tier=tier, path=path, evidence=evidence,
                                 score=self.score(name, skill), n=len(self.history(name, skill))))
        eligible.sort(key=lambda c: (c["tier"] if social else 0, -c["score"], -c["n"], -self.review_score(c["name"]), c["name"]))
        return dict(candidates=eligible, excluded=excluded,
                    winner=eligible[0] if eligible else None)


def fixture(primary="Nova", counts=(9, 4, 18)):
    profiles = {name: Profile(name, vetted=name == "Vega")
                for name in (primary, "Orion", "Vega", "Luna")}
    profiles.update(Atlas=Profile("Atlas", "plan", "assign"),
                    Iris=Profile("Iris", "refer", "refer"),
                    Sentinel=Profile("Sentinel", "audit", "verify", vetted=True))
    reg = Registry(profiles)
    reg.receipts["bridge"] = Receipt("Atlas", "Iris", "refer", True)
    for (issuer, worker), count in zip(
            [("Atlas", primary), ("Iris", "Orion"), ("Archive", "Vega")], counts):
        for i in range(count):
            reg.receipts[f"seed-{worker}-{i}"] = Receipt(issuer, worker, SKILL, True)
    return reg
