#!/usr/bin/env python3
"""Build static community status cards from the cached public ledger snapshot.

usage: python3 scripts/build_community_cards.py [--check] [--ledger PATH]

Reads docs/ledger-public-snapshot.json (public fields only) and writes
docs/community-cards.json and docs/COMMUNITY-BOARD.md. With --check nothing is
written and the committed outputs are compared byte-for-byte.

With --ledger PATH, a freshly downloaded copy of Solizardking/Crust
bounties/ledger.json can be used instead; the snapshot file stays unchanged.

Offline, standard library only. Proposed slots (Draft PR Solizardking/Crust#758)
are listed separately and never labelled funded.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT = ROOT / "docs/ledger-public-snapshot.json"
CARDS = ROOT / "docs/community-cards.json"
BOARD = ROOT / "docs/COMMUNITY-BOARD.md"

TIERS = {
    "a": "(a) document/provenance check",
    "b": "(b) model theorem/kernel check",
    "c": "(c) compiler/model conformance over fictional fixtures",
    "d": "(d) independently reproduced evidence",
    "e": "(e) exact-bytecode refinement",
}

# Tier of the accepted evidence, from the ledger acceptance notes and the evidence index.
# Active or open slots have no accepted evidence yet.
# Conservative: a slot is tier (b) only when its ledger note records a kernel or
# machine-checked result. Hash/provenance-only acceptances stay at (a).
ACCEPTED_TIER = {
    "PL-02": "a",
    "PL-03": "a",
    "PL-04": "c",
    "PL-05": "a",
    "R17-01": "a",
    "R17-04": "c",
}

# Proposed only. Source: Draft PR https://github.com/Solizardking/Crust/pull/758 (not merged).
PROPOSED = [
    {"slot_id": "PL-06", "issue": 752, "title": "Reward quiet-epoch clearing-price floor and reserve-rate convergence bounds"},
    {"slot_id": "PL-07", "issue": 753, "title": "Core Cut Sides multi-step bystander contract and margin ceiling"},
    {"slot_id": "PL-08", "issue": 754, "title": "Pages state that calls with too few accounts are refused"},
    {"slot_id": "PL-09", "issue": 755, "title": "Core + LimitBook LimitBookWithCore maker bounds"},
    {"slot_id": "PL-10", "issue": 756, "title": "InsuranceModule deposit floor rounding defensive patch"},
    {"slot_id": "PL-11", "issue": 757, "title": "Core CreateMarket refuses rentTo == market (defensive patch)"},
]


def track(slot_id):
    return "Round 17" if slot_id.startswith("R17-") else "Percolator-Lean × Crust (round 6)"


def build(ledger_path):
    snap = json.loads(Path(ledger_path).read_text(encoding="utf-8"))
    src = snap["source"]
    cards = []
    for s in snap["slots"]:
        sid = s["slot_id"]
        status = s["status"]
        tier = ACCEPTED_TIER.get(sid) if status == "accepted" else None
        links = {"issue": s.get("issue_url")}
        if s.get("pr_url"):
            links["submission_pr"] = s["pr_url"]
        cards.append({
            "slot_id": sid,
            "track": track(sid),
            "title": s["title"],
            "status": status,
            "stage": s.get("stage"),
            "acceptance": "accepted (scoped)" if status == "accepted" else "not accepted",
            "accepted_at": s.get("accepted_at"),
            "funding": f"committed {s['reward_sol']:.2f} SOL, unpaid, not escrowed",
            "payment": "paid" if s.get("paid_at") else "not paid",
            "contributor_public_handle": s.get("contributor"),
            "reproducibility_tier": tier,
            "reproducibility_tier_label": TIERS[tier] if tier else "no accepted evidence yet",
            "links": links,
        })
    counts = {}
    for c in cards:
        counts[c["status"]] = counts.get(c["status"], 0) + 1
    proposed = [{
        "slot_id": p["slot_id"],
        "issue": f"https://github.com/Solizardking/Crust/issues/{p['issue']}",
        "title": p["title"],
        "label": "proposed in Draft PR #758, not merged, not funded",
        "funded": False,
    } for p in PROPOSED]
    out = {
        "schema": "percolator-crust/community-cards/v1",
        "last_updated": src["ledger_updated_at"],
        "source": src,
        "ledger_totals": snap["ledger_totals"],
        "pl_r17_counts": dict(sorted(counts.items())),
        "payout_channel": snap["payout_channel"],
        "cards": cards,
        "proposed_not_funded": proposed,
        "notes": [
            "Funding and payment are separate: committed rewards are unpaid and not escrowed.",
            "Accepted is not paid. Claims go only through the automated claim portal.",
            "Proposed slots are not funded until the proposal is merged and separately reviewed for scope.",
            "A reproducibility tier describes the accepted evidence only; one tier does not imply another.",
            "Independent research; not affiliated with or endorsed by Toly, Percolator or their maintainers; not an audit.",
        ],
    }
    return out


def render_md(data):
    src = data["source"]
    lines = [
        "# Community status board (static)",
        "",
        f"Last updated: ledger `updated_at` {data['last_updated']} at [`Solizardking/Crust` `bounties/ledger.json`]({src['url']}) commit `{src['commit']}` (SHA-256 `{src['sha256']}`). This is a dated cached snapshot, not a live value.",
        "",
        f"Canonical ledger totals: {data['ledger_totals']['slots']} slots, {data['ledger_totals']['accepted']} accepted, {data['ledger_totals']['active']} active, {data['ledger_totals']['open']} open, {data['ledger_totals']['committed_sol']:.2f} SOL committed, {data['ledger_totals']['paid']} paid.",
        "",
        "PL/R17 slots: " + ", ".join(f"{v} {k}" for k, v in data["pl_r17_counts"].items()) + ".",
        "",
        "Generated offline by `python3 scripts/build_community_cards.py`. Do not edit by hand.",
        "",
        "| Slot | Track | Status | Acceptance | Funding | Payment | Reproducibility tier | Links |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for c in data["cards"]:
        links = " · ".join(f"[{k.replace('_', ' ')}]({v})" for k, v in c["links"].items() if v)
        tier = c["reproducibility_tier_label"]
        lines.append(f"| {c['slot_id']} | {c['track']} | {c['status']} | {c['acceptance']} | {c['funding']} | {c['payment']} | {tier} | {links} |")
    lines += ["", "## Proposed, not funded", "", "These six slots exist only in Draft PR [#758](https://github.com/Solizardking/Crust/pull/758). They are not merged, not funded, and not open for activation.", "", "| Slot | Issue | Proposed title | Label |", "|---|---|---|---|"]
    for p in data["proposed_not_funded"]:
        lines.append(f"| {p['slot_id']} | [#{p['issue'].rsplit('/', 1)[1]}]({p['issue']}) | {p['title']} | {p['label']} |")
    lines += ["", "## Notes", ""] + [f"- {n}" for n in data["notes"]]
    lines += ["", f"Claim policy: {data['payout_channel']}.", ""]
    return "\n".join(lines)


def main(argv):
    ledger = SNAPSHOT
    if "--ledger" in argv:
        ledger = Path(argv[argv.index("--ledger") + 1])
    data = build(ledger)
    cards_text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    md_text = render_md(data)
    if "--check" in argv:
        ok = CARDS.exists() and BOARD.exists() and CARDS.read_text(encoding="utf-8") == cards_text and BOARD.read_text(encoding="utf-8") == md_text
        print("community cards are current" if ok else "community cards are out of date")
        return 0 if ok else 1
    CARDS.write_text(cards_text, encoding="utf-8", newline="\n")
    BOARD.write_text(md_text, encoding="utf-8", newline="\n")
    print("wrote docs/community-cards.json and docs/COMMUNITY-BOARD.md")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
