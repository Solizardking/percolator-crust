#!/usr/bin/env python3
"""Percolator x Crust demo: follow one vault withdrawal through the real Crust rules.

    python3 crust/demo.py                 the story, a broken rule, then all seven receipts
    python3 crust/demo.py --quick         skip the receipts
    python3 crust/demo.py --shares 4000 --value 40000 --later 25000

Needs Python 3.10+ and git. Uses no wallet, no network calls beyond one git clone, and no funds.
The first run downloads the pinned Crust compiler into .crust-demo/ (or pass --crust-home).
"""
import argparse
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from replay_op9 import MAX, PIN  # noqa: E402

CRUST = "https://github.com/Solizardking/Crust"
RULES = ("vault_op56.crust", "vault_op9.crust")
OWNED, TOTAL, START, DELAY = 10_000, 50_000, 100, 30
CAP_RULE = "if live <= exit_cap { live } else { exit_cap }"
TTY = sys.stdout.isatty() and "NO_COLOR" not in os.environ


def paint(code, text):
    return f"\033[{code}m{text}\033[0m" if TTY else text


def head(text):
    print("\n" + paint("1;35", text))


def row(label, value):
    print(f"  {label:<34} {value}")


def git(*args):
    return subprocess.run(["git", *map(str, args)], check=True, capture_output=True, text=True).stdout.strip()


def crust_checkout(given):
    if given:
        home = given.resolve()
    else:
        home = HERE.parent / ".crust-demo" / "Crust"
        if not (home / ".git").exists():
            print(f"Downloading Crust at {PIN[:7]} ...", flush=True)
            home.mkdir(parents=True, exist_ok=True)
            git("init", "-q", home)
            git("-C", home, "fetch", "-q", "--depth", "1", CRUST, PIN)
            git("-C", home, "checkout", "-q", "--detach", "FETCH_HEAD")
    if git("-C", home, "rev-parse", "HEAD") != PIN or git("-C", home, "status", "--porcelain"):
        sys.exit(f"{home} is not a clean Crust checkout at {PIN}")
    return home


def load(home, tmp, name, edit=None):
    """Compile a rule file, and run every call through both the interpreter and the compiled code."""
    path = HERE / name
    if edit:
        text = path.read_text(encoding="utf-8")
        assert text.count(edit[0]) == 1
        path = Path(tmp) / ("edited_" + name)
        path.write_text(text.replace(*edit), encoding="utf-8")
    out = Path(tmp) / (path.stem + ".py")
    subprocess.run([sys.executable, "-m", "compiler", "compile", str(path), "--target", "python", "--out", str(out)],
                   cwd=home, check=True, capture_output=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    from compiler import interp
    model, compiled = interp.load_module(path.read_text(encoding="utf-8")), {}
    exec(compile(out.read_bytes(), str(out), "exec"), compiled)

    def call(fn, *args):
        a, b = interp.call(model, fn, *args), compiled[fn](*args)
        if a != b:
            sys.exit(f"{fn}: the interpreter and the compiled code disagree")
        return a
    return call


def request(rules, shares, value):
    guard = rules("request_pre_nav_check", 5, 9, 9, True, True, 1, 1, 304, 1414288976, 1, 1, 1, 152, 1380734544,
                  1, 1, 1, 1, shares, OWNED, TOTAL, 0, START, DELAY)
    if guard:
        return None, rules("request_error", guard)
    return (rules("request_unlock", START, DELAY), rules("request_exit_cap", shares, value, TOTAL)), 0


def settle(rules, shares, value, unlock, slot, cap):
    guard = rules("settle_post_nav_check", shares, OWNED, TOTAL, value, unlock, slot, 0, 0)
    if guard:
        return None, rules("settle_post_nav_error", guard)
    return rules("settle_payout", shares, value, TOTAL, cap), 0


def amount(text):
    n = int(text.replace("_", "").replace(",", ""))
    if not 0 <= n <= MAX:
        raise argparse.ArgumentTypeError("must be a u64")
    return n


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--crust-home", type=Path, help="clean Crust checkout at the pinned revision")
    p.add_argument("--shares", type=amount, default=2_500, help=f"shares to withdraw, of {OWNED:,} owned (default 2500)")
    p.add_argument("--value", type=amount, default=40_000, help="vault value when you ask (default 40000)")
    p.add_argument("--later", type=amount, help="vault value when you are paid (default: show three outcomes)")
    p.add_argument("--quick", action="store_true", help="skip the seven receipts")
    a = p.parse_args()
    home = crust_checkout(a.crust_home)
    sys.path.insert(0, str(home))

    print(paint("1", "Percolator x Crust") + "  every number below comes from the .crust rule files")
    with TemporaryDirectory(prefix="percolator-crust-demo-") as tmp:
        ask, pay = (load(home, tmp, name) for name in RULES)

        head("1. Ask to withdraw")
        row("You own", f"{OWNED:,} of {TOTAL:,} vault shares")
        row("The vault is worth", f"{a.value:,}")
        queued, error = request(ask, a.shares, a.value)
        if not queued:
            row(f"Withdraw {a.shares:,} shares", paint("31", f"refused, error {error}"))
            print("\nTry between 1 and 10,000 shares.")
            return
        unlock, cap = queued
        row(f"Withdraw {a.shares:,} shares", paint("32", "accepted"))
        row("Most you can be paid", f"{cap:,}")
        row("Payable from", f"slot {unlock} (now {START})")

        head("2. Try to collect too early")
        _, error = settle(pay, a.shares, a.value, unlock, unlock - 1, cap)
        row(f"Settle at slot {unlock - 1}", paint("31", f"refused, error {error}"))

        head("3. Collect on time")
        endings = [("Value at payout", a.later)] if a.later is not None else [
            ("Value unchanged", a.value), ("Value up by half", min(a.value + a.value // 2, MAX)),
            ("Value down by half", a.value // 2)]
        for label, value in endings:
            paid, _ = settle(pay, a.shares, value, unlock, unlock, cap)
            fair = pay("live_payout", a.shares, value, TOTAL)
            why = "capped at the amount set in step 1" if fair > cap else "your share of the vault now"
            row(f"{label}: {value:,}", paint("32", f"paid {paid:,}") + f"  ({why})")

        head("4. Break a rule on purpose")
        broken = load(home, tmp, RULES[1], (CAP_RULE, "live"))
        value = min(max(a.value, 2) * 2, MAX)
        right, wrong = (settle(r, a.shares, value, unlock, unlock, cap)[0] for r in (pay, broken))
        row("Edit", "delete the payout cap in a temporary copy")
        row(f"Value doubles to {value:,}", f"real rule pays {right:,}, edited rule pays {wrong:,}")
        if right == wrong:
            row("Result", "same payout for these inputs, so this case can't catch it")
        else:
            row("Result", paint("32", "caught") + ": the edited rule no longer matches")

        if a.quick:
            print("\nSkipped the receipts. Run without --quick to check all seven.")
            return
        head("5. Check all seven receipts (a few seconds)")
        sys.stdout.flush()
        done = subprocess.run([sys.executable, str(HERE / "verify_op9_receipts.py"), "--crust-home", str(home),
                               "--out-dir", str(Path(tmp) / "receipts")], stderr=subprocess.DEVNULL)
        if done.returncode:
            sys.exit("A receipt did not match. Run crust/verify_op9_receipts.py to see why.")
    print("\nThis checks the rules, not a deployed program. See crust/REVIEWER-GUIDE.md for the limits.")


if __name__ == "__main__":
    main()
