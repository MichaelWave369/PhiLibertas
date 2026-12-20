import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from philibertas.phiir import SCHEMA, canonical_bytes, content_digest
from philibertas.journal import Journal, JournalError


def record(kind, ident, **fields):
    return dict(schema=SCHEMA, kind=kind, id=ident, **fields)


def claim(statement="Every prime is odd", ident="claim"):
    return record("Claim", ident, author_id="human", statement=statement)


class JournalTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.filename = Path(tmp.name) / "store.sqlite"

    def test_history_is_exact_prefix_after_restart(self):
        with Journal(self.filename) as journal:
            first = journal.append(claim())
            original = journal.history("claim")
            with self.assertRaises(JournalError):
                journal.append(claim("Other"))
            next_digest = journal.append(claim("Every prime greater than 2 is odd"), expected_parent=first)
            with self.assertRaises(JournalError):
                journal.append(claim(), expected_parent=next_digest)
        with Journal(self.filename) as journal:
            self.assertEqual(journal.history("claim")[:1], original)
            self.assertEqual(journal.history("claim")[-1][0], next_digest)

    def test_transaction_failure_has_no_partial_records(self):
        with Journal(self.filename) as journal:
            with self.assertRaises(RuntimeError):
                with journal.transaction():
                    journal.append(claim())
                    raise RuntimeError("fixture failure")
            self.assertEqual(journal.history("claim"), ())

    def test_missing_evidence_refused_before_any_insert(self):
        with Journal(self.filename) as journal:
            obj = record("DissentRecord", "d", subject_id="claim", subject_digest="f"*64,
                         author_id="peer", objection="Missing proof", evidence_ids=["source"])
            with self.assertRaises(JournalError):
                journal.append(obj)
            journal.append(record("EvidenceRecord", "source", source="local:fixture", attributed_to="peer",
                                  classification="example", description="3 is odd"))
            self.assertEqual(journal.append(obj), content_digest(obj))
            journal.check_integrity()

    def test_migration_and_rollback_of_recognized_format(self):
        with sqlite3.connect(self.filename) as conn:
            conn.execute("CREATE TABLE legacy_records (body BLOB NOT NULL)")
            conn.executemany("INSERT INTO legacy_records VALUES(?)",
                             [(canonical_bytes(claim()),), (canonical_bytes(claim()),)])
        with self.assertRaises(JournalError):
            Journal(self.filename)
        with sqlite3.connect(self.filename) as conn:
            self.assertEqual(conn.execute("PRAGMA user_version").fetchone()[0], 0)
            self.assertEqual(conn.execute("SELECT count(*) FROM legacy_records").fetchone()[0], 2)
            conn.execute("DELETE FROM legacy_records WHERE rowid=2")
        with Journal(self.filename) as journal:
            self.assertEqual(journal.history("claim"), ((content_digest(claim()), claim()),))
        with Journal(self.filename) as journal:
            self.assertEqual(len(journal.history("claim")), 1)

    def test_append_only_and_corruption_rejected(self):
        with Journal(self.filename) as journal:
            journal.append(claim())
        with sqlite3.connect(self.filename) as conn:
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("DELETE FROM versions")
            conn.execute("DROP TRIGGER versions_no_update")
            conn.execute("UPDATE versions SET body=?", (canonical_bytes(claim("corrupt")),))
        with self.assertRaisesRegex(JournalError, "version chain"):
            Journal(self.filename)

    def test_unknown_database_untouched(self):
        with sqlite3.connect(self.filename) as conn:
            conn.execute("PRAGMA user_version=99")
        with self.assertRaises(JournalError):
            Journal(self.filename)
        with sqlite3.connect(self.filename) as conn:
            self.assertEqual(conn.execute("PRAGMA user_version").fetchone()[0], 99)
