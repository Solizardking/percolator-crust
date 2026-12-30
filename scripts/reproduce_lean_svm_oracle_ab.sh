#!/usr/bin/env bash
# Reproducible A/B script: Percolator Lean a6c7e9d1 with pinned lean-svm 8393f43f (A1)
# vs candidate lean-svm 25f0dc1e (A2) on Lean 4.36.0. Respects the 150 GiB guard.
set -euo pipefail
WORK="${1:-/tmp/percolator-lean-ab}"
PERC_REV="a6c7e9d12f5b183a3a4e83139a90475af8ca1416"
BASE_REV="8393f43f591e5caf7a0b4e68725d0d231bc7bc44"
CAND_REV="25f0dc1e6e7f8f059c9b9ca5dca19f829c95ef0a"
mkdir -p "$WORK"

run_pin() {
  local label="$1" rev="$2" dir="$WORK/$1"
  if [ ! -d "$dir/.git" ]; then
    git clone --no-checkout https://github.com/aeyakovenko/percolator-lean.git "$dir"
  fi
  git -C "$dir" checkout --detach "$PERC_REV"
  if [ "$rev" != "$BASE_REV" ]; then
    sed -i "s/$BASE_REV/$rev/g" "$dir/lakefile.toml" "$dir/lake-manifest.json"
  fi
  (cd "$dir" && lake update --keep-toolchain || true)
  test "$(git -C "$dir/.lake/packages/lean-svm" rev-parse HEAD)" = "$rev"
  (cd "$dir/.lake/packages/lean-svm" && lake build lean-svm)
  (cd "$dir" && lake build Percolator.OracleAdapter Percolator.EwmaOracle)
  local bin="$dir/.lake/packages/lean-svm/.lake/build/bin/lean-svm"
  export LEAN_PATH="$dir/.lake/packages/lean-svm/.lake/build/lib/lean:$dir/.lake/build/lib/lean"
  mkdir -p "$WORK/out/$label"
  "$bin" build Percolator.OracleAdapter Percolator.Oracle.Adapter.dispatch -o "$WORK/out/$label/oracle_adapter.so" --certify
  "$bin" build Percolator.EwmaOracle Percolator.EwmaOracle.dispatch -o "$WORK/out/$label/ewma_oracle.so" --certify
  sha256sum "$WORK/out/$label/"*.so
  if "$bin" build Percolator.OracleAdapter Percolator.Oracle.Adapter.dispatch -o "$WORK/out/$label/neg.so" --require-read-bounds 2>/dev/null; then
    echo "ERROR: --require-read-bounds unexpectedly passed" >&2; exit 1
  else
    echo "$label negative control (--require-read-bounds): REFUSED as expected"
  fi
}

run_pin baseline "$BASE_REV"
run_pin candidate "$CAND_REV"
cmp -s "$WORK/out/baseline/oracle_adapter.so" "$WORK/out/candidate/oracle_adapter.so" && echo "oracle_adapter.so: BYTE-IDENTICAL"
cmp -s "$WORK/out/baseline/ewma_oracle.so" "$WORK/out/candidate/ewma_oracle.so" && echo "ewma_oracle.so: BYTE-IDENTICAL"
avail_gb=$(awk '/^MemAvailable:/ { print int($2 / 1048576) }' /proc/meminfo)
if [ "$avail_gb" -lt 150 ]; then
  echo "Full scripts/certify-programs.sh NOT RUN: MemAvailable=${avail_gb} GiB < MIN_GB=150 guard (guard respected)."
fi
