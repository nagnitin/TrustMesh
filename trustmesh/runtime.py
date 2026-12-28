"""One local task per Run. Each step performs one bounded transition."""
import json
from dataclasses import asdict, replace
from hashlib import sha256
from secrets import token_hex
from time import perf_counter_ns, monotonic
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from .circles import fixture, Profile, Receipt, SKILL
from .sales import SALES, validate
from .intent import Task
from .agents import Planner, Analyst, Auditor, estimate

SCENARIOS = ("normal", "impersonation", "fake-reviews", "bad-work", "all-fail", "tool-gap")
TERMINAL = {"ACCEPTED", "STOPPED", "ABSTAINED"}


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


class Run:
    external = None
    remote_timeout = 2

    def use_process(self, mode="normal"):
        self.external = mode
        return self

    def unavailable(self, reason):
        self.log("External failure", actor=self.worker, reason=reason)
        self.assignment = None
        self.blocked.add(self.reg.profiles[self.worker].owner)
        self.floor = self.decisions[-1]["selected"]["winner"]["tier"] + 1
        self.state = "DISCOVER" if self.attempt <= self.retries else "ABSTAINED"

    def __init__(self, scenario="normal", rows=SALES, social=True, retries=1,
                 registry=None, faults=(), adaptive=True, task=Task(), *,
                 feeds=None, stale_feed=None, policy="owner", omissions=(), inference=None):
        if scenario not in SCENARIOS or retries not in (0, 1):
            raise ValueError("Unknown scenario or retry budget")
        self.task = task
        self.rows = tuple(tuple(row) for row in rows)
        validate(self.rows)
        self.id = token_hex(12)
        self.digest = sha256(encode(self.rows)).hexdigest()
        self.scenario = scenario
        self.reg = registry or fixture("Nova-Test" if scenario == "bad-work" else "Nova")
        if scenario == "tool-gap":
            self.reg.profiles["Nova"] = replace(self.reg.profiles["Nova"], tools=("gross-ledger",))
        self.planner = Planner(self.reg, self.rows, social, adaptive)
        self.planner.feeds = dict(feeds or {})
        self.stale_feed = stale_feed
        if policy not in ("owner", "diverse", "diagnosed"):
            raise ValueError("Unknown retry policy")
        self.policy = policy
        self.omissions = set(omissions)
        self.plan = self.planner.decompose(task, self.rows)
        self.inference = inference
        if inference and inference["method"] == "split":
            self.plan = replace(self.plan, source="split-ledgers",
                                checks=(*self.plan.checks, "weekly reconciliation"),
                                reason="Analyst chose separate gross and refund books with reconciliation.")
            self.planner.plan = self.plan
        if task.kind != "decline":
            self.planner.segment = task.kind + ":" + self.planner.segment
        self.begin(social, retries, faults)

    def begin(self, social, retries, faults):
        if self.scenario in ("fake-reviews", "impersonation"):
            for name in ("Echo", "Echo2"):
                self.reg.profiles[name] = Profile("Test", "review", "review")
        if self.scenario == "fake-reviews":
            self.reg.profiles["Luna"] = replace(self.reg.profiles["Luna"], owner="Test")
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
        decision = self.planner.snapshot(self.floor, self.blocked)
        decision["plan"] = asdict(self.plan)
        self.decisions.append(decision)
        choices = decision["selected"]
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
        decision["auditor"] = self.auditor
        if self.reg.analysis_skill == SKILL and pick["tier"] == 4 and "weekly reconciliation" not in self.plan.checks:
            self.plan = replace(self.plan, checks=(*self.plan.checks, "weekly reconciliation"))
            decision["plan"] = asdict(self.plan)
        self.attempt += 1
        self.assignment = dict(run=self.id, attempt=self.attempt, worker=self.worker,
                               auditor=self.auditor, nonce=token_hex(12), digest=self.digest,
                               skill=self.reg.analysis_skill, plan=asdict(self.plan), task=asdict(self.task), deadline=monotonic()+300)
        if self.planner.feeds:
            self.assignment["feed"] = self.planner.feeds[self.worker]
            decision["feed"] = self.assignment["feed"]
            decision["avoid_feed"] = self.planner.avoid_feed
        self.state = "WORK"
        self.log("Partner selected", **pick, auditor=self.auditor,
                 discovery_us=(perf_counter_ns()-start)//1000)

    def sign(self, actor, kind, payload):
        body = dict(assignment=self.assignment, kind=kind, payload=payload)
        return body, self.keys[actor].sign(encode(body))

    def sign_review(self, reviewer, subject, nonce, rating=5):
        body = dict(kind="review", reviewer=reviewer, target=subject, nonce=nonce, rating=rating)
        return body, self.keys[reviewer].sign(encode(body))

    def review(self, reviewer, nonce, packet):
        body, signature = packet
        try:
            self.pinned[reviewer].verify(signature, encode(body))
        except (InvalidSignature, KeyError, TypeError):
            return "invalid signature"
        if body.get("kind") != "review" or body.get("reviewer") != reviewer or body.get("nonce") != nonce:
            return "wrong assignment"
        receipt = self.reg.receipts.get(nonce)
        if not receipt or not receipt.segment or not receipt.passed or receipt.worker != body.get("target"):
            return "no completed audit"
        if reviewer != receipt.issuer:
            return "not requester"
        if self.reg.profiles[reviewer].owner == self.reg.profiles[receipt.worker].owner:
            return "same owner"
        if nonce in self.reg.reviews:
            return "duplicate"
        if type(body.get("rating")) is not int or not 1 <= body["rating"] <= 5:
            return "invalid rating"
        self.reg.reviews[nonce] = (receipt.worker, body["rating"])
        return "accepted"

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
        if self.external and self.attempt == 1:
            from .remote import request
            packet = request(self, self.external)
            if isinstance(packet, str):
                return self.unavailable(packet)
            body, sig = packet
            if body.get("assignment") != json.loads(encode(self.assignment)):
                return self.unavailable("wrong assignment")
            body["assignment"] = self.assignment
            try:
                self.pinned[self.worker].verify(sig, encode(body))
            except InvalidSignature:
                return self.unavailable("invalid signature")
            answer, tool = body["payload"], "external HTTP"
            try:
                self.summary(answer)
                if hasattr(self,"names"):
                    self.scale, self.selected, self.skipped = (answer[k] for k in ("scale","selected","skipped"))
            except (KeyError, TypeError):
                return self.unavailable("malformed")
            self.packet = packet
            self.log("External signature verified",actor=self.worker)
        else:
            answer, tool = self.propose()
            self.packet = self.sign(self.worker, "result", answer)
        self.proposal = answer
        self.log("Proposed result", tool=tool, actor=self.worker, **self.summary(answer))
        self.state = "VERIFY"

    def propose(self):
        stale = self.stale_feed is not None and self.assignment.get("feed") == self.stale_feed
        answer, tool = Analyst.solve(self.rows, self.plan, self.task,
                                     self.worker == "Nova-Test" or stale or self.worker in self.omissions)
        if self.worker in self.faults or self.scenario == "all-fail":
            answer[self.task.field] += 100
        return answer, tool

    def summary(self, answer):
        return dict(store=answer["store"], amount=answer[self.task.field])

    def inspect(self, answer, tier):
        return Auditor.inspect(self.rows, answer, tier, self.task, "weekly reconciliation" in self.plan.checks)

    def audit_details(self, truth):
        return dict(expected_amount=truth[self.task.field])

    def verify(self):
        start = perf_counter_ns()
        if not self.authorized(self.worker, "result", self.packet):
            self.state = "ABSTAINED"
            self.log("Invalid or expired assignment")
            return
        answer = self.packet[0]["payload"]
        tier = self.decisions[-1]["selected"]["winner"]["tier"]
        truth, differences, diagnosis = self.inspect(answer, tier)
        verdict = self.sign(self.auditor, "verdict", dict(
            result_digest=sha256(encode(answer)).hexdigest(), mismatches=differences, diagnosis=diagnosis))
        if not self.authorized(self.auditor, "verdict", verdict):
            self.state = "ABSTAINED"
            self.log("Unverified verdict")
            return
        key = self.assignment["nonce"]
        before = self.reg.score(self.worker)
        self.reg.receipts[key] = Receipt("Atlas", self.worker, self.reg.analysis_skill, not differences, self.planner.segment)
        self.log("Rejected" if differences else "Verified", actor=self.auditor,
                 worker=self.worker, mismatches=differences, diagnosis=diagnosis,
                 posterior=estimate(self.reg, self.worker, self.planner.segment), **self.audit_details(truth),
                 before=before, after=self.reg.score(self.worker),
                 audit_us=(perf_counter_ns()-start)//1000)
        self.assignment = None
        if not differences:
            self.output = answer
            self.state = "ACCEPTED"
        elif self.attempt <= self.retries:
            self.blocked.add(self.reg.profiles[self.worker].owner)
            signal = diagnosis in (Auditor.GROSS_MATCH, Auditor.REFUNDS_MISSING)
            switch = self.policy == "diverse" or (self.policy == "diagnosed" and signal)
            if switch and self.worker in self.planner.feeds:
                self.planner.avoid_feed = self.planner.feeds[self.worker]
                self.log("Prefer another feed", feed=self.planner.avoid_feed)
            self.floor = tier + 1
            self.plan = self.planner.decompose(self.task, self.rows, differences)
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
        return dict(run=self.id, inference=self.inference, plan=asdict(self.plan), task=dict(**asdict(self.task), label=self.task.label), segment=self.planner.segment, adaptive=self.planner.adaptive,
                    retries=self.retries, scenario=self.scenario, state=self.state, events=self.events,
                    decisions=self.decisions, output=self.output, input_digest=self.digest)
