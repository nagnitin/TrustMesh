"""Two data custodians, each with only its own signed column."""
from secrets import token_hex
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from .circles import Profile, Registry, Receipt
from .runtime import encode
from .owners import Owners
from .sales import SALES


class Source:
    def __init__(self, role, data):
        self.role, self.data = role, tuple(data)
        self.key = Ed25519PrivateKey.generate()

    def deliver(self, nonce):
        body = dict(role=self.role, rows=self.data, total=sum(self.data), nonce=nonce)
        return body,self.key.sign(encode(body))


class Dishonest(Source):
    def deliver(self, nonce):
        body,_ = super().deliver(nonce)
        body["total"] += 100
        return body,self.key.sign(encode(body))


def combine(rows=SALES, dishonest=None, missing=None):
    roles = ("gross","refunds")
    sources, profiles, expected = {}, {}, {}
    owners = Owners({"Till","Returns","Sentinel"})
    for i,name in enumerate(("Till","Returns")):
        role = roles[i]
        values = tuple(row[i+3] for row in rows)
        expected[role] = values
        cls = Dishonest if dishonest == role else Source
        sources[name] = cls(role,values)
        profiles[name] = Profile(name,role,"provide")
        owners.issue(name,name,sources[name].key.public_key())
    reg = Registry(profiles)
    nonce = token_hex(12)
    packets, events = {}, []
    for role in roles:
        name = reg.discover(skill=role)["winner"]["name"]
        source = sources[name]
        reason = "missing input"
        if role != missing:
            body,sig = source.deliver(nonce)
            key = source.key.public_key()
            reason = owners.check(profiles[name].owner,name,key)
            if reason == "certified":
                try:
                    key.verify(sig,encode(body))
                    reason = "input mismatch"
                    if (body["role"] == role and body["nonce"] == nonce and
                            body["rows"] == expected[role] and sum(body["rows"]) == body["total"]):
                        packets[role] = body
                        reason = "signed input verified"
                except InvalidSignature:
                    reason = "invalid signature"
        reg.receipts[role] = Receipt("Atlas",name,role,role in packets)
        events.append(dict(agent=name,role=role,reason=reason,trust=reg.score(name,role),
                           amount=packets[role]["total"] if role in packets else None))
    net = None
    if len(packets)==2:
        candidate = packets["gross"]["total"] - packets["refunds"]["total"]
        check = sum(g-r for g,r in zip(packets["gross"]["rows"],packets["refunds"]["rows"],strict=True))
        if candidate == check:
            net = candidate
    return dict(inputs=events,net=net)
