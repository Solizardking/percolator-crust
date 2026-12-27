# SPDX-License-Identifier: Apache-2.0
"""Independent Z3 encoding of the properties stated in units.crust (PR #42).

The require/ensure semantics of `allocate` and `release` are encoded over
64-bit bit-vectors exactly as written in the source. Each property below is
checked by asking Z3 for a counterexample: UNSAT means the property holds
for every input in the model; SAT prints the counterexample.

This is a model-level check of the source semantics, not a proof about the
compiled ELF bytes.
"""
import json

import z3

z3.set_param("timeout", 60000)

cap = z3.BitVec("capacity", 64)
alloc = z3.BitVec("allocated", 64)
units = z3.BitVec("units", 64)
new_alloc = z3.BitVec("allocated_after", 64)


def alloc_requires():
    return z3.And(z3.ULE(alloc, cap), z3.UGT(units, 0), z3.ULE(units, cap - alloc))


def alloc_semantics():
    # A successful allocate: requires hold, post-state per the ensures,
    # capacity unchanged.
    return z3.And(alloc_requires(), new_alloc == alloc + units)


def release_requires():
    return z3.And(z3.ULE(alloc, cap), z3.UGT(units, 0), z3.ULE(units, alloc))


def release_semantics():
    return z3.And(release_requires(), new_alloc == alloc - units)


def check(name, formula):
    """formula is the NEGATION of the property (plus semantics). UNSAT = holds."""
    s = z3.Solver()
    s.add(formula)
    r = s.check()
    row = {"property": name, "result": "holds" if r == z3.unsat else
           ("counterexample" if r == z3.sat else "unknown")}
    if r == z3.sat:
        m = s.model()
        row["counterexample"] = {str(d): int(str(m[d])) for d in m.decls()}
    return row


PROPERTIES = [
    ("allocate ensure: allocated' = allocated + units, capacity unchanged",
     z3.And(alloc_semantics(), new_alloc != alloc + units)),
    ("allocate preserves invariant: allocated' <= capacity",
     z3.And(alloc_semantics(), z3.UGT(new_alloc, cap))),
    ("allocate cannot succeed with units = 0",
     z3.And(alloc_requires(), units == 0)),
    ("allocate cannot succeed with units > capacity - allocated (allocated <= capacity)",
     z3.And(z3.ULE(alloc, cap), z3.UGT(units, 0), z3.UGT(units, cap - alloc),
            alloc_requires())),
    ("allocate cannot succeed from a state with allocated > capacity",
     z3.And(z3.UGT(alloc, cap), alloc_requires())),
    ("allocate success never wraps: allocated' > allocated",
     z3.And(alloc_semantics(), z3.ULE(new_alloc, alloc))),
    ("release ensure: allocated' = allocated - units, capacity unchanged",
     z3.And(release_semantics(), new_alloc != alloc - units)),
    ("release preserves invariant: allocated' <= capacity",
     z3.And(release_semantics(), z3.UGT(new_alloc, cap))),
    ("release cannot succeed with units = 0",
     z3.And(release_requires(), units == 0)),
    ("release cannot succeed with units > allocated",
     z3.And(z3.ULE(alloc, cap), z3.UGT(units, alloc), release_requires())),
    ("release cannot succeed from a state with allocated > capacity",
     z3.And(z3.UGT(alloc, cap), release_requires())),
    ("release success never wraps: allocated' < allocated",
     z3.And(release_semantics(), z3.UGE(new_alloc, alloc))),
]


def roundtrip():
    """allocate(units) then release(units) returns to the original allocated."""
    mid = z3.BitVec("allocated_mid", 64)
    final = z3.BitVec("allocated_final", 64)
    u2 = z3.BitVec("units2", 64)
    s = z3.Solver()
    s.add(z3.ULE(alloc, cap), z3.UGT(units, 0), z3.ULE(units, cap - alloc))
    s.add(mid == alloc + units)
    # release of the same units from the mid state
    s.add(z3.ULE(mid, cap), z3.UGT(units, 0), z3.ULE(units, mid))
    s.add(final == mid - units)
    s.add(final != alloc)
    r = s.check()
    return {"property": "round-trip: allocate then release of the same units restores allocated",
            "result": "holds" if r == z3.unsat else ("counterexample" if r == z3.sat else "unknown")}


def main():
    rows = [check(name, f) for name, f in PROPERTIES]
    rows.append(roundtrip())
    print(json.dumps({"z3_version": z3.get_version_string(),
                      "scope": "model-level encoding of units.crust require/ensure semantics",
                      "properties": rows,
                      "holds": sum(1 for r in rows if r["result"] == "holds"),
                      "total": len(rows)}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
