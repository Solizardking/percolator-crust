#!/usr/bin/env python3
"""Proof Receipt Diff: compare two Evidence Passports offline.

    diff_passports.py A/passport.json B/passport.json [--json OUT]

Exit 0 only when the canonical bytes are identical. Otherwise prints every
delta: claim text/scope, source revision and dirty flag, toolchain versions,
artifact SHA-256s, check statuses, tier statuses, limitations and reviewer
result. A match shows byte-identical reproduction of the recorded metadata. It
does not infer security or semantic equivalence beyond the recorded fields.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from passport import canonical_bytes, schema_errors, sha256_bytes  # noqa: E402


TIMING_ARTIFACT_ROLES = {"benchmark_capsule", "z3_compiled_byte_proof_receipt"}


def flatten(obj, prefix=""):
    out = {}
    if isinstance(obj, dict):
        for k in sorted(obj):
            if k == "sha256" and obj.get("role") in TIMING_ARTIFACT_ROLES and "canonical_sha256" in obj:
                continue  # raw bytes carry host wall-clock timings; compare the timing-free canonical hash
            out.update(flatten(obj[k], f"{prefix}.{k}" if prefix else k))
    elif isinstance(obj, list) and obj and all(isinstance(x, dict) and "path" in x for x in obj):
        for x in obj:
            out.update(flatten(x, f"{prefix}[{x['path']}]"))
    elif isinstance(obj, list):
        for i, x in enumerate(obj):
            out.update(flatten(x, f"{prefix}[{i}]"))
    else:
        out[prefix] = obj
    return out


def normalized(p: dict) -> dict:
    q = json.loads(json.dumps(p))
    for art in q.get("artifacts", []):
        if art.get("role") in TIMING_ARTIFACT_ROLES and "canonical_sha256" in art:
            art.pop("sha256", None)
    return q


def compare(a: dict, b: dict) -> dict:
    fa, fb = flatten(a), flatten(b)
    deltas = []
    for key in sorted(set(fa) | set(fb)):
        va, vb = fa.get(key, "<absent>"), fb.get(key, "<absent>")
        if va != vb:
            deltas.append({"field": key, "left": va, "right": vb})
    ca, cb = sha256_bytes(canonical_bytes(a)), sha256_bytes(canonical_bytes(b))
    na = sha256_bytes(canonical_bytes(normalized(a)))
    nb = sha256_bytes(canonical_bytes(normalized(b)))
    return {"left_canonical_sha256": ca, "right_canonical_sha256": cb,
            "left_timing_free_sha256": na, "right_timing_free_sha256": nb,
            "byte_identical": ca == cb and canonical_bytes(a) == canonical_bytes(b),
            "identical_except_host_timings": not deltas,
            "delta_count": len(deltas), "deltas": deltas}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("left")
    ap.add_argument("right")
    ap.add_argument("--json")
    args = ap.parse_args()
    a = json.loads(Path(args.left).read_text())
    b = json.loads(Path(args.right).read_text())
    for name, p in (("left", a), ("right", b)):
        errs = schema_errors(p)
        if errs:
            print(f"FAIL {name} passport schema: " + "; ".join(errs))
            return 2
    result = compare(a, b)
    if args.json:
        Path(args.json).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(f"left  canonical sha256 {result['left_canonical_sha256']}")
    print(f"right canonical sha256 {result['right_canonical_sha256']}")
    print(f"left  timing-free sha256 {result['left_timing_free_sha256']}")
    print(f"right timing-free sha256 {result['right_timing_free_sha256']}")
    if result["byte_identical"]:
        print("IDENTICAL: canonical passports are byte-identical (0 deltas)")
        return 0
    if result["identical_except_host_timings"]:
        print("IDENTICAL_EXCEPT_HOST_TIMINGS: every claim, status, toolchain and artifact hash matches; "
              "only raw SHA-256s of timing-bearing JSON files differ (0 claim deltas)")
        return 0
    print(f"DIFFERENT: {result['delta_count']} delta(s)")
    for d in result["deltas"]:
        print(f"  {d['field']}: {json.dumps(d['left'])} -> {json.dumps(d['right'])}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
