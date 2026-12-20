"""Deterministic acceptance demonstration using disposable synthetic data."""
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from .dependencies import Dependency, DependencyGraph
from .gear import KnowledgeGear, record
from .guardian import Denied, Grant, Guardian, LOCAL_FIXTURE, grant_ref
from .handshake import OfflineResponder, ObserverSession, Request, target_for
from .journal import Journal, JournalError
from .phiir import canonical_bytes
from .verification import Verifiers, prime_parity_v1


def run_demo():
    with TemporaryDirectory(prefix="first-proof-") as tmp:
        path = Path(tmp) / "generated.sqlite"
        with Journal(path) as journal:
            gear = KnowledgeGear(journal)
            verifiers = Verifiers({"prime-parity.v1": prime_parity_v1})
            old = gear.claim("prime", "Every prime is odd", "demo")
            gear.attach("prime", old, record("EvidenceRecord", "examples", source="local:example",
                       attributed_to="demo", classification="example", description="3, 5, 7"), "link.examples")
            args = {"verifier_id": "prime-parity.v1"}
            first = verifiers.verify(gear, "prime", old, result_id="v1", **args)
            gear.attach("prime", old, record("EvidenceRecord", "two", source="local:counterexample",
                       attributed_to="demo", classification="counterexample", description="2"), "link.two")
            second = verifiers.verify(gear, "prime", old, result_id="v2", **args)
            new = gear.revise("prime", expected_parent=old, statement="Every prime greater than 2 is odd",
                              author_id="demo", reason="2 is even", revision_id="revision")
            final = verifiers.verify(gear, "prime", new, result_id="v3", **args)

            ca, cb = "claim-version:" + old, "claim-version:" + new
            graph = DependencyGraph([Dependency("evidence:examples", ca, "requires"),
                                    Dependency(ca, cb, "supports"), Dependency(cb, ca, "requires"),
                                    Dependency("evidence:two", cb, "independent_support")])
            invalidation = graph.recheck(["evidence:examples"])

            req = Request("q", "unique-demo", "demo", "responding-fixture", "observing-fixture", "hi", "exchange", 20)
            grant = Grant("local-fixture", "demo", LOCAL_FIXTURE, target_for(req), 0, 30)
            guardian = Guardian([grant], clock=lambda: 1)
            observer = ObserverSession(req.observer, guardian, clock=lambda: 1)
            result = observer.finish(observer.begin(req, grant_ref("ref", grant), actor="demo"),
                                     OfflineResponder(req.responder))
            rejected_replay = False
            try:
                observer.finish(result["request_digest"], OfflineResponder(req.responder))
            except Denied:
                rejected_replay = True
            denied = False
            try:
                guardian.create_claim(gear, final, actor="demo", claim_id="unauthorized", statement="no")
            except Denied:
                denied = True

        with Journal(path) as journal:
            recovered = ([digest for digest, _ in journal.history("prime")] == [old, new]
                         and len(journal.records("RevisionEvent")) == 1)
            no_effect = not journal.history("unauthorized")

        legacy = Path(tmp) / "legacy.sqlite"
        with sqlite3.connect(legacy) as db:
            db.execute("CREATE TABLE legacy_records(body BLOB NOT NULL)")
            db.execute("INSERT INTO legacy_records VALUES(?)", (canonical_bytes(record(
                "Claim", "old", author_id="demo", statement="A legacy fixture.")),))
        with Journal(legacy) as journal:
            migrated = len(journal.history("old")) == 1
        with sqlite3.connect(legacy) as db:
            db.execute("DROP TRIGGER versions_no_update")
            db.execute("UPDATE versions SET digest=?", ("0"*64,))
        rejected_corruption = False
        try:
            with Journal(legacy):
                pass
        except JournalError:
            rejected_corruption = True

    return {"A": {"outcomes": [r["outcome"] for r in (first, second, final)],
                  "original_version": old, "revised_version": new},
            "B": {"affected": len(invalidation.reverify),
                  "independent_supports_retained": len(invalidation.independent_support),
                  "edge_visits": invalidation.edge_visits},
            "C": {"classification": result["classification"],
                  "local_fixture_witness": observer.has_fixture_witness(result),
                  "fabricated_witness_refused": not observer.has_fixture_witness({**result, "response_digest": "0"*64}),
                  "replay_refused": rejected_replay, "live_service": False},
            "D": {"verified_evidence_cannot_authorize": denied and no_effect},
            "E": {"history_recovered": recovered, "legacy_migrated": migrated, "corruption_refused": rejected_corruption}}


def main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["demo"])
    parser.parse_args()
    print(json.dumps(run_demo(), ensure_ascii=False, sort_keys=True, indent=2))
