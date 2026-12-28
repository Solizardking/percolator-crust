#!/usr/bin/env python3
"""R3-03 reproducibility comparator and negative tamper-control check (`compare.py`).

Compares two output directories (or `manifest.json` files) produced by `build_twice.py`,
strictly separating **same-host repeatability** from **cross-platform comparison**, and
isolating non-semantic metadata differences (`seconds` wall-clock timing in raw `.proof.json`
and `toolchain.compiler_sha256` CRLF checkout differences on Windows) from sBPF ELF bytecode
and Z3 verdict parity.

Includes `--self-test` negative tamper controls (4 planted faults: ELF byte digest tamper,
verdict-core receipt tamper, rule-count downgrade, and intra-host run_1/run_2 split).
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import sys


def load_manifest(target: Path) -> tuple[dict, bytes]:
    mpath = target / "manifest.json" if target.is_dir() else target
    raw = mpath.read_bytes()
    return json.loads(raw.decode("utf-8")), raw


def sha256_lf(data: bytes) -> str:
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def host_fingerprint(env: dict) -> tuple:
    return (
        env.get("os_system"),
        env.get("os_release"),
        env.get("machine"),
        env.get("python_version"),
        env.get("z3_version"),
        env.get("crust_compiler_tree_eol"),
    )


def compare_manifests(ma: dict, mb: dict) -> dict:
    same_host = host_fingerprint(ma["environment"]) == host_fingerprint(mb["environment"])
    relation = "same_host_repeatability" if same_host else "cross_platform_comparison"

    artifact_rows = []
    bytecode_or_verdict_divergences = []
    metadata_only_differences = []

    for mode in ("default", "optimized"):
        slugs_a = sorted(ma["builds"]["run_1"][mode].keys())
        slugs_b = sorted(mb["builds"]["run_1"][mode].keys())
        if slugs_a != slugs_b:
            bytecode_or_verdict_divergences.append(
                {"mode": mode, "issue": "corpus_mismatch", "a": slugs_a, "b": slugs_b}
            )
            continue

        for slug in slugs_a:
            a1 = ma["builds"]["run_1"][mode][slug]
            a2 = ma["builds"]["run_2"][mode][slug]
            b1 = mb["builds"]["run_1"][mode][slug]
            b2 = mb["builds"]["run_2"][mode][slug]

            a_intra_ok = (
                a1["elf_sha256"] == a2["elf_sha256"]
                and a1["idl_lf_sha256"] == a2["idl_lf_sha256"]
                and a1["proof_notiming_lf_sha256"] == a2["proof_notiming_lf_sha256"]
                and a1["proof_verdict_core_sha256"] == a2["proof_verdict_core_sha256"]
            )
            b_intra_ok = (
                b1["elf_sha256"] == b2["elf_sha256"]
                and b1["idl_lf_sha256"] == b2["idl_lf_sha256"]
                and b1["proof_notiming_lf_sha256"] == b2["proof_notiming_lf_sha256"]
                and b1["proof_verdict_core_sha256"] == b2["proof_verdict_core_sha256"]
            )

            core_diffs = {}
            for key in (
                "source_sha256",
                "elf_bytes",
                "elf_sha256",
                "idl_bytes",
                "idl_lf_sha256",
                "proof_verdict_core_sha256",
                "status",
                "bytes_status",
                "rules_proved",
                "rules_total",
            ):
                if a1.get(key) != b1.get(key):
                    core_diffs[key] = {"a": a1.get(key), "b": b1.get(key)}

            meta_diffs = {}
            for mkey in ("compiler_sha256", "z3_in_receipt", "proof_notiming_lf_sha256", "proof_raw_sha256"):
                if a1.get(mkey) != b1.get(mkey):
                    meta_diffs[mkey] = {"a": a1.get(mkey), "b": b1.get(mkey)}

            if not a_intra_ok or not b_intra_ok or core_diffs:
                bytecode_or_verdict_divergences.append(
                    {
                        "mode": mode,
                        "example": slug,
                        "a_intra_host_repeatable": a_intra_ok,
                        "b_intra_host_repeatable": b_intra_ok,
                        "core_differences": core_diffs,
                    }
                )
            if meta_diffs:
                metadata_only_differences.append({"mode": mode, "example": slug, "metadata_differences": meta_diffs})

            artifact_rows.append(
                {
                    "mode": mode,
                    "example": slug,
                    "program": a1["program"],
                    "elf_bytes": a1["elf_bytes"],
                    "elf_sha256": a1["elf_sha256"],
                    "elf_sha256_match": a1["elf_sha256"] == b1["elf_sha256"],
                    "idl_lf_sha256": a1["idl_lf_sha256"],
                    "idl_lf_sha256_match": a1["idl_lf_sha256"] == b1["idl_lf_sha256"],
                    "proof_verdict_core_sha256": a1["proof_verdict_core_sha256"],
                    "proof_verdict_core_match": a1["proof_verdict_core_sha256"] == b1["proof_verdict_core_sha256"],
                    "proof_notiming_lf_match": a1["proof_notiming_lf_sha256"] == b1["proof_notiming_lf_sha256"],
                    "proof_raw_sha256_match": a1["proof_raw_sha256"] == b1["proof_raw_sha256"],
                    "rules_proved": f"{a1['rules_proved']}/{a1['rules_total']}",
                }
            )

    core_ok = len(bytecode_or_verdict_divergences) == 0
    same_host_strict_ok = core_ok and all(
        r["proof_notiming_lf_match"] for r in artifact_rows
    )

    return {
        "schema": "crust-r3/reproducibility-comparison/v1",
        "slot": "R3-03",
        "comparison_kind": relation,
        "same_host_section": {
            "a_label": ma["environment"]["label"],
            "a_intra_run1_vs_run2_identical": ma["same_host_repeatability"]["elf_idl_and_notiming_receipts_identical"],
            "b_label": mb["environment"]["label"],
            "b_intra_run1_vs_run2_identical": mb["same_host_repeatability"]["elf_idl_and_notiming_receipts_identical"],
            "inter_manifest_same_host_identical": same_host_strict_ok
            if same_host
            else "not_applicable (distinct host environments; see cross_platform_section)",
        },
        "cross_platform_section": (
            "not_applicable (identical host fingerprint; see same_host_section)"
            if same_host
            else {
                "host_a": ma["environment"],
                "host_b": mb["environment"],
                "elf_idl_and_verdict_core_identical": core_ok,
                "notiming_proof_receipt_identical": all(r["proof_notiming_lf_match"] for r in artifact_rows),
                "bytecode_or_verdict_divergences": bytecode_or_verdict_divergences,
                "toolchain_or_timing_metadata_differences": metadata_only_differences,
                "scope_note": "Observed across these two pinned environments only; makes no claim of determinism across unpinned hosts.",
            }
        ),
        "artifacts": artifact_rows,
        "bytecode_or_verdict_divergences": bytecode_or_verdict_divergences,
        "toolchain_or_timing_metadata_differences": metadata_only_differences,
        "core_artifacts_and_verdicts_matched": core_ok,
    }


def run_negative_controls(base_manifest: dict) -> list[dict]:
    controls = []

    # 1. Single-byte ELF digest mutation
    m_elf = copy.deepcopy(base_manifest)
    orig = m_elf["builds"]["run_1"]["default"]["checked_counter"]["elf_sha256"]
    m_elf["builds"]["run_1"]["default"]["checked_counter"]["elf_sha256"] = ("0" if orig[0] != "0" else "1") + orig[1:]
    r1 = compare_manifests(base_manifest, m_elf)
    controls.append(
        {
            "control": "tamper_elf_sha256",
            "detected": not r1["core_artifacts_and_verdicts_matched"],
            "divergence_count": len(r1["bytecode_or_verdict_divergences"]),
        }
    )

    # 2. Verdict-core proof receipt mutation
    m_verdict = copy.deepcopy(base_manifest)
    orig_v = m_verdict["builds"]["run_1"]["optimized"]["split_balance"]["proof_verdict_core_sha256"]
    m_verdict["builds"]["run_1"]["optimized"]["split_balance"]["proof_verdict_core_sha256"] = (
        "f" if orig_v[0] != "f" else "e"
    ) + orig_v[1:]
    r2 = compare_manifests(base_manifest, m_verdict)
    controls.append(
        {
            "control": "tamper_proof_verdict_core_sha256",
            "detected": not r2["core_artifacts_and_verdicts_matched"],
            "divergence_count": len(r2["bytecode_or_verdict_divergences"]),
        }
    )

    # 3. Rule-proof count downgrade
    m_rule = copy.deepcopy(base_manifest)
    m_rule["builds"]["run_1"]["default"]["checked_accumulator"]["rules_proved"] -= 1
    r3 = compare_manifests(base_manifest, m_rule)
    controls.append(
        {
            "control": "downgrade_rules_proved",
            "detected": not r3["core_artifacts_and_verdicts_matched"],
            "divergence_count": len(r3["bytecode_or_verdict_divergences"]),
        }
    )

    # 4. Intra-host non-repeatability injection (run_2 disagrees with run_1)
    m_intra = copy.deepcopy(base_manifest)
    orig_i = m_intra["builds"]["run_2"]["default"]["checked_counter"]["elf_sha256"]
    m_intra["builds"]["run_2"]["default"]["checked_counter"]["elf_sha256"] = ("a" if orig_i[0] != "a" else "b") + orig_i[1:]
    r4 = compare_manifests(base_manifest, m_intra)
    controls.append(
        {
            "control": "inject_intra_host_run2_divergence",
            "detected": not r4["core_artifacts_and_verdicts_matched"],
            "divergence_count": len(r4["bytecode_or_verdict_divergences"]),
        }
    )

    if not all(c["detected"] for c in controls):
        raise RuntimeError(f"Negative tamper control failed: {controls}")
    return controls


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("dir_a", type=Path, help="First build_twice output directory or manifest.json")
    ap.add_argument("dir_b", type=Path, help="Second build_twice output directory or manifest.json")
    ap.add_argument("--out", type=Path, default=None, help="Optional path to write canonical LF comparison JSON")
    ap.add_argument("--self-test", action="store_true", help="Run 4 negative tamper controls against dir_a")
    args = ap.parse_args()

    ma, raw_a = load_manifest(args.dir_a)
    mb, raw_b = load_manifest(args.dir_b)
    report = compare_manifests(ma, mb)
    report["input_manifests"] = {
        "a_lf_sha256": sha256_lf(raw_a),
        "b_lf_sha256": sha256_lf(raw_b),
    }
    if args.self_test:
        report["negative_tamper_controls"] = run_negative_controls(ma)

    out_bytes = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode("utf-8")
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_bytes(out_bytes)
    sys.stdout.write(out_bytes.decode("utf-8"))

    return 0 if report["core_artifacts_and_verdicts_matched"] else 1


if __name__ == "__main__":
    sys.exit(main())
