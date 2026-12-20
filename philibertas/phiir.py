"""Versioned PhiIR validation. A well-formed record never conveys trust or authority."""
import hashlib
import json
import re
from typing import Literal, TypedDict

SCHEMA = "philibertas.phiir.v1"
MAX_WIRE = 524_288
_ID = re.compile(r"[a-zA-Z0-9][-a-zA-Z0-9._:]{0,127}")
_DIGEST = re.compile(r"[0-9a-f]{64}")


class Header(TypedDict):
    schema: Literal["philibertas.phiir.v1"]
    id: str


class Claim(Header):
    kind: Literal["Claim"]
    statement: str
    author_id: str


class EvidenceRecord(Header):
    kind: Literal["EvidenceRecord"]
    source: str
    attributed_to: str
    classification: str
    description: str


class Relationship(Header):
    kind: Literal["Relationship"]
    subject_id: str
    object_id: str
    relation: str


class VerificationResult(Header):
    kind: Literal["VerificationResult"]
    subject_id: str
    subject_digest: str
    verifier_id: str
    method: str
    outcome: str
    evidence_ids: list[str]
    detail: str


class RevisionEvent(Header):
    kind: Literal["RevisionEvent"]
    subject_id: str
    prior_digest: str
    next_digest: str
    author_id: str
    reason: str


class DissentRecord(Header):
    kind: Literal["DissentRecord"]
    subject_id: str
    subject_digest: str
    author_id: str
    objection: str
    evidence_ids: list[str]


class InteractionReceipt(Header):
    kind: Literal["InteractionReceipt"]
    request_id: str
    sender_id: str
    responder_id: str
    observer_id: str
    nonce: str
    request_digest: str
    response_digest: str | None
    classification: str


class AuthorizationReference(Header):
    kind: Literal["AuthorizationReference"]
    grant_id: str
    actor_id: str
    action: str
    target_id: str


InquiryRecord = Claim | EvidenceRecord | Relationship | VerificationResult | RevisionEvent | DissentRecord | InteractionReceipt | AuthorizationReference

_FIELDS = {
    "Claim": {
        "statement": "text",
        "author_id": "id"
    },
    "EvidenceRecord": {
        "source": "text",
        "attributed_to": "text",
        "classification": "evidence",
        "description": "text"
    },
    "Relationship": {
        "subject_id": "id",
        "object_id": "id",
        "relation": "relation"
    },
    "VerificationResult": {
        "subject_id": "id",
        "subject_digest": "digest",
        "verifier_id": "id",
        "method": "text",
        "outcome": "outcome",
        "evidence_ids": "ids",
        "detail": "text"
    },
    "RevisionEvent": {
        "subject_id": "id",
        "prior_digest": "digest",
        "next_digest": "digest",
        "author_id": "id",
        "reason": "text"
    },
    "DissentRecord": {
        "subject_id": "id",
        "subject_digest": "digest",
        "author_id": "id",
        "objection": "text",
        "evidence_ids": "ids"
    },
    "InteractionReceipt": {
        "request_id": "id",
        "sender_id": "id",
        "responder_id": "id",
        "observer_id": "id",
        "nonce": "id",
        "request_digest": "digest",
        "response_digest": "optional_digest",
        "classification": "interaction"
    },
    "AuthorizationReference": {
        "grant_id": "id",
        "actor_id": "id",
        "action": "id",
        "target_id": "id"
    }
}
_ENUM = {
    "evidence": [
        "example",
        "counterexample",
        "source_record",
        "proof",
        "observation",
        "assertion"
    ],
    "relation": [
        "supports",
        "depends_on",
        "contradicts",
        "revises"
    ],
    "outcome": [
        "verified",
        "refuted",
        "unsupported",
        "undetermined",
        "failed"
    ],
    "interaction": [
        "observed",
        "simulated",
        "cached",
        "page_readable",
        "timed_out",
        "server_error",
        "denied"
    ]
}


class RecordError(ValueError):
    """An unrecognized, incompatible or malformed record."""


def _valid(rule: str, value: object) -> bool:
    if rule == "id":
        return type(value) is str and _ID.fullmatch(value) is not None
    if rule == "digest":
        return type(value) is str and _DIGEST.fullmatch(value) is not None
    if rule == "optional_digest":
        return value is None or _valid("digest", value)
    if rule == "text":
        return (type(value) is str and 1 <= len(value) <= 8192
                and any(ord(ch) > 32 for ch in value)
                and not any(0xD800 <= ord(ch) <= 0xDFFF for ch in value))
    if rule == "ids":
        return (type(value) is list and len(value) <= 256
                and all(_valid("id", item) for item in value)
                and len(set(value)) == len(value))
    return type(value) is str and value in _ENUM[rule]


def validate(record: object) -> None:
    if type(record) is not dict or record.get("schema") != SCHEMA:
        raise RecordError("Unsupported PhiIR schema")
    kind = record.get("kind")
    if type(kind) is not str or kind not in _FIELDS:
        raise RecordError("Unknown PhiIR record kind")
    rules = {"id": "id", **_FIELDS[kind]}
    if set(record) != {"schema", "kind", *rules}:
        raise RecordError("Missing or unexpected PhiIR fields")
    for field, rule in rules.items():
        if not _valid(rule, record[field]):
            raise RecordError(f"Invalid field: {field}")


def canonical_bytes(record: InquiryRecord) -> bytes:
    """PhiIR v1 encoding: sorted ASCII keys, compact UTF-8, no newline or normalization."""
    validate(record)
    data = json.dumps(record, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")
    if len(data) > MAX_WIRE:
        raise RecordError("Record exceeds wire budget")
    return data


def content_digest(record: InquiryRecord) -> str:
    return hashlib.sha256(canonical_bytes(record)).hexdigest()


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise RecordError("Duplicate JSON key")
        result[key] = value
    return result


def decode(data: bytes) -> InquiryRecord:
    if type(data) is not bytes or len(data) > MAX_WIRE:
        raise RecordError("Expected bounded UTF-8 bytes")
    try:
        record = json.loads(data.decode("utf-8"), object_pairs_hook=_unique)
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise RecordError("Invalid PhiIR JSON") from exc
    validate(record)
    return record
