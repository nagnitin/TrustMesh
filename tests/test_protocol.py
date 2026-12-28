import unittest
from dataclasses import replace
from trustmesh.runtime import Run, Ed25519PrivateKey
from trustmesh.dataset import CSVRun


class Protocol(unittest.TestCase):
    def test_unapproved_and_alias_reviews(self):
        for r in (Run(),CSVRun(["X"],[("1",)],"sum X")):
            r.finish()
            nonce = list(r.reg.receipts)[-1]
            for i in range(10):
                name = f"alias{i}"
                r.reg.profiles[name] = replace(r.reg.profiles["Atlas"],owner="Test")
                r.keys[name] = Ed25519PrivateKey.generate()
                r.pinned[name] = r.keys[name].public_key()
                r.owners.issue("Test",name,r.pinned[name])
                packet = r.sign_review(name,r.worker,nonce)
                self.assertEqual(r.review(name,nonce,packet),"not requester")
                r.reg.profiles[name] = replace(r.reg.profiles[name],owner=name)
                self.assertEqual(r.review(name,nonce,packet),"unknown owner")
            self.assertFalse(r.reg.reviews)

    def test_owners(self):
        r = Run()
        for i in range(20):
            key = r.pinned["Iris"]
            name = f"alias{i}"
            self.assertEqual(r.owners.issue("Test",name,key),"certified")
            self.assertEqual(r.owners.check("Test",name,key),"certified")
            self.assertEqual(r.owners.issue(name,name,key),"unknown owner")
            self.assertEqual(r.owners.check(name,name,key),"unknown owner")
        self.assertEqual(r.owners.check("Atlas","Atlas",key),"invalid certificate")
        r.step()
        r.step()
        self.assertEqual(r.identity(r.auditor),"certified")
        r.reg.profiles[r.auditor] = replace(r.reg.profiles[r.auditor],owner="outsider")
        self.assertEqual(r.identity(r.auditor),"unknown owner")
        self.assertEqual(r.finish().events[-1]["kind"],"Unverified verdict")

    def test_sources(self):
        from trustmesh.team import combine
        from trustmesh.sales import SALES
        result = combine()
        self.assertEqual(result["net"],sum(r[3]-r[4] for r in SALES))
        for i,role in enumerate(("gross","refunds")):
            self.assertEqual(result["inputs"][i]["reason"],"signed input verified")
            for key,reason in (("dishonest","input mismatch"),("missing","missing input")):
                bad = combine(**{key:role})
                self.assertIsNone(bad["net"])
                self.assertEqual(bad["inputs"][i]["reason"],reason)
                self.assertEqual(bad["inputs"][i]["trust"],1/3)
                self.assertEqual(bad["inputs"][1-i]["trust"],2/3)

    def test_cold(self):
        for r in (Run(),CSVRun(["X"],[("1",)],"sum X")):
            r.cold_start()
            self.assertFalse(r.reg.receipts)
            r.finish()
            self.assertEqual(r.reg.score(r.worker),2/3)
            self.assertEqual(r.events[-1]["kind"],"Verified")

    def test_process(self):
        for mode, reason in [("normal",None),("crash","disconnected"),("timeout","timeout"),
                             ("malformed","malformed"),("wrong-key","invalid signature"),("replay","wrong assignment")]:
            for r in (Run(),CSVRun(["X"],[("1",)],"sum X")):
                r.use_process(mode)
                r.remote_timeout = .6
                r.finish()
                self.assertEqual(r.state,"ACCEPTED",r.events)
                if reason:
                    self.assertEqual(next(e["reason"] for e in r.events if e["kind"]=="External failure"),reason)
                    self.assertEqual(r.attempt,2)
                else:
                    self.assertIn("External signature verified",[e["kind"] for e in r.events])
                    self.assertNotIn(r.worker,r.keys)

    def test_reviews(self):
        for r in (Run(), CSVRun(["X"], [("1",)], "sum X")):
            r.finish()
            n = list(r.reg.receipts)[-1]
            a, w = "Atlas", r.worker
            score = r.reg.score(w)
            p = r.sign_review(a,w,n)
            self.assertEqual(r.review(a,n,r.sign_review("Iris",w,n)), "invalid signature")
            self.assertEqual(r.review(a,"x",r.sign_review(a,w,"x")), "no completed audit")
            self.assertEqual(r.review(a,"x",p), "wrong assignment")
            self.assertEqual(r.review("Iris",n,r.sign_review("Iris",w,n)), "not requester")
            old = r.reg.profiles[w]
            r.reg.profiles[w] = replace(old,owner=r.reg.profiles[a].owner)
            self.assertEqual(r.review(a,n,p), "same owner")
            r.reg.profiles[w] = old
            self.assertEqual(r.review(a,n,p), "accepted")
            self.assertEqual(r.review(a,n,p), "duplicate")
            self.assertEqual(r.reg.score(w),score)
            self.assertEqual(r.reg.review_score(w),5)
