#!/usr/bin/env python3
"""Deterministic receipt for the fictional unit conservation example.

usage: python3 examples/fictional-unit-conservation/generate_receipt.py [--check]

Reads model.json next to this file, applies the fictional moves with checked
integer arithmetic, checks conservation and bounds after every step, checks
that each refused step is refused for the stated reason, and writes
receipt.json. With --check nothing is written: the receipt is regenerated in
memory and compared byte-for-byte with the committed receipt.json.

Offline and standard-library only. Fictional units only; no protocol model.
"""
import hashlib
import json
import platform
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODEL = HERE / "model.json"
RECEIPT = HERE / "receipt.json"


class Refused(Exception):
    pass


def apply_step(state, step, capacity):
    if step.get("op") != "move":
        raise Refused("unknown operation")
    src, dst, amt = step.get("from"), step.get("to"), step.get("amount")
    if src not in state or dst not in state:
        raise Refused("unknown account")
    if src == dst:
        raise Refused("source and destination must differ")
    if not isinstance(amt, int) or isinstance(amt, bool) or amt < 0:
        raise Refused("amount must be a non-negative integer")
    if state[src] < amt:
        raise Refused("insufficient fictional units")
    if state[dst] + amt > capacity:
        raise Refused("destination capacity exceeded")
    new = dict(state)
    new[src] -= amt
    new[dst] += amt
    return new


def invariants(state, total, capacity):
    return {
        "conserved": sum(state.values()) == total,
        "non_negative": all(v >= 0 for v in state.values()),
        "within_capacity": all(v <= capacity for v in state.values()),
    }


def build_receipt():
    raw = MODEL.read_bytes()
    m = json.loads(raw)
    state = dict(m["accounts"])
    cap = m["capacity"]
    total = sum(state.values())
    trace = []
    checks = []
    for i, step in enumerate(m["steps"], 1):
        state = apply_step(state, step, cap)
        inv = invariants(state, total, cap)
        trace.append({"step": i, **step, "state": dict(sorted(state.items())), **inv})
        checks.append(all(inv.values()))
    refusals = []
    for step in m["refused_steps"]:
        try:
            apply_step(state, step, cap)
            refusals.append({**step, "refused": False, "observed_reason": None})
        except Refused as e:
            refusals.append({**step, "refused": True, "observed_reason": str(e)})
    refusals_ok = all(r["refused"] and r["observed_reason"] == r["reason"] for r in refusals)
    passed = all(checks) and refusals_ok
    return {
        "schema": "percolator-crust/evidence-receipt/v1",
        "receipt_id": "fictional-unit-conservation",
        "artifact": {
            "path": "examples/fictional-unit-conservation/model.json",
            "sha256": hashlib.sha256(raw).hexdigest(),
        },
        "source_revision": {
            "repository": "Solizardking/percolator-crust",
            "note": "Content-addressed by artifact.sha256; the containing commit is the PR head that carries this file.",
        },
        "checker": {
            "name": "examples/fictional-unit-conservation/generate_receipt.py",
            "version": "1",
            "runtime": "CPython",
            "runtime_version_recorded": platform.python_version(),
            "runtime_note": "The runtime version is informational and excluded from --check comparison only if it differs; see verify_evidence_index.py.",
        },
        "scoped_claim": (
            "For this fictional model only: every applied move keeps the sum of fictional units "
            "equal to the initial total, keeps every account between 0 and capacity, and each "
            "listed refused step is refused for the stated reason. Checked by direct execution "
            "of the listed steps in Python."
        ),
        "evidence_tier": "c",
        "evidence_tier_label": "(c) compiler/model conformance over fictional fixtures",
        "result": "passed" if passed else "failed",
        "initial_total": total,
        "final_state": dict(sorted(state.items())),
        "trace": trace,
        "refusals": refusals,
        "counts": {
            "steps_applied": len(trace),
            "steps_conserved": sum(1 for t in trace if t["conserved"]),
            "refusals_expected": len(refusals),
            "refusals_observed": sum(1 for r in refusals if r["refused"]),
        },
        "not_run": [
            "Lean 4.36.0 kernel check",
            "Z3 compiled-byte proof",
            "LiteSVM/Agave runtime replay",
            "exact-bytecode refinement",
            "deployment",
        ],
        "limitations": [
            "Direct execution of a finite list of fictional steps; not a proof for all inputs.",
            "Not independently reproduced by a third party.",
            "Says nothing about any protocol, market, token or deployed program.",
        ],
    }


def dumps(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False, sort_keys=True) + "\n"


def main(argv):
    text = dumps(build_receipt())
    if "--check" in argv:
        if not RECEIPT.exists() or RECEIPT.read_text(encoding="utf-8") != text:
            # Allow a different recorded Python patch version: compare without that field.
            if RECEIPT.exists():
                a = json.loads(RECEIPT.read_text(encoding="utf-8"))
                b = json.loads(text)
                a["checker"]["runtime_version_recorded"] = b["checker"]["runtime_version_recorded"]
                if dumps(a) == dumps(b):
                    print("receipt.json is current (runtime version differs, informational)")
                    return 0
            print("receipt.json is missing or out of date")
            return 1
        print("receipt.json is current")
        return 0
    RECEIPT.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {RECEIPT.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
