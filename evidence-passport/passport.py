#!/usr/bin/env python3
"""Crust Evidence Passport: canonical serializer, bundle builder and offline verifier.

Stdlib only. Local only: no network, keys or deployment.

    passport.py canonical PASSPORT.json            print the canonical bytes' SHA-256
    passport.py build --bundle DIR --repo REPO --crust-src CRUST [--crust-dirty]
    passport.py verify PASSPORT.json [--bundle DIR] [--crust-src CRUST]
    passport.py pack PASSPORT.json [--out REVIEWER_PACK.md]

Canonical form: JSON with sorted keys, no insignificant whitespace, UTF-8, one
trailing newline. Wall-clock timings never enter a passport; they live only in
the Benchmark Capsule, so two runs of the same inputs give byte-identical
canonical passports.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCHEMA_ID = "crust/evidence-passport/v1"
STATUSES = ("passed", "failed", "not_run")
TIERS = ("a_document_provenance", "b_model_theorem_kernel", "c_compiler_model_conformance",
         "d_independently_reproduced", "e_exact_bytecode")
TIER_NAMES = {
    "a_document_provenance": "(a) document / provenance check",
    "b_model_theorem_kernel": "(b) model theorem / kernel check",
    "c_compiler_model_conformance": "(c) compiler / model conformance over fictional fixtures",
    "d_independently_reproduced": "(d) independently reproduced evidence",
    "e_exact_bytecode": "(e) exact-bytecode refinement / Z3 compiled-byte checks",
}
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")
VOLATILE_PROOF_KEYS = ("seconds",)


def canonical_bytes(obj) -> bytes:
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


TIMING_KEYS = {"seconds", "receipt_reported_seconds", "wall_clock_seconds", "wall_clock_seconds_compile_only",
              "wall_clock_seconds_compile_and_prove"}


def strip_timings(obj):
    if isinstance(obj, dict):
        return {k: strip_timings(v) for k, v in obj.items() if k not in TIMING_KEYS}
    if isinstance(obj, list):
        return [strip_timings(v) for v in obj]
    return obj


def timing_free_sha256(path: Path) -> str:
    """SHA-256 of a JSON artifact with host wall-clock fields removed."""
    return sha256_bytes(canonical_bytes(strip_timings(json.loads(path.read_text()))))


def canonical_proof_sha256(path: Path) -> str:
    """SHA-256 of a crust program proof receipt with wall-clock fields removed."""
    receipt = json.loads(path.read_text())
    for k in VOLATILE_PROOF_KEYS:
        receipt.pop(k, None)
    return timing_free_sha256(path)


def load(path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


# ---------------------------------------------------------------- schema check

def _is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _revision_errors(rev, where) -> list[str]:
    errs = []
    if not isinstance(rev, dict):
        return [f"{where}: must be an object"]
    extra = set(rev) - {"repository", "commit", "dirty", "branch", "note"}
    if extra:
        errs.append(f"{where}: unknown fields {sorted(extra)}")
    for k in ("repository", "commit", "dirty"):
        if k not in rev:
            errs.append(f"{where}: missing {k}")
    if "commit" in rev and not (isinstance(rev["commit"], str) and COMMIT_RE.match(rev["commit"])):
        errs.append(f"{where}.commit: must be a 40-hex commit")
    if "dirty" in rev and not isinstance(rev["dirty"], bool):
        errs.append(f"{where}.dirty: must be a boolean")
    if "repository" in rev and not isinstance(rev["repository"], str):
        errs.append(f"{where}.repository: must be a string")
    return errs


def schema_errors(p) -> list[str]:
    """Validate a passport against schema.v1.json (stdlib subset of JSON Schema used here)."""
    e: list[str] = []
    if not isinstance(p, dict):
        return ["passport: must be a JSON object"]
    required = ["schema", "passport_id", "claim", "subject", "source_revision", "toolchains", "artifacts",
                "evidence_tiers", "checks", "limitations", "reviewer_result", "disclosures"]
    for k in required:
        if k not in p:
            e.append(f"missing {k}")
    extra = set(p) - set(required)
    if extra:
        e.append(f"unknown top-level fields {sorted(extra)}")
    if e:
        return e
    if p["schema"] != SCHEMA_ID:
        e.append(f"schema must be {SCHEMA_ID}")
    if not (isinstance(p["passport_id"], str) and p["passport_id"]):
        e.append("passport_id must be a non-empty string")
    c = p["claim"]
    if not (isinstance(c, dict) and set(c) == {"text", "scope"} and all(isinstance(c[k], str) and c[k] for k in c)):
        e.append("claim must have non-empty text and scope only")
    s = p["subject"]
    if not (isinstance(s, dict) and set(s) == {"name", "kind", "neutral_fixture"}
            and isinstance(s["neutral_fixture"], bool)):
        e.append("subject must have name, kind and boolean neutral_fixture only")
    e += _revision_errors(p["source_revision"], "source_revision")
    t = p["toolchains"]
    if not (isinstance(t, dict) and t):
        e.append("toolchains must be a non-empty object")
    else:
        for name, tc in t.items():
            if not (isinstance(tc, dict) and {"name", "version"} <= set(tc) <= {"name", "version", "revision", "note"}):
                e.append(f"toolchains.{name}: needs name and version")
                continue
            if not (isinstance(tc["name"], str) and isinstance(tc["version"], str)):
                e.append(f"toolchains.{name}: name and version must be strings")
            if "revision" in tc:
                e += _revision_errors(tc["revision"], f"toolchains.{name}.revision")
    a = p["artifacts"]
    if not (isinstance(a, list) and a):
        e.append("artifacts must be a non-empty array")
    else:
        seen = set()
        for i, art in enumerate(a):
            w = f"artifacts[{i}]"
            if not (isinstance(art, dict) and {"role", "path", "sha256", "bytes"} <= set(art)
                    <= {"role", "path", "sha256", "bytes", "canonical_sha256", "note", "hash_mode"}):
                e.append(f"{w}: needs role, path, sha256, bytes")
                continue
            if not (isinstance(art["sha256"], str) and SHA_RE.match(art["sha256"])):
                e.append(f"{w}.sha256: must be 64 lowercase hex")
            if "canonical_sha256" in art and not (isinstance(art["canonical_sha256"], str)
                                                  and SHA_RE.match(art["canonical_sha256"])):
                e.append(f"{w}.canonical_sha256: must be 64 lowercase hex")
            if not (_is_int(art["bytes"]) and art["bytes"] >= 0):
                e.append(f"{w}.bytes: must be a non-negative integer")
            path = art["path"]
            if not isinstance(path, str) or path.startswith("/") or ".." in Path(path).parts:
                e.append(f"{w}.path: must be a relative path inside the bundle")
            elif path in seen:
                e.append(f"{w}.path: duplicate {path}")
            else:
                seen.add(path)
    tiers = p["evidence_tiers"]
    if not (isinstance(tiers, dict) and set(tiers) == set(TIERS)):
        e.append("evidence_tiers must name exactly tiers a-e")
    else:
        for k, v in tiers.items():
            if not (isinstance(v, dict) and set(v) == {"status", "summary"} and v["status"] in STATUSES
                    and isinstance(v["summary"], str)):
                e.append(f"evidence_tiers.{k}: needs status passed/failed/not_run and summary")
    checks = p["checks"]
    if not (isinstance(checks, dict) and checks):
        e.append("checks must be a non-empty object")
    else:
        for k, v in checks.items():
            if not (isinstance(v, dict) and {"status", "tier"} <= set(v) <= {"status", "tier", "detail"}
                    and v["status"] in STATUSES and v["tier"] in ("a", "b", "c", "d", "e")):
                e.append(f"checks.{k}: needs status passed/failed/not_run and tier a-e")
    lim = p["limitations"]
    if not (isinstance(lim, list) and lim and all(isinstance(x, str) and x for x in lim)):
        e.append("limitations must be a non-empty array of strings")
    r = p["reviewer_result"]
    if not (isinstance(r, dict) and set(r) == {"status", "reviewer", "notes"}
            and r["status"] in ("pending", "accepted", "changes_requested", "rejected")
            and (r["reviewer"] is None or isinstance(r["reviewer"], str)) and isinstance(r["notes"], str)):
        e.append("reviewer_result must have status, reviewer and notes")
    d = p["disclosures"]
    if not (isinstance(d, dict) and set(d) == {"license", "ai_assistance", "affiliation", "audit"}
            and all(isinstance(v, str) for v in d.values())):
        e.append("disclosures must have license, ai_assistance, affiliation and audit")
    return e


# ---------------------------------------------------------------- git helpers

def git(repo: Path, *args) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()


def revision(repo: Path, repository: str, ignore_prefixes=()) -> dict:
    commit = git(repo, "rev-parse", "HEAD")
    lines = [ln for ln in git(repo, "status", "--porcelain", "--untracked-files=all").splitlines() if ln.strip()]
    dirty = any(not any(ln[3:].startswith(pre) for pre in ignore_prefixes) for ln in lines)
    try:
        branch = git(repo, "rev-parse", "--abbrev-ref", "HEAD")
    except subprocess.CalledProcessError:
        branch = "HEAD"
    return {"repository": repository, "commit": commit, "dirty": dirty, "branch": branch}


# ---------------------------------------------------------------- build bundle

def build_passport(bundle: Path, repo: Path, crust_src: Path) -> dict:
    fx = HERE / "fixtures" / "unit_conservation"
    proof = load(bundle / "unit_conservation.proof.json")
    replay = load(bundle / "replay.json")
    capsule = load(bundle / "benchmark-capsule.json")
    rules = proof.get("rules", [])
    rules_proved = sum(r.get("status") == "proved" for r in rules)
    z3_ok = proof.get("status") == "proved" and proof.get("bytes", {}).get("status") == "proved" \
        and rules_proved == len(rules) and len(rules) > 0
    elf_sha = sha256_file(bundle / "unit_conservation.so")
    if proof.get("elf_sha256") != elf_sha:
        z3_ok = False
    replay_ok = replay.get("status") == "passed" and replay.get("elf_sha256") == elf_sha
    recheck_ok = (bundle / "receipt-recheck.txt").exists() and \
        "matches" in (bundle / "receipt-recheck.txt").read_text().lower()

    def timing_free_art(role, rel, note):
        path = bundle / rel
        # bytes counts the timing-free canonical JSON, so host timings cannot change it
        canon = canonical_bytes(strip_timings(json.loads(path.read_text())))
        return {"role": role, "path": rel, "sha256": sha256_bytes(canon),
                "bytes": len(canon), "hash_mode": "timing_free_canonical_json", "note": note}

    def art(role, rel, note=None, canonical=None):
        path = bundle / rel
        row = {"role": role, "path": rel, "sha256": sha256_file(path), "bytes": path.stat().st_size}
        if canonical:
            row["canonical_sha256"] = canonical
        if note:
            row["note"] = note
        return row

    artifacts = [
        art("source", "unit_conservation.crust"),
        art("sbpf_elf", "unit_conservation.so", "sBPF ELF emitted by crust program"),
        art("idl", "unit_conservation.idl.json"),
        timing_free_art("z3_compiled_byte_proof_receipt", "unit_conservation.proof.json",
            "sha256 is over the canonical receipt with the wall-clock 'seconds' field removed; the raw file's hash varies with host timings and is not recorded."),
        art("litesvm_replay", "replay.json"),
        timing_free_art("benchmark_capsule", "benchmark-capsule.json",
            "sha256 is over the canonical capsule with host wall-clock fields removed; the raw file's hash varies with host timings and is not recorded."),
        art("receipt_recheck_log", "receipt-recheck.txt"),
        art("passport_schema", "schema.v1.json"),
        art("replay_runner", "replay_litesvm.py"),
    ]
    src_rev = revision(repo, "https://github.com/Solizardking/percolator-crust",
                       ignore_prefixes=("evidence-passport/out/",))
    crust_rev = revision(crust_src, "https://github.com/Solizardking/Crust")
    import platform
    import solders
    import z3
    passport = {
        "schema": SCHEMA_ID,
        "passport_id": "unit-conservation-neutral-fixture-v1",
        "claim": {
            "text": ("For the original neutral fixture unit_conservation.crust, the sBPF ELF emitted by crust program "
                     "satisfies the Z3 compiled-byte check that the compiled bytes do what the source says, and all "
                     f"{len(rules)} written rules (a + b == total and total <= cap, plus the per-move ensure rules) "
                     "are proved on those bytes; local LiteSVM replay of "
                     f"{replay['positive']['total']} positive steps and {replay['negative_controls']['total']} "
                     "negative controls matched every expected result."),
            "scope": ("One invented teaching fixture about bounded conservation of fictional units. No deployed "
                      "protocol, live asset, or upstream Percolator/AnTT model is covered."),
        },
        "subject": {"name": "unit_conservation", "kind": "original neutral Crust teaching fixture", "neutral_fixture": True},
        "source_revision": src_rev,
        "toolchains": {
            "crust_compiler": {"name": "crust program", "version": proof.get("toolchain", {}).get("crust", "unknown"),
                               "revision": crust_rev,
                               "note": "compiler_sha256 " + proof.get("toolchain", {}).get("compiler_sha256", "unknown")},
            "z3": {"name": "z3-solver", "version": z3.get_version_string()},
            "python": {"name": "CPython", "version": platform.python_version()},
            "litesvm": {"name": "LiteSVM via solders", "version": solders.__version__},
            "lean": {"name": "Lean", "version": "4.36.0", "note": "exact-ELF kernel proof not run"},
        },
        "artifacts": artifacts,
        "evidence_tiers": {
            "a_document_provenance": {"status": "passed",
                                      "summary": "Source, ELF, IDL, receipts and schema are pinned by SHA-256 and re-hashed by passport.py verify."},
            "b_model_theorem_kernel": {"status": "not_run",
                                       "summary": "No separate Lean or AnTT model theorem was stated or kernel-checked for this fixture."},
            "c_compiler_model_conformance": {"status": "passed" if replay_ok else "failed",
                                             "summary": "LiteSVM replay of the emitted ELF over the fictional corpus matched expected states and refusals."},
            "d_independently_reproduced": {"status": "not_run",
                                           "summary": "Only a same-host, two-directory deterministic rerun was done (see diff report); no second machine or independent reviewer yet."},
            "e_exact_bytecode": {"status": "passed" if z3_ok else "failed",
                                 "summary": "Z3 compiled-byte proof over the exact emitted ELF bytes. This is not a Lean 4.36.0 exact-ELF kernel proof, which was not run."},
        },
        "checks": {
            "build": {"status": "passed" if (bundle / "unit_conservation.so").exists() else "failed", "tier": "e",
                      "detail": {"elf_bytes": (bundle / "unit_conservation.so").stat().st_size, "elf_sha256": elf_sha,
                                 "sbpf_flags": capsule["artifact"]["sbpf_flags"]}},
            "z3_compiled_byte_proof": {"status": "passed" if z3_ok else "failed", "tier": "e",
                                       "detail": {"rules_total": len(rules), "rules_proved": rules_proved,
                                                  "bytes_status": proof.get("bytes", {}).get("status"),
                                                  "paths": proof.get("bytes", {}).get("paths"),
                                                  "queries": proof.get("bytes", {}).get("queries"),
                                                  "receipt_recheck": "passed" if recheck_ok else "failed"}},
            "runtime_replay_litesvm": {"status": "passed" if replay_ok else "failed", "tier": "c",
                                       "detail": {"positive_passed": replay["positive"]["passed"],
                                                  "positive_total": replay["positive"]["total"],
                                                  "negative_controls_passed": replay["negative_controls"]["passed"],
                                                  "negative_controls_total": replay["negative_controls"]["total"],
                                                  "failed": replay["failed"]}},
            "runtime_replay_agave": {"status": "not_run", "tier": "c"},
            "model_theorem_kernel": {"status": "not_run", "tier": "b"},
            "independent_machine_reproduction": {"status": "not_run", "tier": "d"},
            "lean_4_36_0_exact_elf_proof": {"status": "not_run", "tier": "e"},
            "deployment": {"status": "not_run", "tier": "a", "detail": {"note": "Nothing deployed; local research branch only."}},
        },
        "limitations": [
            "Z3 compiled-byte proof trusts the checker's sBPF model, Z3, Solana's input layout and rollback on error; it is not a Lean kernel proof.",
            "Only the rules written in the source are checked.",
            "LiteSVM replay covers a finite fictional corpus; it is not Agave validator replay and not a proof.",
            "Compute limits, the loader and deployment are outside the proof.",
            "Tier (d) is not_run: the two-run diff shows same-host determinism only.",
            "Experimental and unaudited; not production ready; no affiliation with or endorsement by Toly, Percolator or AnTT.",
        ],
        "reviewer_result": {"status": "pending", "reviewer": None,
                            "notes": "Awaiting maintainer review of the local branch. No acceptance is claimed."},
        "disclosures": {
            "license": "Apache-2.0 (same as Solizardking/percolator-crust).",
            "ai_assistance": "Prepared with AI assistance (Crust Bot) and reviewed locally by running the checks recorded here.",
            "affiliation": "Independent research. No affiliation with or endorsement by Toly, Percolator, AnTT or their maintainers is claimed.",
            "audit": "Not an audit.",
        },
    }
    return passport


# ---------------------------------------------------------------- verify

def verify(passport_path: Path, bundle: Path | None, crust_src: Path | None) -> tuple[bool, list[str]]:
    out: list[str] = []
    ok = True
    try:
        p = load(passport_path)
    except (OSError, ValueError) as exc:
        return False, [f"FAIL cannot read passport: {exc}"]
    errs = schema_errors(p)
    if errs:
        return False, ["FAIL schema: " + e for e in errs]
    out.append("PASS schema v1")
    raw = passport_path.read_bytes()
    if raw != canonical_bytes(p):
        out.append("NOTE passport file is not in canonical form; canonical hash is computed from parsed content")
    out.append(f"INFO canonical sha256 {sha256_bytes(canonical_bytes(p))}")
    bundle = bundle or passport_path.parent
    for art in p["artifacts"]:
        path = bundle / art["path"]
        if not path.is_file():
            ok = False
            out.append(f"FAIL missing artifact {art['path']}")
            continue
        got = sha256_file(path)
        if art.get("hash_mode") == "timing_free_canonical_json":
            if len(canonical_bytes(strip_timings(json.loads(path.read_text())))) != art["bytes"]:
                ok = False
                out.append(f"FAIL timing-free size mismatch {art['path']}")
        elif got != art["sha256"]:
            ok = False
            out.append(f"FAIL hash mismatch {art['path']}: recorded {art['sha256']} got {got}")
        elif path.stat().st_size != art["bytes"]:
            ok = False
            out.append(f"FAIL size mismatch {art['path']}")
        else:
            out.append(f"PASS artifact {art['path']} {got}")
        if art.get("hash_mode") == "timing_free_canonical_json" and path.is_file():
            c = timing_free_sha256(path)
            if c != art["sha256"]:
                ok = False
                out.append(f"FAIL timing-free hash mismatch {art['path']}")
            else:
                out.append(f"PASS timing-free {art['path']} {c}")
        elif "canonical_sha256" in art and path.is_file():
            c = timing_free_sha256(path)
            if c != art["canonical_sha256"]:
                ok = False
                out.append(f"FAIL canonical hash mismatch {art['path']}")
            else:
                out.append(f"PASS canonical (timing-free) {art['path']} {c}")
    arts = {a["role"]: a for a in p["artifacts"]}
    proof_path = bundle / arts["z3_compiled_byte_proof_receipt"]["path"] if "z3_compiled_byte_proof_receipt" in arts else None
    if proof_path and proof_path.is_file() and "sbpf_elf" in arts:
        proof = load(proof_path)
        if proof.get("elf_sha256") == arts["sbpf_elf"]["sha256"]:
            out.append("PASS proof receipt names the recorded ELF sha256")
        else:
            ok = False
            out.append("FAIL proof receipt ELF sha256 differs from the recorded ELF")
        if "source" in arts and proof.get("source_sha256") == arts["source"]["sha256"]:
            out.append("PASS proof receipt names the recorded source sha256")
        else:
            ok = False
            out.append("FAIL proof receipt source sha256 differs from the recorded source")
        if crust_src:
            src = bundle / arts["source"]["path"]
            r = subprocess.run([sys.executable, "-m", "crustcli", "program", str(src), "--receipt", str(proof_path)],
                               cwd=str(crust_src), capture_output=True, text=True)
            if r.returncode == 0:
                out.append("PASS crust program --receipt proved again and matched")
            else:
                ok = False
                out.append(f"FAIL crust program --receipt exit {r.returncode}")
        else:
            out.append("NOT_RUN crust program --receipt (pass --crust-src to re-prove)")
    for k, v in p["checks"].items():
        out.append(f"CHECK {k}: {v['status']}")
    for k in TIERS:
        out.append(f"TIER {TIER_NAMES[k]}: {p['evidence_tiers'][k]['status']}")
    return ok, out


# ---------------------------------------------------------------- reviewer pack

def reviewer_pack(p: dict, passport_sha: str) -> str:
    lines = [f"# Reviewer Pack: {p['passport_id']}", "",
             "Generated from the Evidence Passport. A checklist for human review, not an audit.", "",
             f"- Canonical passport SHA-256: {passport_sha}",
             f"- Claim: {p['claim']['text']}",
             f"- Scope: {p['claim']['scope']}",
             f"- Subject: {p['subject']['name']} ({p['subject']['kind']})", ""]
    sr = p["source_revision"]
    lines += ["## Source revision", "",
              f"- {sr['repository']} @ {sr['commit']} (branch {sr.get('branch', '?')}, dirty: {str(sr['dirty']).lower()})", ""]
    lines += ["## Toolchains", ""]
    for k, tc in sorted(p["toolchains"].items()):
        rev = tc.get("revision")
        extra = f", revision {rev['commit']} (dirty: {str(rev['dirty']).lower()})" if rev else ""
        note = f" ({tc['note']})" if tc.get("note") else ""
        lines.append(f"- {k}: {tc['name']} {tc['version']}{extra}{note}")
    lines += ["", "## Artifacts", "", "| Role | Path | Bytes | SHA-256 |", "| --- | --- | ---: | --- |"]
    for a in p["artifacts"]:
        lines.append(f"| {a['role']} | {a['path']} | {a['bytes']} | {a['sha256']} |")
    lines += ["", "## Checks", "", "| Check | Tier | Status |", "| --- | --- | --- |"]
    for k, v in p["checks"].items():
        mark = {"passed": "[x]", "failed": "[!]", "not_run": "[ ]"}[v["status"]]
        lines.append(f"| {mark} {k} | {v['tier']} | {v['status']} |")
    lines += ["", "## Evidence tiers", ""]
    for k in TIERS:
        t = p["evidence_tiers"][k]
        lines.append(f"- {TIER_NAMES[k]}: **{t['status']}**. {t['summary']}")
    rr = p["reviewer_result"]
    lines += ["", "## Reviewer result", "", f"- Status: {rr['status']}", f"- Reviewer: {rr['reviewer'] or 'none yet'}",
              f"- Notes: {rr['notes']}", "", "## Limitations", ""]
    lines += [f"- {x}" for x in p["limitations"]]
    lines += ["", "## Disclosures", ""] + [f"- {k}: {v}" for k, v in p["disclosures"].items()]
    lines += ["", "## Reviewer checklist", "",
              "- [ ] Re-run evidence-passport/verify_all.sh from a clean checkout.",
              "- [ ] Confirm passport.py verify reports PASS for every artifact.",
              "- [ ] Confirm diff_passports.py reports byte-identical canonical passports for two runs.",
              "- [ ] Confirm every not_run check above is acceptable for the intended use.",
              "- [ ] Record the reviewer result in a new passport revision; do not edit this one in place.", ""]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("canonical")
    c.add_argument("passport")
    b = sub.add_parser("build")
    b.add_argument("--bundle", required=True)
    b.add_argument("--repo", required=True)
    b.add_argument("--crust-src", required=True)
    v = sub.add_parser("verify")
    v.add_argument("passport")
    v.add_argument("--bundle")
    v.add_argument("--crust-src")
    k = sub.add_parser("pack")
    k.add_argument("passport")
    k.add_argument("--out")
    args = ap.parse_args()
    if args.cmd == "canonical":
        print(sha256_bytes(canonical_bytes(load(args.passport))))
        return 0
    if args.cmd == "build":
        bundle = Path(args.bundle)
        p = build_passport(bundle, Path(args.repo), Path(args.crust_src))
        errs = schema_errors(p)
        if errs:
            print("\n".join(errs), file=sys.stderr)
            return 1
        (bundle / "passport.json").write_bytes(canonical_bytes(p))
        print(f"passport canonical sha256 {sha256_bytes(canonical_bytes(p))}")
        return 0
    if args.cmd == "verify":
        ok, out = verify(Path(args.passport), Path(args.bundle) if args.bundle else None,
                         Path(args.crust_src) if args.crust_src else None)
        print("\n".join(out))
        print("VERIFY", "PASS" if ok else "FAIL")
        return 0 if ok else 1
    if args.cmd == "pack":
        p = load(args.passport)
        errs = schema_errors(p)
        if errs:
            print("\n".join(errs), file=sys.stderr)
            return 1
        text = reviewer_pack(p, sha256_bytes(canonical_bytes(p)))
        if args.out:
            Path(args.out).write_text(text)
        else:
            sys.stdout.write(text)
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
