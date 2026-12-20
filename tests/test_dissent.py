from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from philibertas.dissent import DissentLedger
from philibertas.gear import KnowledgeGear, record
from philibertas.journal import Journal, JournalError


class DissentTests(unittest.TestCase):
    def test_unresolved_disagreements_survive_restart_and_revision(self):
        with TemporaryDirectory() as directory:
            fn = Path(directory) / "d.sqlite"
            with Journal(fn) as journal:
                gear = KnowledgeGear(journal)
                ledger = DissentLedger(gear)
                d = gear.claim("c", "Original claim", "one")
                t = gear.claim("other", "Competing claim", "two")
                ledger.submit("c", d, ident="d", author="two", objection="I disagree.")
                ledger.record_competing_claim("c", d, "other", t, link_id="l")
                new = gear.revise("c", expected_parent=d, statement="Revised", author_id="one",
                                  reason="New observation", revision_id="r")
            with Journal(fn) as journal:
                gear = KnowledgeGear(journal)
                ledger = DissentLedger(gear)
                item, = ledger.disagreements("c", d)
                self.assertEqual(item["record"]["author_id"], "two")
                self.assertEqual(item["evidence_status"], "no_evidence_submitted")
                self.assertEqual(ledger.disagreements("c", new), ())
                self.assertEqual(ledger.competing_claims("other", t)[0][0], d)
                self.assertEqual(gear.evidence("c", d), ())

    def test_citation_is_not_a_verdict(self):
        with Journal(":memory:") as journal:
            gear = KnowledgeGear(journal)
            ledger = DissentLedger(gear)
            d = gear.claim("c", "Claim", "one")
            with self.assertRaises(JournalError):
                ledger.submit("c", d, ident="d", author="two", objection="Disagree", evidence_ids=["e"])
            journal.append(record("EvidenceRecord", "e", source="local:example", attributed_to="two",
                                  classification="assertion", description="A statement."))
            ledger.submit("c", d, ident="d", author="two", objection="Disagree", evidence_ids=["e"])
            self.assertEqual(ledger.disagreements("c", d)[0]["evidence_status"], "attached_unverified")
            with self.assertRaises(JournalError):
                ledger.record_competing_claim("c", d, "c", d, link_id="l")
