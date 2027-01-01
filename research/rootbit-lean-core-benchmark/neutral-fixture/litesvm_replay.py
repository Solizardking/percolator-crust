# SPDX-License-Identifier: Apache-2.0
"""Independent LiteSVM replay of the neutral fixture (PR #42).

Executes both compiled ELFs (plain + optimized) under solders' bundled
LiteSVM against an independent integer oracle written directly from
units.crust semantics. Prints a JSON receipt to stdout.

Usage: litesvm_replay.py <plain.so> <optimized.so>
Requires: solders 0.29.0 (bundles LiteSVM), Python >= 3.10.
"""
import hashlib
import json
import struct
import sys

from solders.account import Account
from solders.instruction import AccountMeta, Instruction
from solders.keypair import Keypair
from solders.litesvm import LiteSVM
from solders.pubkey import Pubkey
from solders.transaction import Transaction
from solders.transaction_metadata import TransactionMetadata

U64 = 1 << 64


def disc(text):
    return hashlib.sha256(text.encode()).digest()[:8]


ACCT_DISC = disc("account:Inventory")
IX_DISC = {"allocate": disc("global:allocate"), "release": disc("global:release")}


def acct_data(capacity, allocated):
    return ACCT_DISC + struct.pack("<QQ", capacity, allocated)


def read_state(data):
    if len(data) != 24 or bytes(data[:8]) != ACCT_DISC:
        return None
    return struct.unpack("<QQ", bytes(data[8:24]))


def oracle(op, capacity, allocated, units):
    """(success, new_allocated) straight from units.crust requires/ensures."""
    if allocated > capacity:  # first require in both instructions + invariant
        return False, allocated
    if units == 0:
        return False, allocated
    if op == "allocate":
        if units > capacity - allocated:
            return False, allocated
        return True, allocated + units
    else:  # release
        if units > allocated:
            return False, allocated
        return True, allocated - units


# (op, capacity, allocated, units, label)
CASES = [
    ("allocate", 10, 3, 7, "allocate exact remainder"),
    ("allocate", 10, 3, 4, "allocate partial"),
    ("allocate", 10, 3, 8, "allocate over remainder -> reject"),
    ("allocate", 10, 3, 0, "allocate zero -> reject"),
    ("allocate", 10, 10, 1, "allocate when full -> reject"),
    ("allocate", 0, 0, 1, "allocate into zero capacity -> reject"),
    ("allocate", 0, 0, 0, "allocate zero into zero capacity -> reject"),
    ("allocate", 5, 9, 1, "invariant-broken state (allocated>capacity) -> reject"),
    ("allocate", 100, 0, 100, "allocate entire capacity"),
    ("allocate", 100, 0, 101, "allocate capacity+1 -> reject"),
    ("allocate", U64 - 1, U64 - 2, 1, "allocate near u64 max"),
    ("allocate", U64 - 1, U64 - 2, 2, "allocate past u64-max capacity -> reject"),
    ("allocate", U64 - 1, 0, U64 - 1, "allocate full u64-max capacity"),
    ("release", 10, 7, 7, "release all allocated"),
    ("release", 10, 7, 3, "release partial"),
    ("release", 10, 7, 8, "release more than allocated -> reject"),
    ("release", 10, 7, 0, "release zero -> reject"),
    ("release", 10, 0, 1, "release from empty -> reject"),
    ("release", 5, 9, 1, "invariant-broken state release -> reject"),
    ("release", U64 - 1, U64 - 1, U64 - 1, "release full u64-max allocation"),
]

# Negative controls: malformed inputs must fail and leave state untouched.
NEGATIVE = [
    ("allocate", 10, 3, 1, b"\x00" * 8, "wrong instruction discriminator"),
    ("allocate", 10, 3, 1, None, "truncated instruction data (tag only, no arg)"),
]


def run_build(name, elf):
    vm = LiteSVM()
    pid = Pubkey.new_unique()
    vm.add_program(pid, elf)
    payer = Keypair()
    vm.airdrop(payer.pubkey(), 10 ** 9)
    acct = Pubkey.new_unique()
    lamports = vm.minimum_balance_for_rent_exemption(24)

    results = []
    mismatches = []

    def send(op, capacity, allocated, units, raw_ix=None):
        vm.set_account(acct, Account(lamports, acct_data(capacity, allocated), pid))
        data = raw_ix if raw_ix is not None else IX_DISC[op] + struct.pack("<Q", units)
        ix = Instruction(pid, data, [AccountMeta(acct, False, True)])
        vm.expire_blockhash()
        tx = Transaction.new_signed_with_payer([ix], payer.pubkey(), [payer], vm.latest_blockhash())
        res = vm.send_transaction(tx)
        after = vm.get_account(acct)
        after_state = read_state(after.data) if after is not None else None
        if isinstance(res, TransactionMetadata):
            return True, res.compute_units_consumed(), after_state
        return False, None, after_state

    for op, cap, alloc, units, label in CASES:
        want_ok, want_alloc = oracle(op, cap, alloc, units)
        ok, cu, after = send(op, cap, alloc, units)
        after_alloc = after[1] if after else None
        after_cap = after[0] if after else None
        good = (ok == want_ok) and (after_alloc == want_alloc) and (after_cap == cap)
        row = {"case": label, "op": op, "capacity": cap, "allocated": alloc,
               "units": units, "success": ok, "cu": cu,
               "allocated_after": after_alloc, "parity": good}
        results.append(row)
        if not good:
            mismatches.append(row)

    for op, cap, alloc, units, raw, label in NEGATIVE:
        data = raw if raw is not None else IX_DISC[op]
        ok, cu, after = send(op, cap, alloc, units, raw_ix=data)
        good = (not ok) and (after == (cap, alloc))
        row = {"case": label, "op": op, "capacity": cap, "allocated": alloc,
               "units": units, "success": ok, "cu": cu,
               "allocated_after": after[1] if after else None, "parity": good}
        results.append(row)
        if not good:
            mismatches.append(row)

    cus = [r["cu"] for r in results if r["success"] and r["cu"] is not None]
    return {
        "build": name,
        "elf_bytes": len(elf),
        "elf_sha256": hashlib.sha256(elf).hexdigest(),
        "cases_run": len(results),
        "mismatches": len(mismatches),
        "mismatch_detail": mismatches,
        "cu_success_min": min(cus) if cus else None,
        "cu_success_max": max(cus) if cus else None,
        "cases": results,
    }


def main():
    plain = open(sys.argv[1], "rb").read()
    optimized = open(sys.argv[2], "rb").read()
    out = {"runner": "litesvm (solders 0.29.0 bundled)",
           "builds": [run_build("plain", plain), run_build("optimized", optimized)]}
    print(json.dumps(out, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
