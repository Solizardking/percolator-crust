# SPDX-License-Identifier: Apache-2.0
"""Compile a fictional inventory program twice and compare static artifact size.
No funds, real protocol, VM execution, proof, network or transaction.
"""
import json
import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(ROOT))
from compiler.version import compiler_sha256

def run():
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        for mode in ("plain", "optimized"):
            dest = Path(tmp) / mode
            args = [sys.executable, str(ROOT / "crust"), "program",
                    str(HERE / "units.crust"), "--no-proof", "--out-dir", str(dest)]
            if mode == "optimized":
                args += ["--optimize"]
            subprocess.run(args, check=True, stdout=subprocess.DEVNULL)
            elf = dest / "unit_allocation.so"
            report = json.loads(subprocess.check_output([
                sys.executable, str(ROOT / "crust"), "cu-report",
                str(elf), "--json"
            ]))
            out[mode] = {"elf_bytes": len(elf.read_bytes()),
                         "elf_sha256": hashlib.sha256(elf.read_bytes()).hexdigest(),
                         "static_min": report["cu"]["min"],
                         "static_max": report["cu"]["max"],
                         "static_max_kind": report["cu"]["max_kind"],
                         "instructions": report["instruction_count"]}
    return {"schema": "crust/neutral-allocation-static/v1",
            "scope": "fictional inventory; compile-only static inspection",
            "compiler_sha256": compiler_sha256(),
            "source_sha256": hashlib.sha256((HERE / "units.crust").read_bytes()).hexdigest(),
            "builds": out, "runtime_replay": "not_run", "proof": "not_run",
            "rootbit_comparable": False, "actual_cu": "not_measured"}

if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True))
