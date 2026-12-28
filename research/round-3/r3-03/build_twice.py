#!/usr/bin/env python3
"""R3-03 compiler artifact reproducibility builder (`build_twice.py`).

Executes two fresh, isolated builds (`run_1` and `run_2`) in both default and `--optimize`
modes for each benign synthetic `.crust` program in `examples/` against a pinned
`Solizardking/Crust` checkout.

Records:
  1. Exact sBPF ELF (`.so`) byte length and SHA-256.
  2. Exact `.idl.json` byte length and LF-normalized SHA-256.
  3. Three `.proof.json` (`crust/program-proof/v1`) digests to separate wall-clock timing
     and host toolchain metadata from verdict/bytecode determinism:
       - `proof_raw_sha256`: raw bytes emitted by `crustcli program` (includes `seconds`
         wall-clock float and `toolchain.compiler_sha256` / `toolchain.z3`).
       - `proof_notiming_lf_sha256`: canonical JSON excluding only wall-clock `seconds`.
       - `proof_verdict_core_sha256`: canonical JSON of `check_receipt`'s invariant core
         (`schema`, `program`, `network`, `optimize`, `source_sha256`, `elf_sha256`,
         `elf_bytes`, `bytes`, `rules`, `limits`, `status`).
  4. Independent re-verification of every emitted `.proof.json` via
     `crustcli program <src> --receipt <proof.json> --json`.

Writes a versioned reproducibility manifest (`manifest.json`, canonical LF) into `--out`.
Offline only: no network, no signing keys, no deployed programs.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
EXAMPLES_DIR = HERE / "examples"
DEFAULT_CRUST_PIN = "c8009ac2f029bca4f25b2b2aa874b8e5f329ecc9"
EXPECTED_LF_COMPILER_SHA256 = "fe1402f6213718b159a84e43993a0288183d14e4a5f1fe1d6eb8734e9c5ddfe0"

CORPUS = (
    ("checked_counter", "r3_checked_counter", EXAMPLES_DIR / "checked_counter.crust"),
    ("split_balance", "r3_split_balance", EXAMPLES_DIR / "split_balance.crust"),
    ("checked_accumulator", "r3_checked_accumulator", EXAMPLES_DIR / "checked_accumulator.crust"),
)

VERDICT_CORE_KEYS = (
    "schema",
    "program",
    "network",
    "optimize",
    "source_sha256",
    "elf_sha256",
    "elf_bytes",
    "bytes",
    "rules",
    "limits",
    "status",
)


class BuildFailure(Exception):
    pass


def ensure(cond: bool, msg: str) -> None:
    if not cond:
        raise BuildFailure(msg)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_lf(data: bytes) -> str:
    return sha256_bytes(data.replace(b"\r\n", b"\n"))


def canonical_json_bytes(obj: object) -> bytes:
    return (json.dumps(obj, indent=2, sort_keys=True) + "\n").encode("utf-8")


def proof_notiming_sha256(proof_obj: dict) -> str:
    stripped = {k: v for k, v in proof_obj.items() if k != "seconds"}
    return sha256_bytes(canonical_json_bytes(stripped))


def proof_verdict_core_sha256(proof_obj: dict) -> str:
    core = {k: proof_obj[k] for k in VERDICT_CORE_KEYS if k in proof_obj}
    return sha256_bytes(canonical_json_bytes(core))


def git_info(repo: Path) -> tuple[str | None, bool, str | None]:
    try:
        rev = subprocess.check_output(
            ["git", "-C", str(repo), "rev-parse", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        dirty = subprocess.check_output(
            ["git", "-C", str(repo), "status", "--porcelain"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        try:
            autocrlf = subprocess.check_output(
                ["git", "-C", str(repo), "config", "--get", "core.autocrlf"],
                text=True,
                stderr=subprocess.DEVNULL,
            ).strip()
        except subprocess.CalledProcessError:
            autocrlf = "unset"
        return rev, (dirty == ""), autocrlf
    except (OSError, subprocess.CalledProcessError):
        return None, False, None


def detect_z3_version(crust_home: Path) -> str | None:
    cmd = [
        sys.executable,
        "-c",
        "from importlib import metadata; print('.'.join(metadata.version('z3-solver').split('.')[:3]))",
    ]
    proc = subprocess.run(cmd, cwd=crust_home, capture_output=True, text=True)
    return proc.stdout.strip() if proc.returncode == 0 else None


def detect_compiler_line_endings(crust_home: Path) -> str:
    folder = crust_home / "compiler"
    py_files = sorted(folder.rglob("*.py"))
    crlf_count = sum(1 for p in py_files if b"\r\n" in p.read_bytes())
    if crlf_count == 0:
        return "LF"
    if crlf_count == len(py_files):
        return "CRLF"
    return f"MIXED({crlf_count}/{len(py_files)}_CRLF)"


def build_single_pass(crust_home: Path, pass_dir: Path, optimize: bool) -> dict:
    if pass_dir.exists():
        shutil.rmtree(pass_dir)
    pass_dir.mkdir(parents=True, exist_ok=True)

    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONHASHSEED="0")
    artifacts = {}
    for slug, prog_name, src in CORPUS:
        ensure(src.exists(), f"missing example source: {src}")
        # Stage a clean LF source copy in pass_dir/_src so CRLF checkouts of examples do not alter source_sha256
        src_dir = pass_dir / "_src"
        src_dir.mkdir(parents=True, exist_ok=True)
        clean_src = src_dir / src.name
        clean_src_bytes = src.read_bytes().replace(b"\r\n", b"\n")
        clean_src.write_bytes(clean_src_bytes)

        item_dir = pass_dir / slug
        cmd = [
            sys.executable,
            "-m",
            "crustcli",
            "program",
            str(clean_src),
            "--out-dir",
            str(item_dir),
            "--json",
        ]
        if optimize:
            cmd.append("--optimize")
        proc = subprocess.run(cmd, cwd=crust_home, env=env, capture_output=True, text=True)

        elf_path = item_dir / f"{prog_name}.so"
        proof_path = item_dir / f"{prog_name}.proof.json"
        idl_path = item_dir / f"{prog_name}.idl.json"
        ensure(
            proc.returncode == 0 and elf_path.exists() and proof_path.exists() and idl_path.exists(),
            f"{slug} (optimize={optimize}) failed (exit {proc.returncode}): {proc.stderr[-500:]}",
        )

        # Re-verify receipt using Crust's built-in verifier (`crustcli program --receipt`)
        verify_cmd = [
            sys.executable,
            "-m",
            "crustcli",
            "program",
            str(clean_src),
            "--receipt",
            str(proof_path),
            "--json",
        ]
        vproc = subprocess.run(verify_cmd, cwd=crust_home, env=env, capture_output=True, text=True)
        vjson = json.loads(vproc.stdout) if vproc.stdout.strip() else {"matches": False}
        ensure(
            vproc.returncode == 0 and vjson.get("matches") is True,
            f"{slug} receipt re-verification failed: {vproc.stdout} {vproc.stderr}",
        )

        elf_bytes = elf_path.read_bytes()
        proof_bytes = proof_path.read_bytes()
        idl_bytes = idl_path.read_bytes()
        proof_obj = json.loads(proof_bytes.decode("utf-8"))
        rules = proof_obj.get("rules", [])

        artifacts[slug] = {
            "program": prog_name,
            "optimize": optimize,
            "exit_code": proc.returncode,
            "receipt_recheck_matches": True,
            "source_sha256": sha256_bytes(clean_src_bytes),
            "receipt_source_sha256": proof_obj.get("source_sha256"),
            "elf_bytes": len(elf_bytes),
            "elf_sha256": sha256_bytes(elf_bytes),
            "idl_bytes": len(idl_bytes),
            "idl_lf_sha256": sha256_lf(idl_bytes),
            "proof_receipt_bytes": len(proof_bytes),
            "proof_raw_sha256": sha256_bytes(proof_bytes),
            "proof_notiming_lf_sha256": proof_notiming_sha256(proof_obj),
            "proof_verdict_core_sha256": proof_verdict_core_sha256(proof_obj),
            "recorded_seconds": proof_obj.get("seconds"),
            "status": proof_obj.get("status"),
            "bytes_status": proof_obj.get("bytes", {}).get("status"),
            "compiler_sha256": proof_obj.get("toolchain", {}).get("compiler_sha256"),
            "crust_version": proof_obj.get("toolchain", {}).get("crust"),
            "z3_in_receipt": proof_obj.get("toolchain", {}).get("z3"),
            "rules_proved": sum(1 for r in rules if r.get("status") == "proved"),
            "rules_total": len(rules),
            "rules": [
                {"instruction": r["instruction"], "line": r["line"], "rule": r["rule"], "status": r["status"]}
                for r in rules
            ],
        }
        ensure(
            artifacts[slug]["source_sha256"] == artifacts[slug]["receipt_source_sha256"],
            f"{slug}: source_sha256 mismatch",
        )
        ensure(
            artifacts[slug]["status"] == "proved"
            and artifacts[slug]["bytes_status"] == "proved"
            and artifacts[slug]["rules_proved"] == artifacts[slug]["rules_total"],
            f"{slug}: not all rules or bytes proved",
        )
    return artifacts


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--crust-home", type=Path, required=True, help="Pinned Solizardking/Crust checkout")
    ap.add_argument("--out", type=Path, required=True, help="Output directory for dual fresh builds")
    ap.add_argument("--crust-pin", default=DEFAULT_CRUST_PIN)
    ap.add_argument("--label", default=None, help="Optional logical environment label")
    ap.add_argument("--allow-unpinned-local-tree", action="store_true")
    args = ap.parse_args()

    crust_home = args.crust_home.resolve()
    out_dir = args.out.resolve()
    rev, clean, autocrlf = git_info(crust_home)
    pin_ok = (rev == args.crust_pin) and clean
    ensure(
        pin_ok or args.allow_unpinned_local_tree,
        f"Crust checkout must be clean at {args.crust_pin} (got rev={rev}, clean={clean})",
    )

    z3_ver = detect_z3_version(crust_home)
    ensure(z3_ver is not None, "z3-solver is required (recommended: z3-solver==5.5.0)")
    compiler_eol = detect_compiler_line_endings(crust_home)

    out_dir.mkdir(parents=True, exist_ok=True)
    builds = {}
    for run_id in ("run_1", "run_2"):
        builds[run_id] = {
            "default": build_single_pass(crust_home, out_dir / run_id / "default", optimize=False),
            "optimized": build_single_pass(crust_home, out_dir / run_id / "optimized", optimize=True),
        }

    # Evaluate same-host repeatability across run_1 vs run_2, separating deterministic fields from wall-clock `seconds`
    deterministic_diffs = []
    raw_timing_drifts = []
    for mode in ("default", "optimized"):
        for slug, _, _ in CORPUS:
            a = builds["run_1"][mode][slug]
            b = builds["run_2"][mode][slug]
            for field in (
                "elf_sha256",
                "elf_bytes",
                "idl_lf_sha256",
                "idl_bytes",
                "proof_notiming_lf_sha256",
                "proof_verdict_core_sha256",
                "compiler_sha256",
                "status",
                "bytes_status",
                "rules_proved",
                "rules_total",
            ):
                if a[field] != b[field]:
                    deterministic_diffs.append(
                        {"mode": mode, "example": slug, "field": field, "run_1": a[field], "run_2": b[field]}
                    )
            if a["proof_raw_sha256"] != b["proof_raw_sha256"]:
                raw_timing_drifts.append(
                    {
                        "mode": mode,
                        "example": slug,
                        "run_1_seconds": a["recorded_seconds"],
                        "run_2_seconds": b["recorded_seconds"],
                        "run_1_raw_sha256": a["proof_raw_sha256"],
                        "run_2_raw_sha256": b["proof_raw_sha256"],
                        "notiming_lf_sha256_equal": a["proof_notiming_lf_sha256"] == b["proof_notiming_lf_sha256"],
                    }
                )

    sample_compiler_sha = builds["run_1"]["default"]["checked_counter"]["compiler_sha256"]
    env_meta = {
        "label": args.label or f"{platform.system().lower()}-{platform.machine().lower()}",
        "os_system": platform.system(),
        "os_release": platform.release(),
        "machine": platform.machine(),
        "python_version": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "z3_version": z3_ver,
        "git_core_autocrlf": autocrlf,
        "crust_compiler_tree_eol": compiler_eol,
        "crust_compiler_sha256": sample_compiler_sha,
        "crust_compiler_matches_lf_reference": sample_compiler_sha == EXPECTED_LF_COMPILER_SHA256,
        "target_architecture": "sBPF (Solana BPF ELF64 little-endian)",
    }

    manifest = {
        "schema": "crust-r3/reproducibility-manifest/v1",
        "slot": "R3-03",
        "upstream_reference": "https://github.com/aeyakovenko/lean-svm/issues/228",
        "pins": {
            "crust_pin_expected": args.crust_pin,
            "crust_checkout_revision": rev,
            "crust_checkout_clean": clean,
            "crust_checkout_pin_verified": pin_ok,
            "expected_lf_compiler_sha256": EXPECTED_LF_COMPILER_SHA256,
            "z3_dependency_pin": "z3-solver==5.5.0",
        },
        "environment": env_meta,
        "corpus": [
            {
                "slug": slug,
                "program": prog,
                "file": f"examples/{src.name}",
                "source_sha256": sha256_lf(src.read_bytes()),
            }
            for slug, prog, src in CORPUS
        ],
        "builds": builds,
        "same_host_repeatability": {
            "fresh_builds_per_mode": 2,
            "total_program_builds": 12,
            "elf_idl_and_notiming_receipts_identical": len(deterministic_diffs) == 0,
            "deterministic_differences": deterministic_diffs,
            "raw_proof_wallclock_seconds_drifts": raw_timing_drifts,
        },
        "evidence_separation": {
            "exhaustive_finite_checks": "Exact SHA-256 and byte-length comparisons across 2 fresh builds x 2 optimization modes x 3 synthetic programs (12 builds), plus crustcli --receipt re-verification on all 12 emitted proof receipts.",
            "sampled_tests": "None.",
            "formal_theorems": "Single-program Z3 sBPF bytecode proofs emitted by crustcli for the rules written in each synthetic program; no theorem about compiler determinism across unpinned hosts or upstream Lean-SVM (#228).",
        },
    }

    manifest_bytes = canonical_json_bytes(manifest)
    (out_dir / "manifest.json").write_bytes(manifest_bytes)
    summary = {
        "environment_label": env_meta["label"],
        "crust_compiler_tree_eol": compiler_eol,
        "crust_compiler_sha256": sample_compiler_sha,
        "manifest_lf_sha256": sha256_bytes(manifest_bytes),
        "same_host_elf_idl_and_notiming_identical": len(deterministic_diffs) == 0,
        "raw_wallclock_seconds_drift_count": len(raw_timing_drifts),
    }
    sys.stdout.write((json.dumps(summary, indent=2, sort_keys=True) + "\n"))
    return 0 if len(deterministic_diffs) == 0 else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BuildFailure as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        sys.exit(1)
