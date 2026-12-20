import unittest
from philibertas.gear import KnowledgeGear, record
from philibertas.journal import Journal, JournalError


class KnowledgeGearTests(unittest.TestCase):
    def setUp(self):
        self.journal = self.enterContext(Journal(":memory:"))
        self.gear = KnowledgeGear(self.journal)

    def evidence(self, ident, classification, description):
        return record("EvidenceRecord", ident, source="local:number-theory-fixture",
                      attributed_to="tester", classification=classification, description=description)

    def test_examples_and_counterexample_do_not_self_verify(self):
        original = self.gear.claim("c", "Every prime is odd", "author")
        self.gear.attach("c", original, self.evidence("e", "example", "3, 5, 7"), "link.1")
        self.assertEqual(self.gear.view("c", original)["inquiry_status"], "unverified")
        self.gear.attach("c", original, self.evidence("ce", "counterexample", "2"), "link.2")
        self.assertEqual(self.gear.view("c", original)["inquiry_status"], "counterexample_submitted")
        revised = self.gear.revise("c", expected_parent=original,
                                   statement="Every prime greater than 2 is odd",
                                   author_id="author", reason="Account for 2", revision_id="r")
        self.assertEqual(self.gear.get("c", original)["statement"], "Every prime is odd")
        self.assertEqual(self.gear.evidence("c", revised), ())
        self.assertEqual(self.journal.records("RevisionEvent")[0][1]["prior_digest"], original)

    def test_attach_refuses_invalid_or_conflicting_target(self):
        d = self.gear.claim("c", "Every prime is odd", "author")
        with self.assertRaises(JournalError):
            self.gear.attach("c", "e"*64, self.evidence("e", "example", "3"), "source")
        self.assertEqual(self.journal.history("e"), ())
        with self.assertRaises(JournalError):
            self.gear.attach("c", d, self.evidence("e", "example", "3"), "c")
        self.assertEqual(self.journal.history("e"), ())
        self.assertEqual(self.gear.evidence("c", d), ())

    def test_revision_rolls_back_if_receipt_cannot_be_recorded(self):
        d = self.gear.claim("c", "Every prime is odd", "author")
        with self.assertRaises(JournalError):
            self.gear.revise("c", expected_parent=d, statement="A new claim",
                             author_id="author", reason="correct", revision_id="c")
        self.assertEqual(len(self.journal.history("c")), 1)
