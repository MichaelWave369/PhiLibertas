"""Version-specific inquiry records; evidence submission is not verification."""
from .journal import JournalError
from .phiir import SCHEMA


def record(kind, ident, **fields):
    return {"schema": SCHEMA, "kind": kind, "id": ident, **fields}


def version_key(digest):
    return f"claim-version:{digest}"


class KnowledgeGear:
    def __init__(self, journal):
        self.journal = journal

    def claim(self, ident, statement, author_id):
        return self.journal.append(record("Claim", ident, statement=statement, author_id=author_id))

    def get(self, ident, digest):
        for stored, rec in self.journal.history(ident):
            if stored == digest and rec["kind"] == "Claim":
                return rec
        raise JournalError("Claim version not found")

    def attach(self, claim_id, digest, evidence, link_id):
        with self.journal.transaction():
            self.get(claim_id, digest)
            if type(evidence) is not dict or evidence.get("kind") != "EvidenceRecord":
                raise JournalError("Expected evidence record")
            relation = "contradicts" if evidence.get("classification") == "counterexample" else "supports"
            self.journal.append(evidence)
            return self.journal.append(record("Relationship", link_id, subject_id=version_key(digest),
                                              object_id=evidence["id"], relation=relation))

    def revise(self, claim_id, *, expected_parent, statement, author_id, reason, revision_id):
        with self.journal.transaction():
            self.get(claim_id, expected_parent)
            digest = self.journal.append(record("Claim", claim_id, statement=statement, author_id=author_id),
                                         expected_parent=expected_parent)
            self.journal.append(record("RevisionEvent", revision_id, subject_id=claim_id,
                                       prior_digest=expected_parent, next_digest=digest,
                                       author_id=author_id, reason=reason))
            return digest

    def evidence(self, claim_id, digest):
        self.get(claim_id, digest)
        result = []
        for _, link in self.journal.records("Relationship"):
            if link["subject_id"] != version_key(digest) or link["relation"] not in ("supports", "contradicts"):
                continue
            history = self.journal.history(link["object_id"])
            if len(history) != 1 or history[0][1]["kind"] != "EvidenceRecord":
                raise JournalError("Invalid evidence link")
            result.append((link["relation"], history[0][1]))
        return tuple(result)

    def view(self, claim_id, digest):
        claim = self.get(claim_id, digest)
        attached = self.evidence(claim_id, digest)
        return {"claim": claim, "digest": digest, "evidence": attached,
                "inquiry_status": ("counterexample_submitted" if any(k == "contradicts" for k, _ in attached)
                                   else "unverified")}
