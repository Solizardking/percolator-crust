"""Unit tests for the evidence index, receipt schema example and community cards.

Run from the repository root: python3 -m unittest discover -s tests -v
Offline, standard library only. Uses temporary copies for negative controls.
"""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EX = ROOT / "examples/fictional-unit-conservation"


def run(*args, cwd=ROOT):
    return subprocess.run([sys.executable, *args], cwd=cwd, capture_output=True, text=True)


class EvidenceIndexTests(unittest.TestCase):
    def test_verifier_passes(self):
        p = run("scripts/verify_evidence_index.py")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("checks passed", p.stdout)
        self.assertNotIn("FAIL", p.stdout)

    def test_receipt_is_deterministic(self):
        before = (EX / "receipt.json").read_bytes()
        p = run(str(EX / "generate_receipt.py"), "--check")
        self.assertEqual(p.returncode, 0, p.stdout)
        self.assertEqual(before, (EX / "receipt.json").read_bytes())

    def test_receipt_matches_schema_required_fields(self):
        schema = json.loads((ROOT / "docs/receipt-schema.json").read_text())
        receipt = json.loads((EX / "receipt.json").read_text())
        for field in schema["required"]:
            self.assertIn(field, receipt)
        self.assertRegex(receipt["artifact"]["sha256"], r"^[0-9a-f]{64}$")
        self.assertEqual(receipt["artifact"]["sha256"], hashlib.sha256((EX / "model.json").read_bytes()).hexdigest())
        self.assertTrue(receipt["not_run"])

    def test_conservation_holds_in_trace(self):
        receipt = json.loads((EX / "receipt.json").read_text())
        for row in receipt["trace"]:
            self.assertEqual(sum(row["state"].values()), receipt["initial_total"])
            self.assertTrue(row["non_negative"] and row["within_capacity"])

    def test_edited_model_is_detected(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d) / "ex"
            shutil.copytree(EX, tmp)
            m = json.loads((tmp / "model.json").read_text())
            m["accounts"]["alpha"] += 1
            (tmp / "model.json").write_text(json.dumps(m, indent=2) + "\n")
            p = run(str(tmp / "generate_receipt.py"), "--check")
            self.assertEqual(p.returncode, 1, p.stdout)

    def test_community_cards_current(self):
        p = run("scripts/build_community_cards.py", "--check")
        self.assertEqual(p.returncode, 0, p.stdout)

    def test_proposals_not_funded_and_no_payment(self):
        cards = json.loads((ROOT / "docs/community-cards.json").read_text())
        self.assertEqual(len(cards["proposed_not_funded"]), 6)
        for p in cards["proposed_not_funded"]:
            self.assertFalse(p["funded"])
        for c in cards["cards"]:
            self.assertEqual(c["payment"], "not paid")
            if c["status"] != "accepted":
                self.assertIsNone(c["reproducibility_tier"])

    def test_historical_counts_labelled(self):
        idx = json.loads((ROOT / "docs/evidence-index.json").read_text())
        hist = [e for e in idx["entries"] if e["id"].startswith("HIST-")]
        self.assertEqual(len(hist), 3)
        self.assertTrue(all(e["historical"] for e in hist))
        self.assertEqual(set(idx["evidence_tiers"]), {"a", "b", "c", "d", "e"})


if __name__ == "__main__":
    unittest.main()
