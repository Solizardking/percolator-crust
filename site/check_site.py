#!/usr/bin/env python3
"""Static checks for the percolator.crust.trade page refresh.

usage: python3 site/check_site.py [--links] [--baseline REV]

Offline checks: site/build.py output is current, no scripts or external assets,
one h1 with the fellowship title, required sections and links, slot counts match
the cached ledger snapshot, proposals are labelled not funded, funding and
payment are separate, and the previous page content is preserved apart from the
old h1 becoming an h2. With --links, external links are fetched (read-only GET).
Exit 0 if all checks pass.
"""
import json
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PAGE = HERE / "index.html"
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))


class P(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.links = []
        self.ids = []
        self.h1 = []
        self._h1 = False
        self.imgs = 0
        self.scripts = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.tags.append(tag)
        if "id" in a:
            self.ids.append(a["id"])
        if tag == "a" and "href" in a:
            self.links.append(a["href"])
        if tag == "h1":
            self._h1 = True
            self.h1.append("")
        if tag == "img":
            self.imgs += 1
        if tag == "script":
            self.scripts += 1
        if tag == "link":
            self.links.append(a.get("href", ""))

    def handle_endtag(self, tag):
        if tag == "h1":
            self._h1 = False

    def handle_data(self, data):
        if self._h1:
            self.h1[-1] += data


def main(argv):
    text = PAGE.read_text(encoding="utf-8")
    p = subprocess.run([sys.executable, str(HERE / "build.py"), "--check"], cwd=ROOT, capture_output=True, text=True)
    check("site/build.py --check", p.returncode == 0, p.stdout.strip() + p.stderr.strip())
    parser = P()
    parser.feed(text)
    check("no script tags", parser.scripts == 0)
    check("no img tags", parser.imgs == 0)
    check("lang attribute", '<html lang="en">' in text)
    check("viewport meta", 'name="viewport"' in text)
    check("one h1", len(parser.h1) == 1, str(parser.h1))
    check("h1 is fellowship title", parser.h1 and " ".join(parser.h1[0].split()) == "Percolator × Crust Research Fellowship")
    check("unique ids", len(parser.ids) == len(set(parser.ids)))
    for sid in ("slots", "join", "timeline", "lab"):
        check(f"section id {sid}", sid in parser.ids)
    check("skip link", 'class="skip"' in text)
    check("focus-visible style", ":focus-visible" in text)
    for needle in ("Not affiliated with or endorsed by Toly, Percolator", "@0rdlibrary", "crust.trade/claim", "no payout DMs"):
        check(f"text present: {needle}", needle in text)
    for url in ("https://github.com/Solizardking/percolator-crust", "https://github.com/Solizardking/Crust",
                "https://bounty.crust.trade", "https://crust.trade/SKILL.md", "https://crust.trade/mcp"):
        check(f"join link {url}", url in parser.links)
    check("no payment button or form", "<form" not in text and "<button" not in text)

    snap = json.loads((HERE / "ledger-public-snapshot.json").read_text(encoding="utf-8"))
    slots = snap["slots"]
    acc = sum(1 for s in slots if s["status"] == "accepted")
    act = sum(1 for s in slots if s["status"] == "active")
    check("snapshot has 10 PL/R17 slots", len(slots) == 10)
    check("snapshot counts 6 accepted / 4 active", acc == 6 and act == 4, f"{acc}/{act}")
    for s in slots:
        m = re.search(rf'<article class="slot" aria-labelledby="slot-{s["slot_id"]}">(.*?)</article>', text, re.S)
        ok = m is not None and f'badge {s["status"]}">{s["status"]}<' in m.group(1)
        check(f"card {s['slot_id']} status {s['status']}", ok)
    for i in range(6, 12):
        m = re.search(rf'<article class="slot" aria-labelledby="slot-PL-{i:02d}">(.*?)</article>', text, re.S)
        check(f"PL-{i:02d} labelled proposed, not funded", m is not None and "proposed, not funded" in m.group(1))
    check("proposals tied to unmerged Draft PR 758", "not merged" in text and "/pull/758" in text)
    check("no proposal shown as funded or open", not re.search(r'PL-(0[6-9]|1[01])</h3>\s*<p><span class="badge (accepted|active|open)', text))
    check("funding and payment shown separately", text.count("Funding: committed") == 10 and text.count("Payment: not paid") == 10)
    check("source revision shown", snap["source"]["commit"][:10] in text and snap["source"]["sha256"] in text)
    check("last refresh shown", snap["source"]["ledger_updated_at"] in text)

    baseline = argv[argv.index("--baseline") + 1] if "--baseline" in argv else "origin/crust"
    old = subprocess.run(["git", "show", f"{baseline}:site/index.html"], cwd=ROOT, capture_output=True, text=True)
    if old.returncode == 0:
        o = old.stdout
        old_tail = o[o.index("<header>"):]
        new_tail = text[text.index('<header id="lab">'):].replace('<header id="lab">', "<header>", 1)
        new_tail = new_tail.replace('<h2 class="lab-title">', "<h1>", 1).replace('</h2>\n<p class="lead">', "</h1>\n<p class=\"lead\">", 1)
        check("previous page content preserved", old_tail == new_tail)
        old_style = o[o.index("<style>") + 7:o.index("</style>")]
        check("previous styles preserved", old_style in text)
        old_links = set(re.findall(r'href="([^"]+)"', o))
        check("previous links preserved", old_links <= set(parser.links), str(sorted(old_links - set(parser.links))))
    else:
        check("baseline available", False, baseline)

    if "--links" in argv:
        import urllib.request
        import urllib.error
        for url in sorted({l for l in parser.links if l.startswith("http")}):
            req = urllib.request.Request(url, method="GET", headers={"User-Agent": "crust-site-check"})
            try:
                with urllib.request.urlopen(req, timeout=20) as r:
                    code = r.status
            except urllib.error.HTTPError as e:
                code = e.code
            except Exception as e:  # network error
                code = str(e)
            expected_auth = url == "https://crust.trade/mcp" and code == 401
            check(f"link {url}", code == 200 or expected_auth, f"HTTP {code}" + (" (auth required, expected)" if expected_auth else ""))

    failed = [r for r in results if not r[1]]
    for name, ok, detail in results:
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f" ({detail})" if detail else ""))
    print(f"{len(results) - len(failed)}/{len(results)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
