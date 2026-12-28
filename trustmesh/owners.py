"""Local demonstration authority. Approval is an explicit deployment decision."""
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


class Owners:
    def __init__(self, approved):
        self.signers = {o:Ed25519PrivateKey.generate() for o in approved}
        self.roots = {o:k.public_key() for o,k in self.signers.items()}
        self.certs = {}

    def issue(self, owner, agent, public):
        if owner not in self.signers:
            return "unknown owner"
        self.certs[agent] = self.signers[owner].sign(agent.encode()+public.public_bytes_raw())
        return "certified"

    def check(self, owner, agent, public):
        if owner not in self.roots:
            return "unknown owner"
        try:
            self.roots[owner].verify(self.certs[agent], agent.encode()+public.public_bytes_raw())
        except (InvalidSignature, KeyError):
            return "invalid certificate"
        return "certified"
