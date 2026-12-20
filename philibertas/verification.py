"""Trusted configured verifiers, never verdicts declared by inquiry records."""
from dataclasses import dataclass
from types import MappingProxyType

from .gear import record
from .journal import JournalError
from .phiir import validate

OUTCOMES = frozenset({"verified", "refuted", "unsupported", "undetermined", "failed"})


@dataclass(frozen=True)
class Judgment:
    outcome: str
    detail: str


class Verifiers:
    """The caller configures trusted local Python methods, never imported data."""
    def __init__(self, trusted_methods):
        if not all(callable(method) for method in trusted_methods.values()):
            raise TypeError("Trusted methods must be callable")
        self._trusted = MappingProxyType(dict(trusted_methods))

    def evaluate(self, gear, claim_id, digest, *, verifier_id, result_id):
        try:
            verifier = self._trusted[verifier_id]
        except KeyError as exc:
            raise JournalError("Verifier not configured as trusted") from exc
        claim = gear.get(claim_id, digest)
        evidence = gear.evidence(claim_id, digest)
        try:
            judgment = verifier(claim, evidence)
            if type(judgment) is not Judgment or judgment.outcome not in OUTCOMES:
                raise ValueError("Malformed verifier result")
            validate(record("VerificationResult", result_id, subject_id=claim_id, subject_digest=digest,
                            verifier_id=verifier_id, method=verifier_id, outcome=judgment.outcome,
                            detail=judgment.detail, evidence_ids=[]))
        except Exception:
            judgment = Judgment("failed", "Trusted verifier did not return a valid result.")
        result = record("VerificationResult", result_id, subject_id=claim_id, subject_digest=digest,
                        verifier_id=verifier_id, method=verifier_id, outcome=judgment.outcome,
                        detail=judgment.detail, evidence_ids=sorted({entry["id"] for _, entry in evidence}))
        validate(result)
        return result

    def verify(self, gear, claim_id, digest, *, verifier_id, result_id):
        with gear.journal.transaction():
            result = self.evaluate(gear, claim_id, digest, verifier_id=verifier_id, result_id=result_id)
            gear.journal.append(result)
            return result

    def review(self, gear, candidate):
        """Compare an imported report with a locally recomputed result, not its identity claims."""
        validate(candidate)
        if candidate["kind"] != "VerificationResult":
            raise JournalError("Expected verification result")
        return self.evaluate(gear, candidate["subject_id"], candidate["subject_digest"],
                             verifier_id=candidate["verifier_id"], result_id=candidate["id"]) == candidate


def prime_parity_v1(claim, evidence):
    """A narrowly scoped checker of two exact mathematical statements."""
    statement = claim["statement"]
    if statement == "Every prime is odd":
        supplied = any(relation == "contradicts" and item["description"] == "2"
                       for relation, item in evidence)
        if not supplied:
            return Judgment("unsupported", "Examples do not prove the universal statement.")
        n = 2
        is_prime = n > 1 and all(n % d for d in range(2, n))
        if is_prime and n % 2 == 0:
            return Judgment("refuted", "2 is prime and even.")
        return Judgment("failed", "Independent witness did not refute the statement.")
    if statement == "Every prime greater than 2 is odd":
        # Proof: if n > 2 is even, n = 2k with k >= 2 and 1 < 2 < n.
        # Hence 2 is a proper divisor; contraposition proves the statement.
        return Judgment("verified", "If even n > 2, then 2 is a proper divisor of n. Therefore a prime n > 2 is odd.")
    return Judgment("undetermined", "The claim is outside this verifier's two-statement scope.")
