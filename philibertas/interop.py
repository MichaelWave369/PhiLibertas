"""Local exchange previews only. The data are never interpreted as instructions."""
import json
from types import MappingProxyType

from .phiir import RecordError, canonical_bytes, content_digest, decode

SCHEMA = "philibertas.interop.v1"
MAX_BUNDLE = 1_048_576
LIMIT = 32
PROFILES = MappingProxyType({
    "SuperPhiVessel": frozenset(["Claim","EvidenceRecord","DissentRecord","VerificationResult"]),
    "PhiMadaPrime": frozenset(["Claim","DissentRecord","VerificationResult","RevisionEvent"]),
    "PhiStream": frozenset(["EvidenceRecord","VerificationResult"]),
    "PhiLemma": frozenset(["Claim","EvidenceRecord","VerificationResult"]),
    "PhiInfinitum": frozenset(["Claim","EvidenceRecord","DissentRecord","RevisionEvent"]),
    "PhiGenesis": frozenset(["Claim","Relationship","EvidenceRecord"]),
    "Altermath": frozenset(["Claim","Relationship","VerificationResult"]),
    "PhiField": frozenset(["EvidenceRecord","VerificationResult"]),
    "PhiEquivalence": frozenset(["Claim","Relationship","VerificationResult"]),
    "Browsallax": frozenset(["EvidenceRecord","InteractionReceipt"]),
    "Guardian": frozenset(["VerificationResult","InteractionReceipt"]),
})


def _pairs(pairs):
    raw = {}
    for key, value in pairs:
        if key in raw:
            raise RecordError("Duplicate bundle field")
        raw[key] = value
    return raw


def _profile(system):
    if type(system) is not str or system not in PROFILES:
        raise RecordError("Unknown integration profile")
    return PROFILES[system]


def make_bundle(system, records):
    """Explicitly selected records only; never enumerate a journal or send anything."""
    allowed = _profile(system)
    envelopes = []
    seen = set()
    count = 0
    for candidate in records:
        if len(envelopes) >= LIMIT:
            raise RecordError("Too many records")
        canonical = canonical_bytes(candidate)
        snapshot = decode(canonical)
        digest = content_digest(snapshot)
        if snapshot["kind"] not in allowed or digest in seen:
            raise RecordError("Disallowed or duplicate integration record")
        count += len(canonical)
        if count > MAX_BUNDLE:
            raise RecordError("Bundle exceeds size limit")
        envelopes.append({"digest": digest, "record": snapshot})
        seen.add(digest)
    data = _encode({"schema": SCHEMA, "profile": system, "entries": envelopes})
    if len(data) > MAX_BUNDLE:
        raise RecordError("Bundle exceeds size limit")
    return data


def _encode(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def preview_bundle(data, *, expected_profile):
    """Verify structure and byte identity without making any authority decision."""
    _profile(expected_profile)
    if type(data) is not bytes or len(data) > MAX_BUNDLE:
        raise RecordError("Expected bounded UTF-8 bundle")
    try:
        bundle = json.loads(data.decode("utf-8"), object_pairs_hook=_pairs)
        if (type(bundle) is not dict or set(bundle) != {"schema", "profile", "entries"}
                or bundle["schema"] != SCHEMA or bundle["profile"] != expected_profile
                or type(bundle["entries"]) is not list or len(bundle["entries"]) > LIMIT
                or any(type(entry) is not dict or set(entry) != {"digest", "record"} for entry in bundle["entries"])):
            raise RecordError("Incompatible bundle")
        records = [entry["record"] for entry in bundle["entries"]]
        if make_bundle(expected_profile, records) != data:
            raise RecordError("Bundle is not canonical or integrity did not match")
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise RecordError("Invalid integration bundle") from exc
    return {"profile": expected_profile, "classification": "untrusted_preview",
            "mutation_authority": False, "records": tuple(records)}
