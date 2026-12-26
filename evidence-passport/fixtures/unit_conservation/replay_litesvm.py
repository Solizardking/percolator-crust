#!/usr/bin/env python3
"""LiteSVM runtime replay of the neutral unit_conservation fixture. Local only.

    python3 replay_litesvm.py --crust-src CRUST_CHECKOUT --build BUILD_DIR --out replay.json

BUILD_DIR holds unit_conservation.so and unit_conservation.idl.json written by
`crust program`. Every case runs in a fresh local LiteSVM (solders). Positive
cases must succeed and leave the expected buckets with a + b == total and
total <= cap. Negative controls must be refused with the expected error code and
leave the account bytes unchanged. No network, wallet, key or deployment.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

U64_MAX = (1 << 64) - 1
HERE = Path(__file__).resolve().parent


def disc(name: str) -> bytes:
    return hashlib.sha256(f"global:{name}".encode()).digest()[:8]


def acct_disc(name: str) -> bytes:
    return hashlib.sha256(f"account:{name}".encode()).digest()[:8]


def pack_state(a, b, total, cap) -> bytes:
    return acct_disc("Buckets") + struct.pack("<QQQQ", a, b, total, cap)


# Each scenario is a fresh VM. Steps run in order on one Buckets account.
# kind: positive | negative. expect: "ok" or an error code.
# state: planted account bytes before the step (None = fresh zero account owned by the program).
SCENARIOS = [
    {"id": "P01-open-and-move-both-ways", "steps": [
        {"id": "P01a", "kind": "positive", "op": "open", "args": [40, 60, 100], "create": True, "expect": "ok",
         "after": [40, 60, 100, 100]},
        {"id": "P01b", "kind": "positive", "op": "move_a_to_b", "args": [15], "expect": "ok", "after": [25, 75, 100, 100]},
        {"id": "P01c", "kind": "positive", "op": "move_b_to_a", "args": [75], "expect": "ok", "after": [100, 0, 100, 100]},
        {"id": "P01d", "kind": "positive", "op": "move_a_to_b", "args": [100], "expect": "ok", "after": [0, 100, 100, 100]},
    ]},
    {"id": "P02-open-boundaries", "steps": [
        {"id": "P02a", "kind": "positive", "op": "open", "args": [0, 0, 0], "create": True, "expect": "ok",
         "after": [0, 0, 0, 0]},
    ]},
    {"id": "P03-open-u64-max-total", "steps": [
        {"id": "P03a", "kind": "positive", "op": "open", "args": [U64_MAX - 1, 1, U64_MAX], "create": True,
         "expect": "ok", "after": [U64_MAX - 1, 1, U64_MAX, U64_MAX]},
        {"id": "P03b", "kind": "positive", "op": "move_a_to_b", "args": [U64_MAX - 1], "expect": "ok",
         "after": [0, U64_MAX, U64_MAX, U64_MAX]},
        {"id": "P03c", "kind": "positive", "op": "move_b_to_a", "args": [U64_MAX], "expect": "ok",
         "after": [U64_MAX, 0, U64_MAX, U64_MAX]},
    ]},
    {"id": "P04-open-below-cap", "steps": [
        {"id": "P04a", "kind": "positive", "op": "open", "args": [3, 4, 1000], "create": True, "expect": "ok",
         "after": [3, 4, 7, 1000]},
        {"id": "P04b", "kind": "positive", "op": "move_b_to_a", "args": [4], "expect": "ok", "after": [7, 0, 7, 1000]},
    ]},
    {"id": "N01-open-a-above-cap", "steps": [
        {"id": "N01", "kind": "negative", "op": "open", "args": [11, 0, 10], "create": True, "expect": 6000},
    ]},
    {"id": "N02-open-sum-above-cap", "steps": [
        {"id": "N02", "kind": "negative", "op": "open", "args": [6, 5, 10], "create": True, "expect": 6001},
    ]},
    {"id": "N03-open-sum-overflows-u64", "steps": [
        {"id": "N03", "kind": "negative", "op": "open", "args": [U64_MAX, 1, U64_MAX], "create": True, "expect": 6001,
         "note": "b <= cap - a rejects; a + b would exceed u64"},
    ]},
    {"id": "N04-move-zero-a-to-b", "steps": [
        {"id": "N04a", "kind": "positive", "op": "open", "args": [5, 5, 10], "create": True, "expect": "ok",
         "after": [5, 5, 10, 10]},
        {"id": "N04b", "kind": "negative", "op": "move_a_to_b", "args": [0], "expect": 6002},
    ]},
    {"id": "N05-move-more-than-a-underflow", "steps": [
        {"id": "N05a", "kind": "positive", "op": "open", "args": [5, 5, 10], "create": True, "expect": "ok",
         "after": [5, 5, 10, 10]},
        {"id": "N05b", "kind": "negative", "op": "move_a_to_b", "args": [6], "expect": 6003},
        {"id": "N05c", "kind": "negative", "op": "move_a_to_b", "args": [U64_MAX], "expect": 6003},
    ]},
    {"id": "N06-move-zero-b-to-a", "steps": [
        {"id": "N06a", "kind": "positive", "op": "open", "args": [5, 5, 10], "create": True, "expect": "ok",
         "after": [5, 5, 10, 10]},
        {"id": "N06b", "kind": "negative", "op": "move_b_to_a", "args": [0], "expect": 6004},
    ]},
    {"id": "N07-move-more-than-b-underflow", "steps": [
        {"id": "N07a", "kind": "positive", "op": "open", "args": [5, 5, 10], "create": True, "expect": "ok",
         "after": [5, 5, 10, 10]},
        {"id": "N07b", "kind": "negative", "op": "move_b_to_a", "args": [6], "expect": 6005},
    ]},
    {"id": "N08-move-on-unopened-account", "steps": [
        {"id": "N08", "kind": "negative", "op": "move_a_to_b", "args": [1], "expect": 1, "plant_raw_zero": True,
         "note": "zero account has no Buckets tag"},
    ]},
    {"id": "N09-unknown-discriminator", "steps": [
        {"id": "N09a", "kind": "positive", "op": "open", "args": [5, 5, 10], "create": True, "expect": "ok",
         "after": [5, 5, 10, 10]},
        {"id": "N09b", "kind": "negative", "op": "raw", "data_hex": "ffffffffffffffff" + "0100000000000000",
         "expect": 3},
    ]},
    {"id": "N10-truncated-instruction-data", "steps": [
        {"id": "N10a", "kind": "positive", "op": "open", "args": [5, 5, 10], "create": True, "expect": "ok",
         "after": [5, 5, 10, 10]},
        {"id": "N10b", "kind": "negative", "op": "raw", "data_hex": disc("move_a_to_b").hex() + "01000000",
         "expect": 3},
    ]},
    {"id": "N11-open-twice", "steps": [
        {"id": "N11a", "kind": "positive", "op": "open", "args": [5, 5, 10], "create": True, "expect": "ok",
         "after": [5, 5, 10, 10]},
        {"id": "N11b", "kind": "negative", "op": "open", "args": [1, 1, 10], "expect": 1,
         "note": "an opened account is no longer an empty new account"},
    ]},
    {"id": "N12-account-owned-by-another-program", "steps": [
        {"id": "N12", "kind": "negative", "op": "move_b_to_a", "args": [1], "expect": 1,
         "plant_owner": "other", "plant": [5, 5, 10, 10]},
    ]},
    {"id": "N13-move-would-overflow-destination-u64", "steps": [
        {"id": "N13", "kind": "negative", "op": "move_a_to_b", "args": [2], "expect": 2,
         "plant": [2, U64_MAX - 1, 1, 1],
         "note": "planted state breaks a + b == total on purpose; b + amount overflows u64 and traps (error 2)"},
    ]},
]


def program_units(logs) -> int | None:
    found = None
    for line in logs:
        if " consumed " in line and " compute units" in line:
            try:
                found = int(line.split(" consumed ")[1].split(" ")[0])
            except (IndexError, ValueError):
                pass
    return found


def error_code(answer):
    err = answer.err()
    inner = getattr(err, "err", None)
    code = getattr(inner, "code", None)
    if code is None:
        code = getattr(err, "code", None)
    return code


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--crust-src", required=True)
    ap.add_argument("--build", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    crust = Path(args.crust_src).resolve()
    sys.path[:0] = [str(crust), str(crust / "sdk" / "python")]
    import solders
    from solders.account import Account
    from solders.instruction import AccountMeta as RawMeta, Instruction as RawIx
    from solders.message import Message
    from solders.pubkey import Pubkey
    from solders.transaction import Transaction
    from solders.transaction_metadata import TransactionMetadata
    from crust_sdk.app import address_bytes
    from crust_sdk.programs import Build
    from crust_sdk.vm import LocalVm

    build_dir = Path(args.build)
    elf = (build_dir / "unit_conservation.so").read_bytes()
    idl = json.loads((build_dir / "unit_conservation.idl.json").read_text())
    idl_disc = {i["name"]: bytes(i["discriminator"]) for i in idl["instructions"]}
    for name, d in idl_disc.items():
        if d != disc(name):
            raise SystemExit(f"IDL discriminator for {name} differs from sha256('global:{name}')[:8]")
    built = Build("unit_conservation", "", elf, idl)
    space = 8 + 32
    reserve = (128 + space) * 6960
    key = lambda text: Pubkey(address_bytes(text))

    results = []
    for sc in SCENARIOS:
        vm = LocalVm(built)
        app = vm.app
        program = key(app.program_id)
        payer = vm.wallet("payer")
        bk = vm.address("buckets")
        other = key(vm.address("other owner"))
        raw = vm._vm
        for st in sc["steps"]:
            if "plant" in st:
                owner = other if st.get("plant_owner") == "other" else program
                raw.set_account(key(bk), Account(reserve, pack_state(*st["plant"]), owner, False, 0))
            if st.get("plant_raw_zero"):
                raw.set_account(key(bk), Account(reserve, bytes(space), program, False, 0))
            acct = raw.get_account(key(bk))
            before = bytes(acct.data) if acct else None
            instrs = []
            if st["op"] == "raw":
                instrs.append(RawIx(program, bytes.fromhex(st["data_hex"]), [RawMeta(key(bk), False, True)]))
            elif st["op"] == "open":
                a, b, cap = st["args"]
                if st.get("create"):
                    instrs.append(app.create("Buckets", bk, payer=payer))
                instrs.append(app.instruction("open", {"buckets": bk}, {"a": a, "b": b, "cap": cap}))
            else:
                instrs.append(app.instruction(st["op"], {"buckets": bk}, {"amount": st["args"][0]}))
            metas = [i if isinstance(i, RawIx) else RawIx(key(i.program_id), i.data, [
                RawMeta(key(m.address), m.signer, m.writable) for m in i.accounts]) for i in instrs]
            raw.expire_blockhash()
            fees = vm._fees
            msg = Message.new_with_blockhash(metas, fees.pubkey(), raw.latest_blockhash())
            sig = fees.sign_message(bytes(msg))
            answer = raw.send_transaction(Transaction.populate(msg, [sig] * msg.header.num_required_signatures))
            ok = isinstance(answer, TransactionMetadata)
            meta = answer if ok else answer.meta()
            code = None if ok else error_code(answer)
            acct = raw.get_account(key(bk))
            after = bytes(acct.data) if acct else None
            row = {"id": st["id"], "scenario": sc["id"], "kind": st["kind"], "op": st["op"],
                   "expected": st["expect"], "observed": "ok" if ok else code,
                   "tx_compute_units": meta.compute_units_consumed(),
                   "program_compute_units": program_units(meta.logs()),
                   "includes_system_create": bool(st.get("create"))}
            problems = []
            if st["expect"] == "ok":
                if not ok:
                    problems.append(f"expected success, got error {code}")
                else:
                    vals = list(struct.unpack("<QQQQ", after[8:]))
                    row["after"] = dict(zip(["a", "b", "total", "cap"], vals))
                    if vals != st["after"]:
                        problems.append(f"state {vals} != expected {st['after']}")
                    if vals[0] + vals[1] != vals[2]:
                        problems.append("conservation a + b == total broken")
                    if vals[2] > vals[3]:
                        problems.append("bound total <= cap broken")
            else:
                if ok:
                    problems.append("expected refusal, call succeeded")
                elif code != st["expect"]:
                    problems.append(f"error {code} != expected {st['expect']}")
                if after != before and not (st.get("create") and before == bytes(space)):
                    problems.append("refused call changed account bytes")
                if st.get("create") and after not in (before, bytes(space)):
                    problems.append("refused open left account bytes behind")
            row["passed"] = not problems
            if problems:
                row["problems"] = problems
            if "note" in st:
                row["note"] = st["note"]
            results.append(row)

    def dist(rows):
        vals = sorted(r["program_compute_units"] for r in rows if r["program_compute_units"] is not None)
        if not vals:
            return None
        return {"count": len(vals), "min": vals[0], "max": vals[-1],
                "median": vals[len(vals) // 2] if len(vals) % 2 else (vals[len(vals) // 2 - 1] + vals[len(vals) // 2]) / 2,
                "mean": round(sum(vals) / len(vals), 4), "values": vals}

    pos = [r for r in results if r["kind"] == "positive"]
    neg = [r for r in results if r["kind"] == "negative"]
    summary = {
        "schema": "percolator-crust/unit-conservation-replay/v1",
        "runtime": f"LiteSVM via solders {solders.__version__}",
        "elf_sha256": hashlib.sha256(elf).hexdigest(),
        "cases_total": len(results),
        "positive": {"total": len(pos), "passed": sum(r["passed"] for r in pos)},
        "negative_controls": {"total": len(neg), "passed": sum(r["passed"] for r in neg)},
        "failed": sum(not r["passed"] for r in results),
        "program_cu_positive_without_create": dist([r for r in pos if not r["includes_system_create"]]),
        "program_cu_positive_with_system_create": dist([r for r in pos if r["includes_system_create"]]),
        "program_cu_negative_controls": dist(neg),
        "cases": results,
        "status": "passed" if all(r["passed"] for r in results) else "failed",
        "limits": ["Local LiteSVM replay of one neutral fixture; not Agave validator replay, not a proof."],
    }
    Path(args.out).write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    print(f"replay {summary['status']}: positive {summary['positive']['passed']}/{summary['positive']['total']}, "
          f"negative controls {summary['negative_controls']['passed']}/{summary['negative_controls']['total']}, "
          f"failed {summary['failed']}")
    return 0 if summary["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
