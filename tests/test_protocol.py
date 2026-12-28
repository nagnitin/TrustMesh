import unittest
from dataclasses import replace
from trustmesh.runtime import Run
from trustmesh.dataset import CSVRun


class Protocol(unittest.TestCase):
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
