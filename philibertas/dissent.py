"""Attributed objections and competing claims; no consensus or proof implied."""
from .gear import record
from .journal import JournalError


class DissentLedger:
    PREFIX = "dissent-version:"

    def __init__(self, gear):
        self.gear = gear

    def submit(self, claim_id, digest, *, ident, author, objection, evidence_ids=()):
        with self.gear.journal.transaction():
            self.gear.get(claim_id, digest)
            response = record("DissentRecord", ident, subject_id=claim_id, subject_digest=digest,
                              author_id=author, objection=objection, evidence_ids=list(evidence_ids))
            return self.gear.journal.append(response)

    def record_competing_claim(self, original_id, original_digest, other_id, other_digest, *, link_id):
        with self.gear.journal.transaction():
            self.gear.get(original_id, original_digest)
            self.gear.get(other_id, other_digest)
            if original_digest == other_digest:
                raise JournalError("A version cannot compete with itself")
            return self.gear.journal.append(record(
                "Relationship", link_id, relation="contradicts", subject_id=self.PREFIX + original_digest,
                object_id=self.PREFIX + other_digest))

    def disagreements(self, claim_id, digest):
        self.gear.get(claim_id, digest)
        return tuple({"record": rec, "evidence_status": ("attached_unverified" if rec["evidence_ids"]
                                                        else "no_evidence_submitted")}
                     for _, rec in self.gear.journal.records("DissentRecord")
                     if (rec["subject_id"], rec["subject_digest"]) == (claim_id, digest))

    def competing_claims(self, claim_id, digest):
        self.gear.get(claim_id, digest)
        root = self.PREFIX + digest
        all_claims = {self.PREFIX + d: (d, rec) for d, rec in self.gear.journal.records("Claim")}
        candidates = set()
        for _, edge in self.gear.journal.records("Relationship"):
            if edge["relation"] != "contradicts":
                continue
            a, b = edge["subject_id"], edge["object_id"]
            if root == a:
                candidates.add(b)
            elif root == b:
                candidates.add(a)
        if root in candidates or not candidates <= all_claims.keys():
            raise JournalError("Invalid competing claim link")
        return tuple(all_claims[key] for key in sorted(candidates))
