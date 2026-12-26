#!/usr/bin/env bash
# One-command offline reproduction of the Crust Evidence Passport neutral fixture.
#
#   CRUST_SRC=/path/to/Solizardking/Crust PYTHON=/path/to/python-with-z3-and-solders \
#     bash evidence-passport/verify_all.sh [OUT_DIR]
#
# Local only: no network, keys, deployment or installs. Runs the pipeline twice in
# separate temporary directories, diffs the canonical passports, verifies the
# passport offline (including re-proving the saved Z3 receipt) and runs unit tests.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/.." && pwd)"
CRUST_SRC="${CRUST_SRC:-}"
PYTHON="${PYTHON:-python3}"
OUT="${1:-$HERE/out}"
FX="$HERE/fixtures/unit_conservation"

if [ -z "$CRUST_SRC" ] || [ ! -f "$CRUST_SRC/crustcli/main.py" ]; then
  echo "Set CRUST_SRC to a local checkout of https://github.com/Solizardking/Crust" >&2
  exit 2
fi
"$PYTHON" -c "import z3, solders, solders.litesvm" || { echo "PYTHON needs z3-solver and solders (with LiteSVM)" >&2; exit 2; }

rm -rf "$OUT"
mkdir -p "$OUT"
RUN1="$(mktemp -d)"
RUN2="$(mktemp -d)"
trap 'rm -rf "$RUN1" "$RUN2"' EXIT

run_once() {
  local dir="$1"
  cp "$FX/unit_conservation.crust" "$FX/replay_litesvm.py" "$HERE/schema.v1.json" "$dir/"
  local t0 t1 t2 t3
  t0=$(date +%s.%N)
  (cd "$CRUST_SRC" && "$PYTHON" -m crustcli program "$dir/unit_conservation.crust" --out-dir "$dir" --no-proof) > "$dir/compile.log" 2>&1
  t1=$(date +%s.%N)
  (cd "$CRUST_SRC" && "$PYTHON" -m crustcli program "$dir/unit_conservation.crust" --out-dir "$dir") > "$dir/prove.log" 2>&1
  t2=$(date +%s.%N)
  (cd "$CRUST_SRC" && "$PYTHON" -m crustcli program "$dir/unit_conservation.crust" --receipt "$dir/unit_conservation.proof.json") > "$dir/receipt-recheck.txt" 2>&1
  "$PYTHON" "$FX/replay_litesvm.py" --crust-src "$CRUST_SRC" --build "$dir" --out "$dir/replay.json" > "$dir/replay.log" 2>&1
  t3=$(date +%s.%N)
  "$PYTHON" "$HERE/make_capsule.py" --crust-src "$CRUST_SRC" --bundle "$dir" \
    --compile-seconds "$("$PYTHON" -c "print(round($t1-$t0, 3))")" \
    --prove-seconds "$("$PYTHON" -c "print(round($t2-$t1, 3))")" \
    --replay-seconds "$("$PYTHON" -c "print(round($t3-$t2, 3))")"
  "$PYTHON" "$HERE/passport.py" build --bundle "$dir" --repo "$REPO" --crust-src "$CRUST_SRC"
}

echo "== run 1 ($RUN1)"
run_once "$RUN1"
echo "== run 2 ($RUN2)"
run_once "$RUN2"

echo "== proof receipt diff"
"$PYTHON" "$HERE/diff_passports.py" "$RUN1/passport.json" "$RUN2/passport.json" --json "$OUT/passport-diff.json"
for f in unit_conservation.crust unit_conservation.so unit_conservation.idl.json replay.json; do
  cmp -s "$RUN1/$f" "$RUN2/$f" && echo "IDENTICAL: $f" || { echo "DIFFERENT: $f"; exit 1; }
done

echo "== offline verify (with Z3 receipt re-proof)"
"$PYTHON" "$HERE/passport.py" verify "$RUN1/passport.json" --crust-src "$CRUST_SRC"

mkdir -p "$OUT/run1" "$OUT/run2"
cp -r "$RUN1/." "$OUT/run1/"
cp -r "$RUN2/." "$OUT/run2/"

echo "== reviewer pack"
"$PYTHON" "$HERE/passport.py" pack "$RUN1/passport.json" --out "$OUT/REVIEWER_PACK.md"

echo "== unit tests"
"$PYTHON" -m unittest discover -s "$HERE/tests" -v 2>&1 | tail -n 4

echo "== tamper negative controls"
mkdir -p "$OUT/tamper"
cp -r "$RUN1/." "$OUT/tamper/"
"$PYTHON" -c "import sys; p=sys.argv[1]; b=bytearray(open(p,'rb').read()); b[300]^=0xff; open(p,'wb').write(bytes(b))" "$OUT/tamper/unit_conservation.so"
if "$PYTHON" "$HERE/passport.py" verify "$OUT/tamper/passport.json" > "$OUT/tamper-elf.log" 2>&1; then
  echo "FAIL: tampered ELF passed verification"; exit 1
else
  echo "PASS: tampered ELF rejected by passport verify"
fi
cp "$RUN2/passport.json" "$OUT/run2-passport-original.json"
"$PYTHON" - "$RUN2/passport.json" <<'PY'
import json, sys
p = json.load(open(sys.argv[1]))
p["checks"]["lean_4_36_0_exact_elf_proof"]["status"] = "passed"
json.dump(p, open(sys.argv[1], "w"), sort_keys=True)
PY
if "$PYTHON" "$HERE/diff_passports.py" "$RUN1/passport.json" "$RUN2/passport.json" > "$OUT/tamper-claim.log" 2>&1; then
  echo "FAIL: changed not_run status was not flagged"; exit 1
else
  echo "PASS: changed not_run status flagged by diff"; grep '^  ' "$OUT/tamper-claim.log" || true
fi
mv "$OUT/run2-passport-original.json" "$RUN2/passport.json"

echo "== summary"
tail -n 2 "$OUT/run1/prove.log"
cat "$OUT/run1/replay.log"
"$PYTHON" - "$OUT" <<'PY'
import hashlib, sys
from pathlib import Path
out = Path(sys.argv[1])
for rel in ["run1/unit_conservation.crust", "run1/unit_conservation.so", "run1/unit_conservation.idl.json",
            "run1/unit_conservation.proof.json", "run1/replay.json", "run1/benchmark-capsule.json",
            "run1/passport.json", "REVIEWER_PACK.md", "passport-diff.json"]:
    b = (out / rel).read_bytes()
    print(f"{hashlib.sha256(b).hexdigest()}  {len(b):>7}  {rel}")
PY
echo "verify_all: done"
