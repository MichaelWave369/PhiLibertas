import json
from pathlib import Path
import unittest

from philibertas import phiir

ROOT = Path(__file__).resolve().parents[1]


class PhiIRTests(unittest.TestCase):
    def claim(self, **change):
        return {"schema": phiir.SCHEMA, "kind": "Claim", "id": "c.1",
                "author_id": "author", "statement": "Prime Φ", **change}

    def test_exact_encoding_independent_of_field_order(self):
        expected = ('{"author_id":"author","id":"c.1","kind":"Claim",'
                    '"schema":"philibertas.phiir.v1","statement":"Prime Φ"}').encode()
        record = self.claim()
        self.assertEqual(phiir.canonical_bytes(record), expected)
        self.assertEqual(phiir.decode(expected), record)
        self.assertEqual(phiir.content_digest(record), phiir.content_digest(dict(reversed(list(record.items())))))
        self.assertNotEqual(phiir.content_digest(record), phiir.content_digest(self.claim(statement="Other")))

    def test_reject_unknown_invalid_and_ambiguous_data(self):
        cases = [self.claim(schema="v2"), self.claim(extra=True),
                 self.claim(kind=[]), self.claim(id="c.1\n"),
                 self.claim(id=False), self.claim(statement=" "), self.claim(statement=chr(0xD800))]
        for record in cases:
            with self.subTest(record=repr(record)), self.assertRaises(phiir.RecordError):
                phiir.canonical_bytes(record)
        for data in [b'{"id":"a","id":"b"}', b'\xff', b'{}', b'[' * 3000]:
            with self.subTest(size=len(data)), self.assertRaises(phiir.RecordError):
                phiir.decode(data)

    def test_all_eight_contracts_match_schema(self):
        schema = json.loads((ROOT / "schemas/phiir-v1.schema.json").read_text())
        values = {"id": "id:1", "text": "A record", "digest": "e" * 64,
                  "optional_digest": None, "ids": ["id:1"]}
        self.assertEqual(len(schema["oneOf"]), 8)
        for spec in schema["oneOf"]:
            properties = spec["properties"]
            kind = properties["kind"]["const"]
            refs = {k: v["$ref"].split("/")[-1] for k, v in properties.items() if k not in {"schema", "id", "kind"}}
            self.assertEqual(refs, phiir._FIELDS[kind])
            self.assertEqual(set(spec["required"]), set(properties))
            self.assertFalse(spec["additionalProperties"])
            record = {"kind": kind, "schema": phiir.SCHEMA, "id": "record"}
            for field, rule in refs.items():
                if rule in phiir._ENUM:
                    self.assertEqual(schema["$defs"][rule]["enum"], phiir._ENUM[rule])
                    record[field] = phiir._ENUM[rule][0]
                else:
                    record[field] = values[rule]
            with self.subTest(kind=kind):
                self.assertEqual(phiir.decode(phiir.canonical_bytes(record)), record)
                self.assertEqual(getattr(phiir, kind).__required_keys__, set(properties))

    def test_duplicates_in_evidence_references_rejected(self):
        record = {"schema": phiir.SCHEMA, "kind": "DissentRecord", "id": "d",
                  "subject_id": "c", "subject_digest": "0" * 64, "author_id": "peer",
                  "objection": "No evidence yet.", "evidence_ids": ["x", "x"]}
        with self.assertRaises(phiir.RecordError):
            phiir.validate(record)
        record["evidence_ids"] = []
        phiir.validate(record)
