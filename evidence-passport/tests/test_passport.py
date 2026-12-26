"""Unit tests for the Crust Evidence Passport tools. Stdlib only, offline."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import passport  # noqa: E402
import diff_passports  # noqa: E402

OUT = HERE / "out" / "run1" / "passport.json"


def sample() -> dict:
    if OUT.exists():
        return json.loads(OUT.read_text())
    raise AssertionError("run verify_all.sh first to produce out/run1/passport.json")


class CanonicalTests(unittest.TestCase):
    def test_canonical_is_key_order_independent(self):
        a = {"b": 1, "a": {"d": [1, 2], "c": "x"}}
        b = {"a": {"c": "x", "d": [1, 2]}, "b": 1}
        self.assertEqual(passport.canonical_bytes(a), passport.canonical_bytes(b))
        self.assertTrue(passport.canonical_bytes(a).endswith(b"\n"))
        self.assertNotIn(b" ", passport.canonical_bytes(a))

    def test_timing_fields_removed(self):
        obj = {"seconds": 1.2, "rules": [{"seconds": 3, "status": "proved"}], "wall_clock_seconds": 0.1}
        self.assertEqual(passport.strip_timings(obj), {"rules": [{"status": "proved"}]})


class SchemaTests(unittest.TestCase):
    def test_generated_passport_valid(self):
        self.assertEqual(passport.schema_errors(sample()), [])

    def test_missing_not_run_field_rejected(self):
        p = sample()
        del p["checks"]["deployment"]
        p["checks"]["deployment"] = {"tier": "a"}
        self.assertTrue(passport.schema_errors(p))

    def test_bad_status_rejected(self):
        p = sample()
        p["checks"]["build"]["status"] = "maybe"
        self.assertTrue(passport.schema_errors(p))

    def test_missing_tier_rejected(self):
        p = sample()
        del p["evidence_tiers"]["b_model_theorem_kernel"]
        self.assertTrue(passport.schema_errors(p))

    def test_absolute_artifact_path_rejected(self):
        p = sample()
        p["artifacts"][0]["path"] = "/etc/passwd"
        self.assertTrue(passport.schema_errors(p))

    def test_bad_hash_rejected(self):
        p = sample()
        p["artifacts"][0]["sha256"] = "XYZ"
        self.assertTrue(passport.schema_errors(p))


class DiffTests(unittest.TestCase):
    def test_same_passport_identical(self):
        p = sample()
        r = diff_passports.compare(p, copy.deepcopy(p))
        self.assertTrue(r["byte_identical"])
        self.assertEqual(r["delta_count"], 0)

    def test_claim_change_flagged(self):
        p = sample()
        q = copy.deepcopy(p)
        q["claim"]["text"] += " changed"
        r = diff_passports.compare(p, q)
        self.assertFalse(r["byte_identical"])
        self.assertEqual([d["field"] for d in r["deltas"]], ["claim.text"])

    def test_not_run_flip_flagged(self):
        p = sample()
        q = copy.deepcopy(p)
        q["checks"]["lean_4_36_0_exact_elf_proof"]["status"] = "passed"
        r = diff_passports.compare(p, q)
        self.assertEqual(r["delta_count"], 1)
        self.assertEqual(r["deltas"][0]["field"], "checks.lean_4_36_0_exact_elf_proof.status")

    def test_toolchain_and_hash_change_flagged(self):
        p = sample()
        q = copy.deepcopy(p)
        q["toolchains"]["z3"]["version"] = "0.0.0"
        q["artifacts"][1]["sha256"] = "0" * 64
        fields = sorted(d["field"] for d in diff_passports.compare(p, q)["deltas"])
        self.assertEqual(len(fields), 2)
        self.assertIn("toolchains.z3.version", fields)


class VerifyTests(unittest.TestCase):
    def test_verify_passes_and_tamper_fails(self):
        sample()
        bundle = OUT.parent
        ok, _ = passport.verify(OUT, bundle, None)
        self.assertTrue(ok)
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for f in bundle.iterdir():
                if f.is_file():
                    (tmp / f.name).write_bytes(f.read_bytes())
            data = bytearray((tmp / "unit_conservation.crust").read_bytes())
            data[-2] ^= 1
            (tmp / "unit_conservation.crust").write_bytes(bytes(data))
            ok, lines = passport.verify(tmp / "passport.json", tmp, None)
            self.assertFalse(ok)
            self.assertTrue(any("hash mismatch unit_conservation.crust" in ln for ln in lines))

    def test_reviewer_pack_lists_not_run(self):
        p = sample()
        text = passport.reviewer_pack(p, "0" * 64)
        self.assertIn("lean_4_36_0_exact_elf_proof | e | not_run", text)
        self.assertIn("deployment | a | not_run", text)
        self.assertIn("not an audit", text)


if __name__ == "__main__":
    unittest.main()
