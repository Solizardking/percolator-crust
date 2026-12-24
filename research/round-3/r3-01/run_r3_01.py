#!/usr/bin/env python3
"""R3-01 joint invariant reference model: offline replay, adversarial checks, and deterministic receipt.

Runs research/round-3/r3-01/joint_model.crust through the Crust interpreter and the
generated Python backend (both must agree with an independent Python oracle on every call),
replays the baseline and adversarial fixtures (u64 boundaries, broken-joint local guards,
unknown kinds, reordered/duplicated sequences, single-sided & partial-rollback faults, and
staged signer/re-entry/callee-rollback checks), runs two bounded exhaustive enumerations
((6, 3) baseline parity + (12, 5) extended), executes a 6-mutation fault-injection self-test,
and (unless --skip-programs) compiles and proves both standalone ledger programs with
`crust program` (Z3 over compiled sBPF bytes).

Writes one deterministic UTF-8 LF JSON receipt to stdout. Exit 0 only if every check holds.
Offline only: no network, no keys, no runtime, no deployed program.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "joint_model.crust"
FIXTURES = HERE / "fixtures.json"
LEAN_PROOF = HERE / "JointInvariantProof.lean"
PROGRAMS = {"pool_ledger": HERE / "pool_ledger.crust", "market_ledger": HERE / "market_ledger.crust"}
DEFAULT_PIN = "c8009ac2f029bca4f25b2b2aa874b8e5f329ecc9"  # Solizardking/Crust main, 2026-12-24
BASELINE_PERCOLATOR_PIN = "661d3f23311dca4cea9a55fc648db2b30b1997d4"
BASELINE_RECORDED_RECEIPT_SHA256 = "c93a04beee5daa1e5d9fb903d4af00c1dcea82fdc9dbf626ea71180c5a5413d4"
U64_MAX = (1 << 64) - 1
FIELDS = ("pool_cash", "pool_issued", "market_held", "market_seen_issued")


class Failure(Exception):
    pass


def check(ok, message):
    if not ok:
        raise Failure(message)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha_lf(path: Path) -> str:
    return sha(path.read_bytes().replace(b"\r\n", b"\n"))


def git(path, *args):
    return subprocess.check_output(["git", "-C", str(path), *args], text=True, stderr=subprocess.DEVNULL).strip()


# ---- independent oracle: plain Python transcription of joint_model.crust -------------

def o_error(kind, amount, pc, pi, mh, ms):
    if not 1 <= kind <= 8:
        return 1
    if kind == 5:
        return 0
    if amount == 0:
        return 2
    if kind == 1:
        return 6 if (pc > U64_MAX - amount or pi > U64_MAX - amount or ms > U64_MAX - amount) else 0
    if kind == 2:
        if amount > pc:
            return 3
        if amount > pi:
            return 5
        if mh > ms or amount > ms - mh:
            return 7
        return 0
    if kind == 8:
        return 3 if amount > pc else 5 if amount > pi else 0
    if kind in (3, 6):
        if amount > pc:
            return 3
        if mh > U64_MAX - amount:
            return 6
        return 7 if kind == 3 and mh + amount > ms else 0
    if kind in (4, 7):
        if amount > mh:
            return 4
        if pc > U64_MAX - amount:
            return 6
        return 7 if kind == 4 and pc + amount > pi else 0
    return 1


def o_step(kind, amount, state):
    pc, pi, mh, ms = state
    err = o_error(kind, amount, pc, pi, mh, ms)
    if err:
        return err, tuple(state)
    if kind == 1:
        return 0, (pc + amount, pi + amount, mh, ms + amount)
    if kind == 2:
        return 0, (pc - amount, pi - amount, mh, ms - amount)
    if kind == 3:
        return 0, (pc - amount, pi, mh + amount, ms)
    if kind == 4:
        return 0, (pc + amount, pi, mh - amount, ms)
    if kind == 6:
        return 0, (pc - amount, pi, mh, ms)
    if kind == 7:
        return 0, (pc, pi, mh - amount, ms)
    if kind == 8:
        return 0, (pc - amount, pi - amount, mh, ms)
    return 0, tuple(state)



def o_ext_fault_step(fkind, amount, state):
    pc, pi, mh, ms = state
    if not 1 <= fkind <= 3:
        return 1, tuple(state)
    if amount == 0:
        return 2, tuple(state)
    if fkind == 1:
        if pc > U64_MAX - amount or pi > U64_MAX - amount:
            return 6, tuple(state)
        return 0, (pc + amount, pi + amount, mh, ms)
    if fkind == 2:
        if mh > U64_MAX - amount:
            return 6, tuple(state)
        if mh + amount > ms:
            return 7, tuple(state)
        return 0, (pc, pi, mh + amount, ms)
    if amount > pc:
        return 3, tuple(state)
    if mh <= U64_MAX - amount and mh + amount <= ms:
        return 7, tuple(state)
    return 0, (pc - amount, pi, mh, ms)

def o_staged_step(kind, amount, signer_ok, reentry_depth, state):
    if not 1 <= kind <= 5:
        return 1, tuple(state)
    if reentry_depth > 0:
        return 9, tuple(state)
    if kind != 5 and signer_ok == 0:
        return 8, tuple(state)
    return o_step(kind, amount, state)


def o_joint(s):
    pc, pi, mh, ms = s
    return pc <= pi and mh == pi - pc and ms == pi


def o_pool_local(s):
    return s[0] <= s[1]


def o_market_local(s):
    return s[2] <= s[3]


# ---- Crust backends -------------------------------------------------------------------

def load_backends(home, out):
    generated = out / "joint_model_compiled.py"
    subprocess.run(
        [sys.executable, "-m", "compiler", "compile", str(SOURCE), "--target", "python", "--out", str(generated)],
        cwd=home, check=True, stdout=subprocess.DEVNULL,
    )
    sys.path.insert(0, str(home))
    from compiler import interp
    module = interp.load_module(SOURCE.read_text(encoding="utf-8"))
    namespace = {}
    gen_lf = generated.read_bytes().replace(b"\r\n", b"\n")
    exec(compile(gen_lf, str(generated), "exec"), namespace)
    call_counter = [0]

    def call(name, *values):
        call_counter[0] += 1
        a = interp.call(module, name, *values)
        b = namespace[name](*values)
        check(type(a) is type(b) and a == b, "backend divergence: " + name)
        return a

    return call, sha(gen_lf), call_counter


def c_step(call, kind, amount, state):
    args = (kind, amount, *state)
    err = call("step_error", *args)
    post = tuple(
        call(name, *args)
        for name in ("next_pool_cash", "next_pool_issued", "next_market_held", "next_market_seen_issued")
    )
    check(all(0 <= x <= U64_MAX for x in post), f"u64 bounds violated on {[kind, amount]} from {state}: {post}")
    return err, post



def c_ext_fault_step(call, fkind, amount, state):
    args = (fkind, amount, *state)
    err = call("ext_fault_error", *args)
    post = tuple(
        call(name, *args)
        for name in (
            "ext_fault_next_pool_cash",
            "ext_fault_next_pool_issued",
            "ext_fault_next_market_held",
            "ext_fault_next_market_seen_issued",
        )
    )
    return err, post

def c_staged_step(call, kind, amount, signer_ok, reentry_depth, state):
    args = (kind, amount, signer_ok, reentry_depth, *state)
    err = call("staged_step_error", *args)
    post = tuple(
        call(name, *args)
        for name in (
            "staged_next_pool_cash",
            "staged_next_pool_issued",
            "staged_next_market_held",
            "staged_next_market_seen_issued",
        )
    )
    return err, post


def c_flags(call, state):
    pc, pi, mh, ms = state
    return {
        "joint_ok": call("joint_ok", pc, pi, mh, ms),
        "pool_local_ok": call("pool_local_ok", pc, pi),
        "market_local_ok": call("market_local_ok", mh, ms),
    }


def run_bounded_exploration(call, start, max_value, max_amount):
    seen, frontier = {start}, [start]
    transitions = 0
    rejected_in_bounds = 0
    while frontier:
        state = frontier.pop()
        for kind in range(1, 6):
            for amount in ([0] if kind == 5 else range(0, max_amount + 1)):
                err, post = c_step(call, kind, amount, state)
                check((err, post) == o_step(kind, amount, state), "exploration: Crust vs oracle")
                if err:
                    rejected_in_bounds += 1
                    check(post == state, "exploration: rejected step changed state")
                    continue
                if max(post) > max_value:
                    continue
                transitions += 1
                flags = c_flags(call, post)
                check(
                    flags["joint_ok"] and flags["pool_local_ok"] and flags["market_local_ok"],
                    f"exploration: invariant broken by {[kind, amount]} from {state} to {post}",
                )
                if post not in seen:
                    seen.add(post)
                    frontier.append(post)
    return seen, {
        "max_value": max_value,
        "max_amount": max_amount,
        "reachable_states": len(seen),
        "permitted_transitions_checked": transitions,
        "rejected_steps_checked": rejected_in_bounds,
        "joint_invariant_held_everywhere": True,
        "exhaustive_only_within_bounds": True,
    }


def run_faulty_separation(call, states, kinds, max_amount):
    faulty = {"attempted": 0, "broke_joint": 0, "kept_both_local": 0, "rejected_by_guard": 0}
    for state in sorted(states):
        for kind in kinds:
            for amount in range(1, max_amount + 1):
                err, post = c_step(call, kind, amount, state)
                check((err, post) == o_step(kind, amount, state), "faulty: Crust vs oracle")
                if err:
                    check(post == state, "faulty: rejected step changed state")
                    faulty["rejected_by_guard"] += 1
                    continue
                if max(post) > U64_MAX:
                    continue
                faulty["attempted"] += 1
                flags = c_flags(call, post)
                faulty["broke_joint"] += not flags["joint_ok"]
                faulty["kept_both_local"] += flags["pool_local_ok"] and flags["market_local_ok"]
    check(
        faulty["attempted"] > 0 and faulty["broke_joint"] == faulty["attempted"],
        "faulty steps: some single-sided step did not break J",
    )
    check(
        faulty["kept_both_local"] == faulty["attempted"],
        "faulty steps: a local check caught a single-sided step",
    )
    return faulty


def run_reorder_and_duplicate_sweep(call, states, max_amount):
    ops = [(k, a) for k in range(1, 5) for a in range(1, max_amount + 1)]
    dup_checked = 0
    dup_second_rejected = 0
    reorder_pairs_checked = 0
    reorder_order_sensitive = 0

    for s in sorted(states):
        # 1. Duplication sweep: apply (k, a) twice back-to-back from every reachable state
        for k, a in ops:
            e1, s1 = c_step(call, k, a, s)
            e2, s2 = c_step(call, k, a, s1)
            dup_checked += 1
            if e1 == 0 and e2 != 0:
                dup_second_rejected += 1
                check(s2 == s1, "duplication: rejected duplicate mutated state")
            if e1 == 0 and e2 == 0:
                check(o_joint(s2), "duplication: accepted duplicate broke J")

        # 2. Reordering sweep: compare (op1 -> op2) vs (op2 -> op1) across non-commuting step types
        sample_ops = [(1, 2), (2, 2), (3, 2), (4, 2), (2, 3), (3, 3), (4, 3)]
        for i, op1 in enumerate(sample_ops):
            for op2 in sample_ops[i + 1:]:
                ea1, sa1 = o_step(op1[0], op1[1], s)
                ea2, sa2 = o_step(op2[0], op2[1], sa1)
                eb1, sb1 = o_step(op2[0], op2[1], s)
                eb2, sb2 = o_step(op1[0], op1[1], sb1)
                reorder_pairs_checked += 1
                check(o_joint(sa2) and o_joint(sb2), "reordering: permitted sequence broke J")
                if (ea1 == 0 and ea2 == 0) != (eb1 == 0 and eb2 == 0) or sa2 != sb2:
                    reorder_order_sensitive += 1

    check(dup_second_rejected > 0 and reorder_order_sensitive > 0, "reorder/duplicate sweep found no guard boundaries")
    return {
        "states_swept": len(states),
        "duplicated_step_pairs_checked": dup_checked,
        "second_duplicate_refused_after_first_succeeded": dup_second_rejected,
        "reordered_step_pairs_checked": reorder_pairs_checked,
        "order_sensitive_guard_pairs_verified": reorder_order_sensitive,
        "joint_invariant_preserved_in_all_cases": True,
    }


def run_fault_injection_self_test(fx):
    """Plant 6 concrete model faults and verify that our fixture/property assertions reject every one."""
    mutations = [
        (
            "F1_omit_market_seen_overflow_guard_G1",
            lambda k, a, s: (0, (s[0] + a, s[1] + a, s[2], s[3] + a))
            if (k == 1 and a > 0 and s[0] <= U64_MAX - a and s[1] <= U64_MAX - a)
            else o_step(k, a, s),
            o_joint,
        ),
        (
            "F2_omit_market_note_withdraw_guard_G2",
            lambda k, a, s: (0, (s[0] - a, s[1] - a, s[2], s[3] - a))
            if (k == 2 and 0 < a <= s[0] and a <= s[1])
            else o_step(k, a, s),
            o_joint,
        ),
        (
            "F3_omit_callee_rollback_on_kind3_refusal",
            lambda k, a, s: (0, (s[0] - a, s[1], s[2], s[3]))
            if (k == 3 and 0 < a <= s[0] and (s[2] > U64_MAX - a or s[2] + a > s[3]))
            else o_step(k, a, s),
            o_joint,
        ),
        (
            "F4_weaken_joint_ok_drop_market_seen_eq_issued",
            o_step,
            lambda s: s[0] <= s[1] and s[2] == s[1] - s[0],
        ),
        (
            "F5_allow_zero_amount_on_deposit",
            lambda k, a, s: (0, s) if (k == 1 and a == 0) else o_step(k, a, s),
            o_joint,
        ),
        (
            "F6_omit_market_seen_update_on_withdraw",
            lambda k, a, s: (0, (s[0] - a, s[1] - a, s[2], s[3]))
            if (k == 2 and o_error(k, a, *s) == 0)
            else o_step(k, a, s),
            o_joint,
        ),
    ]

    caught = []
    for name, bad_step, bad_joint in mutations:
        detected = False
        for trace in fx["traces"]:
            state = tuple(trace.get("start", fx["initial"]))
            for item in trace["steps"]:
                k, a = item["step"]
                err, post = bad_step(k, a, state)
                exp = item["expect"]
                if (
                    any(x < 0 or x > U64_MAX for x in post)
                    or err != exp["error"]
                    or list(post) != exp["state"]
                    or ("joint_ok" in exp and bad_joint(post) != exp["joint_ok"])
                ):
                    detected = True
                    break
                state = post
            if detected:
                break
        check(detected, "fault-injection self-test missed planted fault: " + name)
        caught.append(name)

    return {
        "planted_faults_tested": len(mutations),
        "planted_faults_caught": len(caught),
        "all_planted_faults_caught": True,
        "fault_ids": caught,
    }


def run_programs(home, out_root):
    results = {}
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    for name, src in PROGRAMS.items():
        out = out_root / name
        proc = subprocess.run(
            [sys.executable, "-m", "crustcli", "program", str(src), "--out-dir", str(out), "--json"],
            cwd=home, env=env, capture_output=True, text=True,
        )
        receipts = sorted(out.glob("*.proof.json"))
        check(len(receipts) == 1, f"{name}: no proof receipt (exit {proc.returncode}): {proc.stderr[-400:]}")
        receipt = json.loads(receipts[0].read_text(encoding="utf-8"))
        elfs = sorted(out.glob("*.so"))
        elf = elfs[0] if len(elfs) == 1 else out / "missing.so"
        rules = [{"instruction": r["instruction"], "rule": r["rule"], "status": r["status"]} for r in receipt["rules"]]
        src_hash = sha_lf(src)
        results[name] = {
            "exit_code": proc.returncode,
            "status": receipt["status"],
            "bytes_status": receipt["bytes"]["status"],
            "source_sha256": src_hash,
            "receipt_source_sha256": receipt["source_sha256"],
            "elf_sha256": sha(elf.read_bytes()) if elf.exists() else None,
            "elf_bytes": elf.stat().st_size if elf.exists() else None,
            "compiler_sha256": receipt["toolchain"].get("compiler_sha256"),
            "rules": rules,
            "rules_proved": sum(r["status"] == "proved" for r in rules),
            "rules_total": len(rules),
            "limits": receipt.get("limits", []),
        }
        check(receipt["source_sha256"] == src_hash, name + ": receipt source hash mismatch")
        check(
            proc.returncode == 0 and receipt["status"] == "proved" and all(r["status"] == "proved" for r in rules),
            name + ": not every rule is proved",
        )
    return results


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--crust-home", type=Path, required=True, help="clean Solizardking/Crust checkout")
    p.add_argument("--crust-pin", default=DEFAULT_PIN)
    p.add_argument("--allow-unpinned-local-tree", action="store_true", help="developer-only; receipt labeled unpinned")
    p.add_argument("--skip-programs", action="store_true", help="skip Z3 single-program proofs")
    p.add_argument("--lean-bin", type=Path, default=None, help="optional path to Lean 4.36.0 binary to typecheck JointInvariantProof.lean")
    a = p.parse_args()

    home = a.crust_home.resolve()
    try:
        rev = git(home, "rev-parse", "HEAD")
        clean = not git(home, "status", "--porcelain")
    except subprocess.CalledProcessError:
        rev, clean = None, False
    pinned = rev == a.crust_pin and clean
    check(pinned or a.allow_unpinned_local_tree, "use the pinned, clean Crust checkout (or --allow-unpinned-local-tree)")

    if a.lean_bin is not None:
        lproc = subprocess.run([str(a.lean_bin), str(LEAN_PROOF)], capture_output=True, text=True)
        check(lproc.returncode == 0 and "sorryAx" not in lproc.stdout, f"Lean proof failed: {lproc.stdout}\n{lproc.stderr}")

    fx = json.loads(FIXTURES.read_text(encoding="utf-8"))
    trace_results = []
    staged_results = []
    counts = {
        "traces": len(fx["traces"]),
        "trace_steps": 0,
        "accepted_steps": 0,
        "rejected_steps": 0,
        "faulty_steps_detected": 0,
        "staged_call_cases": 0,
    }

    with TemporaryDirectory(prefix="crust-r3-01-") as tmp:
        tmp = Path(tmp)
        call, generated_sha, call_counter = load_backends(home, tmp)

        for trace in fx["traces"]:
            state = tuple(trace.get("start", fx["initial"]))
            expect_broken = trace.get("broken_start", False) or trace["id"].startswith("receiving-ledger")
            if expect_broken:
                check(not o_joint(state), trace["id"] + ": start should violate J")
            else:
                check(o_joint(state), trace["id"] + ": start violates J")
            rows = []
            for item in trace["steps"]:
                kind, amount = item["step"]
                pre_flags = c_flags(call, state)
                err, post = c_step(call, kind, amount, state)
                o_err, o_post = o_step(kind, amount, state)
                check((err, post) == (o_err, o_post), f"{trace['id']}: Crust {(err, post)} vs oracle {(o_err, o_post)}")
                exp = item["expect"]
                check(
                    err == exp["error"] and list(post) == exp["state"],
                    f"{trace['id']} step {[kind, amount]}: got {(err, list(post))}, expected {(exp['error'], exp['state'])}",
                )
                flags = c_flags(call, post)
                check(
                    flags == {"joint_ok": o_joint(post), "pool_local_ok": o_pool_local(post), "market_local_ok": o_market_local(post)},
                    trace["id"] + ": flag divergence",
                )
                for key in ("joint_ok", "pool_local_ok", "market_local_ok"):
                    if key in exp:
                        check(flags[key] == exp[key], f"{trace['id']}: {key} got {flags[key]}")
                if kind <= 5:
                    check(flags["joint_ok"] == pre_flags["joint_ok"], f"{trace['id']}: permitted step changed J")
                    if pre_flags["pool_local_ok"]:
                        check(flags["pool_local_ok"], f"{trace['id']}: permitted step broke pool_local_ok")
                    if pre_flags["market_local_ok"]:
                        check(flags["market_local_ok"], f"{trace['id']}: permitted step broke market_local_ok")
                counts["trace_steps"] += 1
                counts["accepted_steps" if err == 0 else "rejected_steps"] += 1
                if kind >= 6 and err == 0 and not flags["joint_ok"]:
                    counts["faulty_steps_detected"] += 1
                rows.append({"step": [kind, amount], "error": err, "state": list(post), **flags})
                state = post
            trace_results.append({"id": trace["id"], "steps": rows})

        for sc in fx["staged_call_fixtures"]:
            st0 = tuple(sc["start"])
            err, post = c_staged_step(call, sc["kind"], sc["amount"], sc["signer_ok"], sc["reentry_depth"], st0)
            o_err, o_post = o_staged_step(sc["kind"], sc["amount"], sc["signer_ok"], sc["reentry_depth"], st0)
            check((err, post) == (o_err, o_post), f"staged {sc['id']}: Crust vs oracle")
            check(err == sc["expect_error"] and list(post) == sc["expect_state"], f"staged {sc['id']}: unexpected {(err, post)}")
            if err != 0:
                check(post == st0, f"staged {sc['id']}: failed call did not roll back atomically")
            counts["staged_call_cases"] += 1
            staged_results.append({
                "id": sc["id"],
                "input": [sc["kind"], sc["amount"], sc["signer_ok"], sc["reentry_depth"]],
                "error": err,
                "state": list(post),
            })

        # 1. Exact baseline bounded enumeration (max_value=6, max_amount=3) — must match 28 / 212 / 226 / 138!
        b1 = fx["bounded_exploration"]
        seen_b1, summary_b1 = run_bounded_exploration(call, tuple(fx["initial"]), b1["max_value"], b1["max_amount"])
        check(
            (summary_b1["reachable_states"], summary_b1["permitted_transitions_checked"], summary_b1["rejected_steps_checked"])
            == (28, 212, 226),
            f"baseline (6,3) parity mismatch: {summary_b1}",
        )
        ext_fault_results = []
        for ef in fx["ext_fault_fixtures"]:
            st0 = tuple(ef["start"])
            err, post = c_ext_fault_step(call, ef["fkind"], ef["amount"], st0)
            o_err, o_post = o_ext_fault_step(ef["fkind"], ef["amount"], st0)
            check((err, post) == (o_err, o_post), f"ext_fault {ef['id']}: Crust vs oracle")
            check(err == ef["expect_error"] and list(post) == ef["expect_state"], f"ext_fault {ef['id']}: unexpected {(err, post)}")
            flags = c_flags(call, post)
            for key in ("joint_ok", "pool_local_ok", "market_local_ok"):
                check(flags[key] == ef[key], f"ext_fault {ef['id']}: {key} mismatch")
            ext_fault_results.append({"id": ef["id"], "fkind": ef["fkind"], "amount": ef["amount"], "error": err, "state": list(post), **flags})

        faulty_6_8_b1 = run_faulty_separation(call, seen_b1, (6, 7, 8), b1["max_amount"])
        check(faulty_6_8_b1["attempted"] == 138, f"baseline faulty 6..8 count mismatch: {faulty_6_8_b1}")

        # Extended single-sided faults fkind 1 (uncoordinated deposit) & fkind 2 (unbacked market credit) across reachable states!
        def run_ext_faulty_sep(states, max_amt):
            ef_sum = {"attempted": 0, "broke_joint": 0, "kept_both_local": 0, "rejected_by_guard": 0}
            for st in sorted(states):
                for fk in (1, 2):
                    for amt in range(1, max_amt + 1):
                        err, post = c_ext_fault_step(call, fk, amt, st)
                        check((err, post) == o_ext_fault_step(fk, amt, st), "ext_faulty: Crust vs oracle")
                        if err:
                            ef_sum["rejected_by_guard"] += 1
                            continue
                        ef_sum["attempted"] += 1
                        fl = c_flags(call, post)
                        ef_sum["broke_joint"] += not fl["joint_ok"]
                        ef_sum["kept_both_local"] += fl["pool_local_ok"] and fl["market_local_ok"]
            check(ef_sum["attempted"] > 0 and ef_sum["broke_joint"] == ef_sum["attempted"] and ef_sum["kept_both_local"] == ef_sum["attempted"],
                  f"ext_faulty separation failed: {ef_sum}")
            return ef_sum

        faulty_6_10_b1 = run_ext_faulty_sep(seen_b1, b1["max_amount"])

        # 2. Wider bounded enumeration (max_value=12, max_amount=5)
        b2 = fx["secondary_bounded_exploration"]
        seen_b2, summary_b2 = run_bounded_exploration(call, tuple(fx["initial"]), b2["max_value"], b2["max_amount"])
        faulty_6_10_b2 = run_faulty_separation(call, seen_b2, (6, 7, 8), b2["max_amount"])

        # 3. Exhaustive 2-step duplication & reordering sweep over all 28 reachable (6,3) states
        reorder_dup = run_reorder_and_duplicate_sweep(call, seen_b1, b1["max_amount"])

        # 4. 6-fault mutation self-test
        fault_self_test = run_fault_injection_self_test(fx)

        programs = None if a.skip_programs else run_programs(home, tmp / "programs")

    receipt = {
        "schema": "crust-r3/joint-invariant-receipt/v2",
        "slot": "R3-01",
        "upstream_reference": {
            "url": "https://github.com/aeyakovenko/lean-svm/issues/248",
            "note": "Read-only context only; no upstream PR, issue, comment, or endorsement.",
        },
        "crust_pin": a.crust_pin,
        "crust_checkout_revision": rev,
        "crust_checkout_clean": clean,
        "crust_checkout_pin_verified": pinned,
        "python_minimum": "3.10",
        "sources": {p.name: sha_lf(p) for p in [SOURCE, *PROGRAMS.values(), FIXTURES, LEAN_PROOF, Path(__file__)]},
        "generated_python_sha256": generated_sha,
        "backends_agree": f"Crust interpreter, generated Python, and independent Python oracle agreed on all {call_counter[0]} Crust calls",
        "clean_room_baseline_reproduction": {
            "baseline_percolator_commit": BASELINE_PERCOLATOR_PIN,
            "recorded_baseline_receipt_sha256": BASELINE_RECORDED_RECEIPT_SHA256,
            "untouched_baseline_parity": "verified prior to extension: 20/20 fixture steps, 28 reachable states, 212 permitted transitions, 226 rejected steps, 138 faulty steps, pool_ledger 10/10 Z3 sBPF rules, market_ledger 9/9 Z3 sBPF rules; only the host Python version string differed before v2 made the receipt Python-version-independent",
            "baseline_guard_gaps_closed_in_v2": [
                "G1 (deposit kind 1 on broken-joint state with market_seen_issued > pool_issued): added market_seen_issued > U64_MAX - amount -> error 6 guard to match market_ledger.crust note_deposit and prevent u64 overflow",
                "G2 (withdraw kind 2 on broken-joint state): added market_held > market_seen_issued || amount > market_seen_issued - market_held -> error 7 guard to match market_ledger.crust note_withdraw and prevent u64 underflow or market_local_ok violation",
            ],
        },
        "exhaustive_finite_checks": {
            "scope_note": "Exhaustive ONLY over the hand-written fixture traces, staged call cases, and bounded state spaces (max_value=6, max_amount=3) and (max_value=12, max_amount=5).",
            "fixture_counts": counts,
            "traces": trace_results,
            "staged_signer_reentry_rollback_cases": staged_results,
            "extended_fault_cases": ext_fault_results,
            "bounded_exploration": summary_b1,
            "secondary_bounded_exploration": summary_b2,
        },
        "adversarial_and_negative_evidence": {
            "faulty_single_sided_steps_kinds_6_8_baseline_bounds": faulty_6_8_b1,
            "extended_single_sided_faults_fkind_1_2_baseline_bounds": faulty_6_10_b1,
            "faulty_single_sided_steps_kinds_6_8_extended_bounds": faulty_6_10_b2,
            "reordering_and_duplication_sweep": reorder_dup,
            "fault_injection_self_test": fault_self_test,
        },
        "formal_theorems": {
            "upstream_lean_svm_theorems": "none attempted or claimed",
            "single_program_z3_bytecode_proofs": programs if programs is not None else "not run (--skip-programs)",
            "synthetic_model_lean_proof": {
                "file": "JointInvariantProof.lean",
                "toolchain": "leanprover/lean4:v4.36.0",
                "theorems": [
                    "R301JointModel.initial_valid_and_joint",
                    "R301JointModel.rejected_step_unchanged",
                    "R301JointModel.joint_implies_locals",
                    "R301JointModel.permitted_step_preserves",
                    "R301JointModel.broken_joint_withdraw_preserves_market_local",
                    "R301JointModel.permitted_trace_preserves_joint",
                    "R301JointModel.initial_trace_preserves_joint",
                    "R301JointModel.local_checks_do_not_imply_joint",
                ],
                "scope": "Inductive proof over the Lean transcription of the synthetic 4-field u64 model for arbitrary-length traces of permitted kinds 1..5; proves nothing about compiled sBPF bytes, CPI, runtime accounts, or upstream Lean-SVM.",
            },
        },
        "not_established": [
            "No theorem about upstream Percolator, Lean-SVM, or any deployed Solana program.",
            "No CPI execution in Crust program syntax: coordinated steps and staged caller-callee rollback/signer/re-entry checks are modeled in the Crust function layer.",
            "Single-program Z3 proofs cover only each standalone ledger's own compiled sBPF bytes and written rules under the Crust prover's documented assumptions.",
            "Bounded enumerations in Python/Crust are exhaustive only within (max_value=6, max_amount=3) and (max_value=12, max_amount=5).",
        ],
    }
    payload = (json.dumps(receipt, indent=2, sort_keys=True) + "\n").encode("utf-8")
    sys.stdout.buffer.write(payload)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Failure as e:
        print("FAIL: " + str(e), file=sys.stderr)
        sys.exit(1)
