import unittest

from philibertas.gear import KnowledgeGear, record
from philibertas.guardian import CREATE_CLAIM, Denied, Grant, Guardian, grant_ref
from philibertas.journal import Journal
from philibertas.phiir import content_digest


class GuardianTests(unittest.TestCase):
    def setUp(self):
        self.journal = self.enterContext(Journal(":memory:"))
        self.gear = KnowledgeGear(self.journal)
        self.now = 10
        self.args = dict(actor="author", claim_id="c", statement="A scoped request")
        self.target = "claim-digest:" + content_digest(
            record("Claim", "c", statement=self.args["statement"], author_id="author"))

    def grant(self, *, allowed=True):
        return Grant("grant", "author", CREATE_CLAIM, self.target, 0, 20, allowed)

    def test_exact_content_one_use_no_permission_from_verification(self):
        g = self.grant()
        guardian = Guardian([g], clock=lambda: self.now)
        ref = grant_ref("ref", g)
        imported = record("VerificationResult", "v", subject_id="c", subject_digest="0"*64,
                          verifier_id="x", method="fixture", outcome="verified",
                          evidence_ids=[], detail="Untrusted input.")
        for evidence in (imported, None):
            with self.assertRaises(Denied):
                guardian.create_claim(self.gear, evidence, **self.args)
        with self.assertRaisesRegex(Denied, "scope"):
            guardian.create_claim(self.gear, ref, **{**self.args, "statement": "Replacement"})
        self.assertEqual(self.journal.history("c"), ())
        guardian.create_claim(self.gear, ref, **self.args)
        with self.assertRaisesRegex(Denied, "already used"):
            guardian.create_claim(self.gear, ref, **self.args)
        self.assertEqual(len(self.journal.history("c")), 1)

    def test_denied_expired_revoked_missing_and_prohibited(self):
        g = self.grant()
        for state in ("denied", "expired", "revoked", "missing", "prohibited"):
            with self.subTest(state=state):
                self.now = 20 if state == "expired" else 10
                owned = self.grant(allowed=state != "denied")
                guardian = Guardian([] if state == "missing" else [owned], clock=lambda: self.now)
                ref = grant_ref("r", g)
                if state == "revoked":
                    guardian.revoke(g.id)
                if state == "prohibited":
                    with self.assertRaisesRegex(Denied, "prohibited"):
                        guardian._check(ref, actor=g.actor, action="shell.run", target=g.target)
                else:
                    with self.assertRaises(Denied):
                        guardian.create_claim(self.gear, ref, **self.args)
                self.assertEqual(self.journal.history("c"), ())

    def test_reject_clock_regression(self):
        g = self.grant()
        guardian = Guardian([g], clock=lambda: self.now)
        ref = grant_ref("r", g)
        guardian._check(ref, actor=g.actor, action=g.action, target=g.target)
        self.now -= 1
        with self.assertRaisesRegex(Denied, "regressed"):
            guardian.create_claim(self.gear, ref, **self.args)
        self.assertEqual(self.journal.history("c"), ())
