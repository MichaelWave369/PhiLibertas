import unittest

from philibertas.gear import KnowledgeGear, record
from philibertas.journal import Journal, JournalError
from philibertas.verification import Verifiers, prime_parity_v1


class VerificationTests(unittest.TestCase):
    def setUp(self):
        self.journal = self.enterContext(Journal(":memory:"))
        self.gear = KnowledgeGear(self.journal)
        self.verifiers = Verifiers({"prime-parity.v1": prime_parity_v1,
                                    "fixture-fail.v1": lambda *_: 1 / 0})

    def verdict(self, digest, ID, ver="prime-parity.v1"):
        return self.verifiers.verify(self.gear, "c", digest, verifier_id=ver, result_id=ID)

    def test_experiment_a_preserves_all_verdicts(self):
        first = self.gear.claim("c", "Every prime is odd", "author")
        for ident, label, detail in [("examples", "example", "3, 5, 7"),
                                     ("two", "counterexample", "2")]:
            e = record("EvidenceRecord", ident, source="local:math-fixture", attributed_to="peer",
                       classification=label, description=detail)
            self.gear.attach("c", first, e, "link."+ident)
            self.assertEqual(self.verdict(first, "v."+ident)["outcome"],
                             "unsupported" if label == "example" else "refuted")
        revised = self.gear.revise("c", expected_parent=first, statement="Every prime greater than 2 is odd",
                                   author_id="author", reason="Accept counterexample", revision_id="revision")
        self.assertEqual(self.verdict(revised, "v.revised")["outcome"], "verified")
        self.assertEqual(len(self.journal.records("VerificationResult")), 3)
        self.assertEqual(self.gear.get("c", first)["statement"], "Every prime is odd")

    def test_fabricated_result_is_not_accepted(self):
        d = self.gear.claim("c", "Every prime is odd", "author")
        false = record("VerificationResult", "forgery", subject_id="c", subject_digest=d,
                       verifier_id="prime-parity.v1", method="prime-parity.v1", outcome="verified",
                       evidence_ids=[], detail="I said so")
        self.journal.append(false)  # A typed imported record is not authoritative.
        self.assertFalse(self.verifiers.review(self.gear, false))
        with self.assertRaises(JournalError):
            self.verdict(d, "untrusted", "unknown")

    def test_outside_scope_and_failed_verifier_are_distinct(self):
        d = self.gear.claim("c", "An unknown statement", "author")
        self.assertEqual(self.verdict(d, "outside")["outcome"], "undetermined")
        self.assertEqual(self.verdict(d, "failure", "fixture-fail.v1")["outcome"], "failed")
