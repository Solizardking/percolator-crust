"""Fellowship sections for the percolator.crust.trade page.

Used by site/build.py. Reads site/ledger-public-snapshot.json, a dated snapshot of
public fields from Solizardking/Crust bounties/ledger.json. No scripts, images or
outside requests, so the page keeps working under the live content policy.
"""
import json
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
SNAPSHOT = HERE / "ledger-public-snapshot.json"
CRUST = "https://github.com/Solizardking/Crust"

TIER_LABEL = {
    "a": "(a) document/provenance check",
    "c": "(c) compiler/model conformance over fictional fixtures",
}
# Conservative tier of the accepted evidence, from the ledger acceptance notes.
ACCEPTED_TIER = {"PL-02": "a", "PL-03": "a", "PL-04": "c", "PL-05": "a", "R17-01": "a", "R17-04": "c"}

PROPOSED = [
    ("PL-06", 752, "Reward quiet-epoch clearing-price floor and reserve-rate convergence bounds"),
    ("PL-07", 753, "Core Cut Sides multi-step bystander contract and margin ceiling"),
    ("PL-08", 754, "Pages state that calls with too few accounts are refused"),
    ("PL-09", 755, "Core + LimitBook LimitBookWithCore maker bounds"),
    ("PL-10", 756, "InsuranceModule deposit floor rounding defensive patch"),
    ("PL-11", 757, "Core CreateMarket refuses rentTo == market (defensive patch)"),
]

STYLE = """
.skip{position:absolute;left:-999px;top:0;background:var(--panel);padding:8px 12px;border:1px solid var(--green)}
.skip:focus{left:8px;z-index:9}
a:focus-visible,summary:focus-visible{outline:3px solid var(--green);outline-offset:3px}
nav.top{display:flex;gap:14px;flex-wrap:wrap;font-size:14px}nav.top a{color:var(--muted)}
.lab-title{font-size:clamp(42px,8vw,86px);line-height:1.03;letter-spacing:-.06em;margin:48px 0 18px}.lab-title span{background:linear-gradient(90deg,var(--purple),var(--green));background-clip:text;color:transparent}
.hero{margin-top:36px}.hero h1{margin:0 0 14px;font-size:clamp(36px,6.5vw,72px)}
.hero .eyebrow{color:#d9c2ff;font-weight:600;letter-spacing:.04em;text-transform:uppercase;font-size:13px}
.disclaimer{border-left:3px solid var(--green);padding:12px 16px;background:#0f1d1a;color:#dff7ec}
.src{font-size:13px;color:var(--muted);overflow-wrap:anywhere}.src code{overflow-wrap:anywhere}
.slotgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:12px;margin-top:16px}
.slot{background:#0f1420;border:1px solid var(--line);border-radius:12px;padding:14px}
.slot h3{margin:0 0 6px;font-size:17px}.slot p{font-size:14px;margin:4px 0}
.badge{display:inline-block;border-radius:999px;padding:2px 10px;font-size:12px;font-weight:600;border:1px solid}
.badge.accepted{color:#b9ffdf;border-color:#1f8f62;background:#0d2a1f}
.badge.active{color:#e5d1ff;border-color:#7a52c7;background:#1d1430}
.badge.proposed{color:#f2f5fb;border-color:#6b7280;background:#1b1f2a;border-style:dashed}
.summary{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-top:16px}
.join{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:12px;margin-top:14px}
.join a{display:block;text-decoration:none;border:1px solid var(--line);border-radius:12px;padding:14px;background:#101724}
.join a b{display:block;color:var(--green)}
ol.timeline{list-style:none;padding-left:0;border-left:2px solid #3a2a5c;margin-left:6px}
ol.timeline li{padding:0 0 14px 18px;position:relative;max-width:80ch}
ol.timeline li:before{content:"";position:absolute;left:-7px;top:8px;width:12px;height:12px;border-radius:50%;background:var(--purple)}
.tablewrap{overflow-x:auto}
@media(max-width:760px){.summary{grid-template-columns:1fr 1fr}}
"""


def load():
    return json.loads(SNAPSHOT.read_text(encoding="utf-8"))


def short_title(t):
    return t.split(": ", 1)[1] if ": " in t else t


def hero():
    return (
        '<div class="hero"><p class="eyebrow">Independent research fellowship</p>'
        '<h1 id="fellowship">Percolator × Crust <span>Research Fellowship</span></h1>'
        '<p class="lead">Reproducible, evidence-first research with pinned sources, scoped receipts and honest lists of what was not run.</p>'
        '<p class="disclaimer">Independent Crust research, inspired by Toly’s Percolator work and by the original Round 1 bounty earned by '
        '<a href="https://x.com/0rdlibrary">@0rdlibrary</a>. Not affiliated with or endorsed by Toly, Percolator, AnTT or their maintainers. '
        'Not an audit, not a trading site, and not a payout system.</p></div>'
    )


def slots_section():
    snap = load()
    src = snap["source"]
    slots = snap["slots"]
    acc = sum(1 for s in slots if s["status"] == "accepted")
    act = sum(1 for s in slots if s["status"] == "active")
    paid = sum(1 for s in slots if s.get("paid_at"))
    ledger_link = f'<a href="{src["url"]}">ledger at {src["commit"][:10]}</a>'
    cards = []
    for s in slots:
        sid = s["slot_id"]
        st = s["status"]
        tier = TIER_LABEL[ACCEPTED_TIER[sid]] if st == "accepted" and sid in ACCEPTED_TIER else "no accepted evidence yet"
        links = f'<a href="{escape(s["issue_url"])}">issue #{s["issue"]}</a>'
        if s.get("pr_url"):
            links += f' · <a href="{escape(s["pr_url"])}">submission</a>'
        cards.append(
            f'<article class="slot" aria-labelledby="slot-{sid}"><h3 id="slot-{sid}">{sid}</h3>'
            f'<p><span class="badge {escape(st)}">{escape(st)}</span></p>'
            f'<p>{escape(short_title(s["title"]))}</p>'
            f'<p>Funding: committed {s["reward_sol"]:.2f} SOL · Payment: {"paid" if s.get("paid_at") else "not paid"}</p>'
            f'<p>Evidence tier: {escape(tier)}</p><p>{links}</p></article>'
        )
    proposed = "".join(
        f'<article class="slot" aria-labelledby="slot-{sid}"><h3 id="slot-{sid}">{sid}</h3>'
        f'<p><span class="badge proposed">proposed, not funded</span></p><p>{escape(title)}</p>'
        f'<p><a href="{CRUST}/issues/{n}">issue #{n}</a></p></article>'
        for sid, n, title in PROPOSED
    )
    return (
        '<section id="slots" aria-labelledby="slots-h"><h2 id="slots-h">Fellowship research slots</h2>'
        f'<p class="src">Source: canonical {ledger_link}, SHA-256 <code>{src["sha256"]}</code>, ledger <code>updated_at</code> '
        f'<time datetime="{src["ledger_updated_at"]}">{src["ledger_updated_at"]}</time> (11:55 AM EST, Dec 26, 2026). Dated cached snapshot, not a live value.</p>'
        '<div class="summary" role="list" aria-label="PL and R17 slot counts">'
        f'<div class="card" role="listitem"><strong>{len(slots)}</strong><small>PL/R17 slots on the canonical ledger ({ledger_link})</small></div>'
        f'<div class="card" role="listitem"><strong>{acc}</strong><small>accepted, scoped ({ledger_link})</small></div>'
        f'<div class="card" role="listitem"><strong>{act}</strong><small>active ({ledger_link})</small></div>'
        f'<div class="card" role="listitem"><strong>{paid}</strong><small>paid ({ledger_link})</small></div>'
        '</div>'
        '<p>Funding and payment are separate. Every committed reward is unpaid and not escrowed; accepted is not paid.</p>'
        f'<div class="slotgrid">{"".join(cards)}</div>'
        '<h3>Proposed additional slots: not funded</h3>'
        f'<p>Six more slots, PL-06 to PL-11, are proposed only in Draft PR <a href="{CRUST}/pull/758">#758</a>, which is not merged. '
        'They are not funded and not open for activation, and their scope still needs separate review.</p>'
        f'<div class="slotgrid" aria-label="Proposed slots from Draft PR 758, not funded">{proposed}</div>'
        '</section>'
    )


def join_section():
    items = [
        ("https://github.com/Solizardking/percolator-crust", "percolator-crust", "Research repository"),
        ("https://github.com/Solizardking/Crust", "Solizardking/Crust", "Fellowship and compiler"),
        ("https://bounty.crust.trade", "bounty.crust.trade", "Public bounty board"),
        ("https://crust.trade/SKILL.md", "crust.trade/SKILL.md", "Onboarding guide"),
        ("https://crust.trade/mcp", "crust.trade/mcp", "Crust MCP (sign-in required)"),
    ]
    links = "".join(f'<a href="{u}"><b>{escape(n)}</b>{escape(d)}</a>' for u, n, d in items)
    return (
        '<section id="join" aria-labelledby="join-h"><h2 id="join-h">Join the Fellowship</h2>'
        '<p>Start with original, neutral teaching models, documentation review and independently reproducible receipts, using local fictional data. '
        'Pin source and tool versions, record limitations, and disclose AI assistance. Ask the maintainers for scope and wait for explicit activation before starting funded work; one active slot per contributor.</p>'
        f'<div class="join">{links}</div>'
        '<p class="note">Claim policy: claims go only through the automated claim form at <a href="https://crust.trade/claim">crust.trade/claim</a>; no payout DMs. '
        'There is no payment button here, and nothing on this page guarantees a reward. Check the published ledger for current terms.</p>'
        '</section>'
    )


def timeline_section():
    repo = "https://github.com/Solizardking/percolator-crust"
    rows = [
        ("Historical AnTT check",
         f'The <a href="{repo}/blob/802df0464d7c91a50570d89a3a3960da93547520/README.md">crust branch README</a> records 4,384 declarations across 163 modules admitted by the AnTT checker on 2026-12-22. Historical, version-scoped, author-reported; not a new measurement. Tier (b).',
         "AnTT re-check: not run here"),
        ("Historical CI",
         f'<a href="{repo}/actions/runs/51136815686">CI run 51136815686</a> is recorded as successful. Tier (a) provenance only.',
         "Re-run: not run"),
        ("Version-scoped Crust model receipts",
         f'The <a href="{repo}/tree/802df0464d7c91a50570d89a3a3960da93547520/crust">crust branch</a> keeps recorded offline Crust model receipts and the replay lane described below. Tier (c).',
         "Receipt replay: not re-run here"),
        ("R17-04 receipt reproducibility",
         f'<a href="{CRUST}/pull/720">#720</a>: accepted fictional fixture reproduction, 13/13 scoped rules, pinned 2,176-byte artifact. Tier (c).',
         "Runtime replay and Lean exact-ELF proof: not run"),
        ("R17-01 documentation acceptance",
         f'<a href="{CRUST}/pull/737">#737</a> at <code>92cbaa66</code>, reconciled by <a href="{CRUST}/pull/749">#749</a>: 19/19 content assertions, 3/3 submitted hashes, 5/5 pinned source document hashes. Documentation/provenance only. Tier (a).',
         "Build, runtime, proof and deployment: not run"),
    ]
    items = "".join(f'<li><b>{escape(t)}</b><p>{body}</p><p class="src">{escape(nr)}</p></li>' for t, body, nr in rows)
    return (
        '<section id="timeline" aria-labelledby="timeline-h"><h2 id="timeline-h">Evidence timeline</h2>'
        '<p>Evidence tiers: (a) document/provenance check, (b) model theorem/kernel check, (c) compiler/model conformance over fictional fixtures, '
        '(d) independently reproduced evidence, (e) exact-bytecode refinement. A result at one tier does not imply another. No tier (e) result is claimed.</p>'
        f'<ol class="timeline">{items}</ol>'
        '<p class="src">Original source and proof receipts are preserved unchanged in the repository.</p>'
        '</section>'
    )


def top():
    return (
        '<a class="skip" href="#slots">Skip to research slots</a>'
        '<nav class="top" aria-label="Fellowship sections"><a href="#slots">Research slots</a><a href="#join">Join the Fellowship</a>'
        '<a href="#timeline">Evidence timeline</a><a href="#lab">Research lab</a></nav>'
    )


def fellowship_block():
    return top() + hero() + slots_section() + join_section() + timeline_section()
