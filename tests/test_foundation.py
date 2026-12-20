"""Read-only R00 conformance inventory checks. Not protocol qualification."""
from pathlib import Path
import json
import unittest

ROOT = Path(__file__).resolve().parents[1]


class FoundationTests(unittest.TestCase):
    def setUp(self):
        self.spec = json.loads((ROOT / "spec/first-proof.json").read_text(encoding="utf-8"))

    def test_frozen_inventory_ids(self):
        self.assertEqual(self.spec["schema"], "philibertas.first-proof.v1")
        names = ["Identity", "Provenance", "Observation", "Verification", "Dissent",
                 "Revision", "Dependency", "Sovereignty", "Composition"]
        self.assertEqual(list(self.spec["invariants"].values()), names)
        self.assertEqual(list(self.spec["invariants"]), [f"phi{i:02}" for i in range(1, 10)])
        self.assertEqual(self.spec["rungs"], [f"R{i:02}" for i in range(11)])
        self.assertEqual(self.spec["experiments"], list("ABCDE"))

    def test_each_invariant_has_documented_coverage(self):
        constitution = (ROOT / "docs/constitution.md").read_text(encoding="utf-8")
        for invariant, name in self.spec["invariants"].items():
            with self.subTest(invariant=invariant):
                self.assertIn(f"Φ{invariant[-2:]} {name}", constitution)
        gates = (ROOT / "docs/verification.md").read_text(encoding="utf-8")
        for rung in self.spec["rungs"]:
            with self.subTest(rung=rung):
                self.assertIn(f"| {rung} |", gates)
        for name in self.spec["experiments"]:
            self.assertIn(f"**{name} — ", gates)

    def test_readme_links_and_original_license(self):
        import re
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("local reference and conformance only", readme)
        self.assertIn("no live service or ecosystem integration is enabled", readme)
        self.assertIn("not a production permission system", readme)
        for path in re.findall(r"\]\(([^)]+)\)", readme):
            with self.subTest(path=path):
                self.assertTrue((ROOT / path).is_file())
        self.assertIn("MIT License", (ROOT / "LICENSE").read_text(encoding="utf-8"))
