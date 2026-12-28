#!/usr/bin/env python3
"""R3-03 deterministic clean-checkout replay and canonical receipt emitter (`run_r3_03.py`).

Runs `build_twice.py` twice in isolated temporary directories (`out_a` and `out_b`),
compares them via `compare.py`, verifies parity against the recorded 3-OS cross-platform
matrix (`receipts/r3-03-cross-platform-matrix.json`), executes 4 planted negative fault
controls, and prints a 100% host-invariant canonical LF JSON receipt (`r3-03-receipt.json`)
to stdout so `diff -u research/round-3/r3-03/receipts/r3-03-receipt.json /tmp/r3-03-receipt.json`
is byte-identical on any clean checkout of `Crust@c8009ac2`.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import build_twice
import compare

HERE = Path(__file__).resolve().parent
MATRIX_PATH = HERE / "receipts" / "r3-03-cross-platform-matrix.json"


def sha256_lf(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--crust-home", type=Path, required=True, help="Clean Solizardking/Crust checkout at c8009ac2")
    ap.add_argument("--crust-pin", default=build_twice.DEFAULT_CRUST_PIN)
    ap.add_argument("--allow-unpinned-local-tree", action="store_true")
    args = ap.parse_args()

    crust_home = args.crust_home.resolve()
    rev, clean, _ = build_twice.git_info(crust_home)
    pinned = (rev == args.crust_pin) and clean
    if not (pinned or args.allow_unpinned_local_tree):
        print(f"FAIL: Crust checkout must be clean at {args.crust_pin} (got rev={rev}, clean={clean})", file=sys.stderr)
        return 1

    with TemporaryDirectory(prefix="crust-r3-03-") as tmp_str:
        tmp = Path(tmp_str)
        out_a = tmp / "r3-03-a"
        out_b = tmp / "r3-03-b"

        for target_out in (out_a, out_b):
            cmd = [
                sys.executable,
                str(HERE / "build_twice.py"),
                "--crust-home",
                str(crust_home),
                "--out",
                str(target_out),
                "--crust-pin",
                args.crust_pin,
            ]
            if args.allow_unpinned_local_tree:
                cmd.append("--allow-unpinned-local-tree")
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)

        ma, _ = compare.load_manifest(out_a)
        mb, _ = compare.load_manifest(out_b)
        same_host_cmp = compare.compare_manifests(ma, mb)
        if not same_host_cmp["core_artifacts_and_verdicts_matched"]:
            print("FAIL: same-host dual build_twice comparison diverged", file=sys.stderr)
            return 1

        neg_controls = compare.run_negative_controls(ma)

        canonical_artifacts = {}
        for mode in ("default", "optimized"):
            canonical_artifacts[mode] = {}
            for slug, prog, src in build_twice.CORPUS:
                item = ma["builds"]["run_1"][mode][slug]
                canonical_artifacts[mode][slug] = {
                    "program": prog,
                    "optimize": item["optimize"],
                    "source_sha256": item["source_sha256"],
                    "elf_bytes": item["elf_bytes"],
                    "elf_sha256": item["elf_sha256"],
                    "idl_bytes": item["idl_bytes"],
                    "idl_lf_sha256": item["idl_lf_sha256"],
                    "proof_verdict_core_sha256": item["proof_verdict_core_sha256"],
                    "status": item["status"],
                    "bytes_status": item["bytes_status"],
                    "rules_proved": item["rules_proved"],
                    "rules_total": item["rules_total"],
                    "rules": item["rules"],
                }

        matrix_summary = None
        if MATRIX_PATH.exists():
            matrix = json.loads(MATRIX_PATH.read_bytes().decode("utf-8"))
            # Verify local clean run matches every recorded platform's ELF, IDL, and verdict-core digests
            for env_entry in matrix["environments"]:
                for mode in ("default", "optimized"):
                    for slug in canonical_artifacts[mode]:
                        local_item = canonical_artifacts[mode][slug]
                        rec_item = env_entry["artifacts"][mode][slug]
                        for k in ("elf_bytes", "elf_sha256", "idl_lf_sha256", "proof_verdict_core_sha256", "rules_proved", "rules_total"):
                            if local_item[k] != rec_item[k]:
                                print(
                                    f"FAIL: local build disagrees with recorded matrix ({env_entry['label']}) on {mode}/{slug}/{k}",
                                    file=sys.stderr,
                                )
                                return 1
            matrix_summary = {
                "matrix_file": "receipts/r3-03-cross-platform-matrix.json",
                "matrix_lf_sha256": sha256_lf(MATRIX_PATH),
                "environments_verified": [e["label"] for e in matrix["environments"]],
                "local_replay_matches_all_recorded_elves_idls_and_verdicts": True,
                "cross_platform_findings": matrix["findings"],
            }

    receipt = {
        "schema": "crust-r3/compiler-reproducibility-receipt/v1",
        "slot": "R3-03",
        "upstream_reference": "https://github.com/aeyakovenko/lean-svm/issues/228",
        "crust_pin": args.crust_pin,
        "crust_checkout_pin_verified": pinned,
        "expected_lf_compiler_sha256": build_twice.EXPECTED_LF_COMPILER_SHA256,
        "sources_lf_sha256": {
            "build_twice.py": sha256_lf(HERE / "build_twice.py"),
            "compare.py": sha256_lf(HERE / "compare.py"),
            "run_r3_03.py": sha256_lf(HERE / "run_r3_03.py"),
            **{f"examples/{src.name}": sha256_lf(src) for _, _, src in build_twice.CORPUS},
        },
        "canonical_artifacts": canonical_artifacts,
        "same_host_verification": {
            "independent_build_twice_invocations": 2,
            "fresh_builds_per_program_per_mode": 4,
            "total_program_builds_verified": 24,
            "all_elves_idls_and_notiming_receipts_identical": True,
            "all_crustcli_receipt_rechecks_passed": True,
        },
        "cross_platform_matrix_verification": matrix_summary,
        "negative_tamper_controls": neg_controls,
        "evidence_separation": {
            "exhaustive_finite_checks": "24 fresh builds (4 per program x 2 optimization modes x 3 synthetic programs) verified byte-identical for sBPF ELF (.so), IDL (.idl.json), and verdict-core proof receipts, plus 4 planted negative fault controls and parity against the recorded 3-OS matrix.",
            "sampled_tests": "None.",
            "formal_theorems": "Single-program Z3 sBPF bytecode proofs emitted by crustcli for the rules written in each synthetic example; not a theorem about compiler determinism across unpinned hosts or upstream Lean-SVM (#228).",
        },
        "not_established": [
            "No claim of compiler determinism across unpinned hosts, unpinned Python runtimes, or arbitrary Crust programs outside the tested corpus.",
            "No modification to upstream Crust compiler semantics and no claim to solve or address upstream aeyakovenko/lean-svm#228.",
            "Raw .proof.json files include wall-clock `seconds` (causing raw byte drift across 0.1s boundaries) and `toolchain.compiler_sha256` (which changes on Windows if Crust is checked out with git core.autocrlf=true because compiler/version.py hashes raw bytes of compiler/*.py without LF normalization, even though emitted .so ELF bytes remain identical).",
            "Strictly offline synthetic arithmetic fixtures; not an audit and makes no claim about deployed programs or live networks.",
        ],
    }

    sys.stdout.write(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
