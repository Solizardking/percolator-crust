#!/usr/bin/env python3
"""Benchmark Capsule for the neutral unit_conservation fixture.

    make_capsule.py --crust-src CRUST --bundle DIR --compile-seconds S --prove-seconds S --replay-seconds S

Records ELF byte size, sBPF instruction counts, Z3 proof wall-clock time and the
LiteSVM CU distribution. Host timings vary between runs, so the capsule is not
part of the canonical passport hash. No claim is made beyond this fixture.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--crust-src", required=True)
    ap.add_argument("--bundle", required=True)
    ap.add_argument("--compile-seconds", type=float, required=True)
    ap.add_argument("--prove-seconds", type=float, required=True)
    ap.add_argument("--replay-seconds", type=float, required=True)
    args = ap.parse_args()
    sys.path.insert(0, str(Path(args.crust_src).resolve()))
    from verify.abi import elf_text
    from verify.cu_report import decode_text

    bundle = Path(args.bundle)
    elf = (bundle / "unit_conservation.so").read_bytes()
    text, _, _ = elf_text(elf)
    flags, = struct.unpack_from("<I", elf, 48)
    replay = json.loads((bundle / "replay.json").read_text())
    proof = json.loads((bundle / "unit_conservation.proof.json").read_text())
    capsule = {
        "schema": "crust/benchmark-capsule/v1",
        "fixture": "unit_conservation (original neutral teaching fixture: bounded conservation of fictional units)",
        "artifact": {
            "elf_bytes": len(elf),
            "elf_sha256": hashlib.sha256(elf).hexdigest(),
            "text_bytes": len(text),
            "sbpf_slots": len(text) // 8,
            "sbpf_instructions": len(decode_text(text)),
            "sbpf_flags": f"0x{flags:x}",
        },
        "z3_compiled_byte_proof": {
            "status": proof.get("status"),
            "rules_proved": sum(r.get("status") == "proved" for r in proof.get("rules", [])),
            "rules_total": len(proof.get("rules", [])),
            "bytes_paths": proof.get("bytes", {}).get("paths"),
            "bytes_queries": proof.get("bytes", {}).get("queries"),
            "receipt_reported_seconds": proof.get("seconds"),
            "wall_clock_seconds_compile_only": args.compile_seconds,
            "wall_clock_seconds_compile_and_prove": args.prove_seconds,
        },
        "litesvm_replay": {
            "status": replay.get("status"),
            "runtime": replay.get("runtime"),
            "positive": replay["positive"],
            "negative_controls": replay["negative_controls"],
            "failed": replay["failed"],
            "program_cu_positive_moves": replay["program_cu_positive_without_create"],
            "program_cu_positive_open_with_system_create": replay["program_cu_positive_with_system_create"],
            "program_cu_negative_controls": replay["program_cu_negative_controls"],
            "per_case_program_cu": {c["id"]: c["program_compute_units"] for c in replay["cases"]},
            "wall_clock_seconds": args.replay_seconds,
        },
        "scope": "Measurements for this neutral fixture on this host only. No comparison, performance, security or protocol claim.",
    }
    (bundle / "benchmark-capsule.json").write_text(json.dumps(capsule, indent=2, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
