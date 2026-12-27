"""One local task per Run. Each step performs one bounded transition."""
import json
from hashlib import sha256
from secrets import token_hex
from time import perf_counter_ns, monotonic
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from .circles import fixture, Profile, Receipt, SKILL
from .sales import SALES, analyze, audit, validate

SCENARIOS = ("normal", "impersonation", "fake-reviews", "bad-work", "all-fail")
TERMINAL = {"ACCEPTED", "STOPPED", "ABSTAINED"}


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


class Run:
    def __init__(self, scenario="normal", rows=SALES, social=True, retries=1,
                 registry=None, faults=()):
        if scenario not in SCENARIOS or retries not in (0, 1):
            raise ValueError("Unknown scenario or retry budget")
        self.rows = tuple(tuple(row) for row in rows)
        validate(self.rows)
        self.id = token_hex(12)
        self.digest = sha256(encode(self.rows)).hexdigest()
        self.scenario = scenario
        self.reg = registry or fixture("Nova-Test" if scenario == "bad-work" else "Nova")
        if scenario in ("fake-reviews", "impersonation"):
            for name in ("Echo", "Echo2"):
                self.reg.profiles[name] = Profile("Test", "review", "review")
        self.keys = {n: Ed25519PrivateKey.generate() for n in self.reg.profiles}
        self.pinned = {n: k.public_key() for n, k in self.keys.items()}
        self.social, self.retries = social, retries
        self.faults = set(faults)
        self.blocked, self.used = set(), set()
        self.floor, self.attempt = 1, 0
        self.events, self.decisions = [], []
        self.state, self.output, self.assignment = "DISCOVER", None, None
        self.proposal = None

    def log(self, kind, **details):
        self.events.append(dict(seq=len(self.events)+1, kind=kind,
                                attempt=self.attempt, **details))

    def stop(self):
        if self.state not in TERMINAL:
            self.assignment = None
            self.state = "STOPPED"
            self.log("Operator stopped execution")

    def discover(self):
        start = perf_counter_ns()
        choices = self.reg.discover(self.social, self.floor, self.blocked)
        alternative = self.reg.discover(False, blocked=self.blocked)
        self.decisions.append(dict(selected=choices, global_policy=alternative))
        pick = choices["winner"]
        if not pick:
            self.state = "ABSTAINED"
            self.log("No eligible analyst")
            return
        self.worker = pick["name"]
        owner = self.reg.profiles[self.worker].owner
        verifier = self.reg.discover(blocked={owner}, skill="audit")["winner"]
        if not verifier:
            self.state = "ABSTAINED"
            self.log("No independent verifier")
            return
        self.auditor = verifier["name"]
        self.attempt += 1
        self.assignment = dict(run=self.id, attempt=self.attempt, worker=self.worker,
                               auditor=self.auditor, nonce=token_hex(12), digest=self.digest,
                               skill=SKILL, deadline=monotonic()+300)
        self.state = "WORK"
        self.log("Partner selected", **pick, auditor=self.auditor,
                 discovery_us=(perf_counter_ns()-start)//1000)

    def sign(self, actor, kind, payload):
        body = dict(assignment=self.assignment, kind=kind, payload=payload)
        return body, self.keys[actor].sign(encode(body))

    def authorized(self, actor, kind, packet):
        body, signature = packet
        expected = {"result": self.worker, "verdict": self.auditor}
        if not self.assignment or body["assignment"] != self.assignment:
            return False
        if (expected.get(kind) != actor or body["kind"] != kind or
                monotonic() > self.assignment["deadline"] or
                (self.assignment["nonce"], kind) in self.used):
            return False
        try:
            self.pinned[actor].verify(signature, encode(body))
        except InvalidSignature:
            return False
        self.used.add((self.assignment["nonce"], kind))
        return True

    def work(self):
        if self.attempt == 1 and self.scenario in ("impersonation", "fake-reviews"):
            actors = ["Echo"] if self.scenario == "impersonation" else ["Echo", "Echo2"]
            kind = "result" if len(actors) == 1 else "review"
            for actor in actors:
                packet = self.sign(actor, kind, {"rating": 5})
                if self.authorized(self.worker, kind, packet):
                    raise AssertionError("Unassigned message accepted")
                self.log("Identity mismatch" if kind == "result" else "Unbacked review refused",
                         test_actor=actor, target=self.worker, actor_delta=0, target_delta=0)
        answer = analyze(self.rows, ignore_refunds=self.worker == "Nova-Test")
        if self.worker in self.faults or self.scenario == "all-fail":
            answer["drop"] += 100
        self.packet = self.sign(self.worker, "result", answer)
        self.proposal = answer
        self.log("Proposed result", actor=self.worker, store=answer["store"], drop=answer["drop"])
        self.state = "VERIFY"

    def verify(self):
        start = perf_counter_ns()
        if not self.authorized(self.worker, "result", self.packet):
            self.state = "ABSTAINED"
            self.log("Invalid or expired assignment")
            return
        answer = self.packet[0]["payload"]
        truth = audit(self.rows)
        differences = [key for key in truth if truth[key] != answer.get(key)]
        tier = self.decisions[-1]["selected"]["winner"]["tier"]
        if tier == 4:
            # Additional conservation check across all store totals.
            for week in (1, 2):
                actual = sum(pair[week-1] for pair in answer["totals"].values())
                if actual != sum(g-r for _, _, w, g, r in self.rows if w == week):
                    differences.append("conservation")
        verdict = self.sign(self.auditor, "verdict", dict(
            result_digest=sha256(encode(answer)).hexdigest(), mismatches=differences))
        if not self.authorized(self.auditor, "verdict", verdict):
            self.state = "ABSTAINED"
            self.log("Unverified verdict")
            return
        key = self.assignment["nonce"]
        before = self.reg.score(self.worker)
        self.reg.receipts[key] = Receipt("Atlas", self.worker, SKILL, not differences)
        self.log("Rejected" if differences else "Verified", actor=self.auditor,
                 worker=self.worker, mismatches=differences, expected_drop=truth["drop"],
                 before=before, after=self.reg.score(self.worker),
                 audit_us=(perf_counter_ns()-start)//1000)
        self.assignment = None
        if not differences:
            self.output = answer
            self.state = "ACCEPTED"
        elif self.attempt <= self.retries:
            self.blocked.add(self.reg.profiles[self.worker].owner)
            self.floor = tier + 1
            self.state = "DISCOVER"
            self.log("Reassign failed step", excluded=self.worker)
        else:
            self.state = "ABSTAINED"
            self.log("Retry budget exhausted")

    def step(self):
        if self.state not in TERMINAL:
            {"DISCOVER": self.discover, "WORK": self.work, "VERIFY": self.verify}[self.state]()

    def finish(self):
        while self.state not in TERMINAL:
            self.step()
        return self

    def trace(self):
        return dict(run=self.id, scenario=self.scenario, state=self.state, events=self.events,
                    decisions=self.decisions, output=self.output, input_digest=self.digest)
