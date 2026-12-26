#!/usr/bin/env python3
"""Offline verifier for the evidence index, receipt schema example and community cards.

usage: python3 scripts/verify_evidence_index.py

Checks, read-only:
  1. docs/evidence-index.json structure, tier labels (a)-(e), historical labels.
  2. Pinned git objects, when present in the local clone: blob ids, SHA-256 of
     pinned files on the crust branch, .antt module counts.
  3. examples/fictional-unit-conservation receipt: artifact SHA-256, required
     receipt-schema fields, and an independent recomputation of conservation.
  4. Community cards regenerated from the cached ledger snapshot match the
     committed files; proposals are never labelled funded; no paid claim.
  5. Existing read-only fixture checks (tools/gen_abi.py --check,
     tools/check_op9_fixture.py --check, tools/fixtures/SHA256SUMS).

Exit 0 all checks passed, 1 otherwise. Never writes files. Standard library only.
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def git(*args):
    p = subprocess.run(["git", *args], cwd=ROOT, capture_output=True)
    return p.returncode, p.stdout


def have(obj):
    return git("cat-file", "-e", obj)[0] == 0


TIERS = {
    "a": "(a) document/provenance check",
    "b": "(b) model theorem/kernel check",
    "c": "(c) compiler/model conformance over fictional fixtures",
    "d": "(d) independently reproduced evidence",
    "e": "(e) exact-bytecode refinement",
}


def check_index():
    idx = json.loads((ROOT / "docs/evidence-index.json").read_text(encoding="utf-8"))
    check("index schema", idx.get("schema") == "percolator-crust/evidence-index/v1")
    check("index tier labels (a)-(e)", idx.get("evidence_tiers") == TIERS)
    ids = [e["id"] for e in idx["entries"]]
    check("index entry ids unique", len(ids) == len(set(ids)), f"{len(ids)} entries")
    for e in idx["entries"]:
        check(f"{e['id']}: tier valid", e.get("tier") in TIERS)
        check(f"{e['id']}: not_run listed", isinstance(e.get("not_run"), list) and len(e["not_run"]) > 0)
        check(f"{e['id']}: limitations listed", isinstance(e.get("limitations"), list) and len(e["limitations"]) > 0)
        check(f"{e['id']}: no tier e claim", e.get("tier") != "e")
    hist = {e["id"]: e for e in idx["entries"] if e.get("historical")}
    a = hist.get("HIST-ANTT-4384", {})
    check("historical AnTT entry labelled historical", a.get("historical") is True and "historical" in a.get("status", ""))
    check("historical AnTT entry says not a new measurement", any("Not a new measurement" in x for x in a.get("limitations", [])))
    check("historical CI entry present", "HIST-CI-51136815686" in hist)

    # Pinned objects, only if the local clone has them.
    src = a.get("source", {})
    if have(src.get("commit", "missing")):
        rc, blob = git("rev-parse", f"{src['commit']}:{src['path']}")
        check("crust-branch README blob id", rc == 0 and blob.decode().strip() == src["blob"])
        rc, data = git("show", f"{src['commit']}:{src['path']}")
        check("crust-branch README sha256", rc == 0 and sha256(data) == src["sha256"])
        check("crust-branch README records 4,384 / 163", b"4,384 declarations" in data and b"163 modules" in data)
    else:
        check("crust-branch README pin (object not in clone, skipped)", True, "skipped")
    tree = a.get("recorded_at_tree")
    if tree and have(tree):
        rc, out = git("ls-tree", "-r", "--name-only", tree, "src")
        n = sum(1 for line in out.decode().splitlines() if line.endswith(".antt"))
        check("163 .antt modules at recorded tree 9e83273", n == 163, f"counted {n}")
    pins = idx["pins"]
    if have(pins["percolator_crust_crust_branch"]):
        rc, out = git("ls-tree", "-r", "--name-only", pins["percolator_crust_crust_branch"], "crust")
        files = [l for l in out.decode().splitlines() if l.endswith("-model-receipt.json")]
        entry = next(e for e in idx["entries"] if e["id"] == "HIST-CRUST-MODEL-RECEIPTS")
        listed = sorted(f["path"] for f in entry["files"])
        check("model receipt inventory matches crust branch", sorted(files) == listed, f"{len(files)} files")
        for f in entry["files"]:
            rc, data = git("show", f"{pins['percolator_crust_crust_branch']}:{f['path']}")
            check(f"sha256 {f['path']}", rc == 0 and sha256(data) == f["sha256"])
    if have(pins["percolator_crust_main"]):
        rc, out = git("ls-tree", "-r", "--name-only", pins["percolator_crust_main"], "src")
        n = sum(1 for line in out.decode().splitlines() if line.endswith(".antt"))
        check("main src .antt count recorded as 156", n == 156, f"counted {n}")


def check_receipt():
    ex = ROOT / "examples/fictional-unit-conservation"
    model_raw = (ex / "model.json").read_bytes()
    model = json.loads(model_raw)
    receipt = json.loads((ex / "receipt.json").read_text(encoding="utf-8"))
    schema = json.loads((ROOT / "docs/receipt-schema.json").read_text(encoding="utf-8"))
    for field in schema["required"]:
        check(f"receipt has {field}", field in receipt)
    check("receipt schema id", receipt.get("schema") == "percolator-crust/evidence-receipt/v1")
    check("receipt artifact sha256", receipt["artifact"]["sha256"] == sha256(model_raw))
    check("receipt tier valid", receipt.get("evidence_tier") in TIERS)
    check("receipt result passed", receipt.get("result") == "passed")

    # Independent recomputation, written separately from the generator.
    bal = dict(model["accounts"])
    start = 0
    for v in model["accounts"].values():
        start += v
    ok_steps = 0
    for i, st in enumerate(model["steps"]):
        bal[st["from"]] -= st["amount"]
        bal[st["to"]] += st["amount"]
        end = 0
        for v in bal.values():
            end += v
        bounded = all(0 <= v <= model["capacity"] for v in bal.values())
        same_trace = receipt["trace"][i]["state"] == dict(sorted(bal.items()))
        if end == start and bounded and same_trace:
            ok_steps += 1
    check("independent conservation recomputation", ok_steps == len(model["steps"]), f"{ok_steps}/{len(model['steps'])}")
    check("receipt final state", receipt["final_state"] == dict(sorted(bal.items())))
    refused = 0
    for st in model["refused_steps"]:
        bad = (st["from"] not in bal or st["to"] not in bal or not isinstance(st["amount"], int)
               or st["amount"] < 0 or bal.get(st["from"], 0) < st["amount"])
        refused += 1 if bad else 0
    check("independent refusal check", refused == len(model["refused_steps"]), f"{refused}/{len(model['refused_steps'])}")
    p = subprocess.run([sys.executable, str(ex / "generate_receipt.py"), "--check"], cwd=ROOT, capture_output=True, text=True)
    check("generate_receipt.py --check", p.returncode == 0, p.stdout.strip())
    text = (ex / "model.json").read_text(encoding="utf-8").lower()
    check("toy model is fictional", "fictional" in text)


def check_cards():
    p = subprocess.run([sys.executable, str(ROOT / "scripts/build_community_cards.py"), "--check"], cwd=ROOT, capture_output=True, text=True)
    check("community cards regenerated identically", p.returncode == 0, p.stdout.strip())
    cards = json.loads((ROOT / "docs/community-cards.json").read_text(encoding="utf-8"))
    snap = json.loads((ROOT / "docs/ledger-public-snapshot.json").read_text(encoding="utf-8"))
    by_id = {s["slot_id"]: s for s in snap["slots"]}
    check("cards cover the 10 PL/R17 slots", len(cards["cards"]) == 10 and {c["slot_id"] for c in cards["cards"]} == set(by_id))
    mism = [c["slot_id"] for c in cards["cards"] if c["status"] != by_id[c["slot_id"]]["status"]]
    check("card status matches snapshot", not mism, ",".join(mism))
    counts = cards["pl_r17_counts"]
    check("PL/R17 counts 6 accepted, 4 active", counts.get("accepted") == 6 and counts.get("active") == 4, json.dumps(counts))
    check("no card claims payment", all(c["payment"] == "not paid" for c in cards["cards"]))
    check("funding and payment separate", all("funding" in c and "payment" in c for c in cards["cards"]))
    props = cards["proposed_not_funded"]
    check("six proposals listed separately", [p["slot_id"] for p in props] == [f"PL-{i:02d}" for i in range(6, 12)])
    check("no proposal labelled funded", all(p["funded"] is False and "not funded" in p["label"] for p in props))
    check("proposals not mixed into cards", not ({p["slot_id"] for p in props} & {c["slot_id"] for c in cards["cards"]}))
    blob = json.dumps(cards)
    check("no contributor numeric ids in cards", "contributor_id" not in blob)
    keys = set()

    def walk(o):
        if isinstance(o, dict):
            keys.update(o)
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(cards)
    bad = sorted(k for k in keys if re.search(r"wallet|payout_address|tx_signature|contributor_id|email", k))
    check("no wallet, payout address, transaction or numeric-id fields", not bad, ",".join(bad))
    md = (ROOT / "docs/COMMUNITY-BOARD.md").read_text(encoding="utf-8")
    check("board shows last updated", cards["last_updated"] in md)


def check_fixtures():
    for cmd, label in (
        ([sys.executable, "tools/gen_abi.py", "--check"], "tools/gen_abi.py --check"),
        ([sys.executable, "tools/check_op9_fixture.py", "--check"], "tools/check_op9_fixture.py --check"),
        (["sha256sum", "-c", "--quiet", "tools/fixtures/SHA256SUMS"], "tools/fixtures/SHA256SUMS"),
    ):
        p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        check(label, p.returncode == 0)


def main():
    check_index()
    check_receipt()
    check_cards()
    check_fixtures()
    failed = [r for r in results if not r[1]]
    for name, ok, detail in results:
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f" ({detail})" if detail else ""))
    print(f"{len(results) - len(failed)}/{len(results)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
