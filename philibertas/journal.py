"""Transactional local journal. OS account and SQLite file custody are trusted."""
from contextlib import contextmanager
import sqlite3

from .phiir import RecordError, canonical_bytes, content_digest, decode, validate

VERSION = 1
CREATE_RECORDS = """
CREATE TABLE versions (
    object_id TEXT NOT NULL,
    version INTEGER NOT NULL CHECK(version >= 1),
    digest TEXT NOT NULL,
    parent_digest TEXT,
    body BLOB NOT NULL,
    PRIMARY KEY (object_id, version),
    UNIQUE (object_id, digest),
    CHECK((version = 1) = (parent_digest IS NULL)),
    FOREIGN KEY (object_id, parent_digest) REFERENCES versions(object_id, digest)
) STRICT"""
CREATE_REFS = """
CREATE TABLE evidence_refs (
    source_id TEXT NOT NULL,
    source_digest TEXT NOT NULL,
    target_id TEXT NOT NULL,
    target_version INTEGER NOT NULL CHECK(target_version = 1),
    PRIMARY KEY (source_id, source_digest, target_id),
    FOREIGN KEY (source_id, source_digest) REFERENCES versions(object_id, digest),
    FOREIGN KEY (target_id, target_version) REFERENCES versions(object_id, version)
) STRICT"""


class JournalError(ValueError):
    """A journal admission, migration or integrity check failed."""


class Journal:
    def __init__(self, filename):
        self._db = sqlite3.connect(filename, isolation_level=None, timeout=5)
        self._db.row_factory = sqlite3.Row
        self._db.execute("PRAGMA foreign_keys=ON")
        try:
            self._upgrade()
            self.check_integrity()
        except BaseException:
            self.close()
            raise

    def close(self):
        self._db.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    @contextmanager
    def transaction(self):
        if self._db.in_transaction:
            # Nested callers must not leave a half-write if their refusal is caught.
            self._db.execute("SAVEPOINT philibertas_nested")
            try:
                yield
                self._db.execute("RELEASE philibertas_nested")
            except BaseException:
                self._db.execute("ROLLBACK TO philibertas_nested")
                self._db.execute("RELEASE philibertas_nested")
                raise
            return
        self._db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self._db.execute("COMMIT")
        except BaseException:
            if self._db.in_transaction:
                self._db.execute("ROLLBACK")
            raise

    def _upgrade(self):
        with self.transaction():
            version = self._db.execute("PRAGMA user_version").fetchone()[0]
            if version == VERSION:
                return
            if version != 0:
                raise JournalError("Unsupported database schema version")
            objects = {r[0]: r[1] for r in self._db.execute(
                "SELECT name,type FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%'")}
            if objects not in ({}, {"legacy_records": "table"}):
                raise JournalError("Unrecognized unversioned database")
            self._db.execute(CREATE_RECORDS)
            self._db.execute(CREATE_REFS)
            if objects:
                signature = [(r["name"], r["type"], r["notnull"], r["pk"])
                             for r in self._db.execute("PRAGMA table_info(legacy_records)")]
                if signature != [("body", "BLOB", 1, 0)]:
                    raise JournalError("Unrecognized legacy table")
                legacy = [decode(r[0]) for r in self._db.execute(
                    "SELECT body FROM legacy_records ORDER BY rowid")]
                for record in sorted(legacy, key=lambda r: r["kind"] != "EvidenceRecord"):
                    self._append(record, None)
                self._db.execute("DROP TABLE legacy_records")
            for table in ("versions", "evidence_refs"):
                for operation in ("UPDATE", "DELETE"):
                    self._db.execute(f"CREATE TRIGGER {table}_no_{operation.lower()} "
                                     f"BEFORE {operation} ON {table} BEGIN "
                                     "SELECT RAISE(ABORT, 'append-only table'); END")
            self._db.execute("PRAGMA user_version=1")

    def append(self, record, *, expected_parent=None):
        with self.transaction():
            return self._append(record, expected_parent)

    def _append(self, record, expected_parent):
        validate(record)
        body = canonical_bytes(record)
        digest = content_digest(record)
        object_id = record["id"]
        prev = self._db.execute(
            "SELECT version,digest,body FROM versions WHERE object_id=? ORDER BY version DESC LIMIT 1",
            (object_id,)).fetchone()
        if prev is None:
            if expected_parent is not None:
                raise JournalError("Missing parent")
            version = 1
        else:
            if expected_parent != prev["digest"]:
                raise JournalError("Stale or missing expected parent")
            if record["kind"] != "Claim" or decode(prev["body"])["kind"] != record["kind"]:
                raise JournalError("Only claims may gain versions")
            if self._db.execute("SELECT 1 FROM versions WHERE object_id=? AND digest=?",
                                (object_id, digest)).fetchone():
                raise JournalError("Duplicate version")
            version = prev["version"] + 1
        for evidence in record.get("evidence_ids", []):
            target = self._db.execute("SELECT body FROM versions WHERE object_id=? AND version=1",
                                      (evidence,)).fetchone()
            if target is None or decode(target["body"])["kind"] != "EvidenceRecord":
                raise JournalError("Evidence target is missing or is not evidence")
        self._db.execute("INSERT INTO versions VALUES(?,?,?,?,?)",
                         (object_id, version, digest, expected_parent, body))
        self._db.executemany("INSERT INTO evidence_refs VALUES(?,?,?,1)",
                             [(object_id, digest, target) for target in record.get("evidence_ids", [])])
        return digest

    def history(self, object_id):
        return tuple((r["digest"], decode(r["body"])) for r in self._db.execute(
            "SELECT digest,body FROM versions WHERE object_id=? ORDER BY version", (object_id,)))

    def records(self, kind):
        """Stable ordered view of all records of a kind (all revisions, not just tip)."""
        records = []
        for row in self._db.execute("SELECT digest,body FROM versions ORDER BY object_id,version"):
            body = decode(row["body"])
            if body["kind"] == kind:
                records.append((row["digest"], body))
        return tuple(records)

    def check_integrity(self):
        try:
            with self.transaction():
                db = self._db
                if ([r[0] for r in db.execute("PRAGMA integrity_check")] != ["ok"]
                        or db.execute("PRAGMA foreign_key_check").fetchone() is not None):
                    raise JournalError("SQLite integrity check failed")
                prior = {}
                expected = set()
                evidence = set()
                for row in db.execute("SELECT * FROM versions ORDER BY object_id,version"):
                    key = row["object_id"]
                    rec = decode(row["body"])
                    digest = row["digest"]
                    n, parent = prior.get(key, (0, None))
                    if (key != rec["id"] or row["body"] != canonical_bytes(rec)
                            or digest != content_digest(rec) or row["version"] != n + 1
                            or row["parent_digest"] != parent or (n and rec["kind"] != "Claim")):
                        raise JournalError("Invalid version chain")
                    if rec["kind"] == "EvidenceRecord":
                        evidence.add(key)
                    prior[key] = (n + 1, digest)
                    expected.update((key, digest, target, 1) for target in rec.get("evidence_ids", []))
                actual = {tuple(r) for r in db.execute(
                    "SELECT source_id,source_digest,target_id,target_version FROM evidence_refs")}
                if actual != expected or any(item[2] not in evidence for item in actual):
                    raise JournalError("Invalid evidence references")
                required = {f"{table}_no_{op}" for table in ("versions", "evidence_refs")
                            for op in ("update", "delete")}
                triggers = {r[0] for r in db.execute(
                    "SELECT name FROM sqlite_schema WHERE type='trigger'")}
                if triggers != required:
                    raise JournalError("Missing or unexpected journal guards")
        except (RecordError, sqlite3.DatabaseError) as exc:
            raise JournalError("Corrupt or incompatible journal") from exc
