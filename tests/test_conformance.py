import json
import subprocess
import sys
import unittest
from pathlib import Path

from philibertas.demo import run_demo
from philibertas.gear import record
from philibertas.interop import PROFILES, make_bundle, preview_bundle
from philibertas.phiir import RecordError

ROOT = Path(__file__).resolve().parents[1]


class ConformanceTests(unittest.TestCase):
    def test_a_to_e_demo_is_reproducible_at_cli(self):
        def cli():
            return subprocess.check_output([sys.executable, "-m", "philibertas", "demo"], cwd=ROOT)
        first = cli()
        self.assertEqual(first, cli())
        data = json.loads(first)
        self.assertEqual(data, run_demo())
        self.assertEqual(data["A"]["outcomes"], ["unsupported", "refuted", "verified"])
        self.assertNotEqual(data["A"]["original_version"], data["A"]["revised_version"])
        self.assertEqual(data["B"], {"affected": 2, "independent_supports_retained": 1, "edge_visits": 3})
        self.assertEqual(data["C"], {"classification": "observed", "local_fixture_witness": True,
                                    "fabricated_witness_refused": True, "replay_refused": True,
                                    "live_service": False})
        self.assertEqual(data["D"], {"verified_evidence_cannot_authorize": True})
        self.assertEqual(data["E"], {"history_recovered": True, "legacy_migrated": True,
                                    "corruption_refused": True})

    def test_all_eleven_profiles_have_no_mutation_authority(self):
        manifest = json.loads((ROOT / "spec/interop-profiles-v1.json").read_text())
        self.assertEqual(manifest["schema"], "philibertas.interop-profiles.v1")
        profiles = manifest["profiles"]
        self.assertEqual(set(PROFILES), set(profiles))
        self.assertEqual(len(profiles), 11)
        for profile, spec in profiles.items():
            self.assertEqual(PROFILES[profile], set(spec["records"]))
            self.assertEqual(spec["transport"], "local-preview-only")
            self.assertEqual(spec["import_status"], "untrusted")
            self.assertIs(spec["mutation_authority"], False)
            preview = preview_bundle(make_bundle(profile, []), expected_profile=profile)
            self.assertEqual(preview["classification"], "untrusted_preview")
            self.assertIs(preview["mutation_authority"], False)

    def test_tampering_wrong_schema_unscoped_records_and_no_grants(self):
        claim = record("Claim", "x", author_id="a", statement="fixture")
        b = make_bundle("PhiGenesis", [claim])
        self.assertEqual(preview_bundle(b, expected_profile="PhiGenesis")["records"], (claim,))
        for invalid in (b.replace(b"fixture", b"changed"), b.replace(b"interop.v1", b"interop.v3"),
                        b.replace(b'{"entries"', b'{"schema":"duplicate","entries"'), b+b"\n"):
            with self.assertRaises(RecordError):
                preview_bundle(invalid, expected_profile="PhiGenesis")
        with self.assertRaises(RecordError):
            preview_bundle(b, expected_profile="PhiField")
        ref = record("AuthorizationReference", "r", grant_id="g", actor_id="a", action="claim.create", target_id="t")
        for name in PROFILES:
            with self.subTest(name=name), self.assertRaises(RecordError):
                make_bundle(name, [ref])
        with self.assertRaises(RecordError):
            make_bundle("PhiGenesis", [claim, claim])
