# -*- coding: utf-8 -*-
"""test_short_interest_size_held.py -- /research/short-interest-fda publishes no figure that rests on a market-cap tier.

2026-12-24. The short-interest study split its 1,753 FDA decisions by market-cap tier: a table of days to cover by tier,
the share of each short-interest fifth that was large-cap or small+mid, and the correlation inside each tier (the
"Simpson's paradox" debunk). Those tiers were labels, not company sizes measured at each decision date, the same
problem that holds the run-up study's by-size figures (tests/test_size_figures_held.py). The page stays at its address
with a note and keeps the figures that do not use size (the fifths' n, median days to cover, median move and the pooled
rank correlation). This fails if any of these come back:

  1. the held note (data-size-held) is missing from the page;
  2. a tier row (Nano, Micro, Small, Mid, Large) in any table, a "% large-cap" or "% small+mid" column, or a
     "Within cap tier" table;
  3. a size claim: "market-cap artifact", "Simpson", "sorted by company size", "63% small- and mid-cap",
     "82% large-cap", a tier median ("6.7 days" or "6.8" next to a size word, "2.2 for large-caps"), a within-tier
     correlation ("-0.00 for micro"), "3x more" / "3x a large-cap" / "moves 3x", or "the relationship vanishes";
  4. the by-tier chart (short_interest_fda.png) on the site, or any page or schema pointing at it;
  5. the /research card's "market-cap artifact" line, the llms.txt "does not predict FDA outcomes" line, or the
     glossary's "We compute the tier as of the event date" (most study tiers were not computed that way).

When company sizes are re-measured and the red team re-derives a sample, the figures return in their own PR and this
test is changed with them. PLANT=1 plants a tier row on the page; the test must FAIL.

    python tests/test_short_interest_size_held.py
"""
import json
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, "pdufa_site_src")
PAGE = os.path.join(SITE, "research", "short-interest-fda", "index.html")
PLANT = os.environ.get("PLANT", "") == "1"

PAGE_BAD = [
    ("tier row", re.compile(r"<tr><td>(?:<b>)?(?:Nano|Micro|Small|Mid|Large)(?:</b>)?</td>")),
    ("size column", re.compile(r"<th>% (?:large-cap|small\+mid)</th>")),
    ("within-tier table", re.compile(r"Within cap tier")),
    ("size claim", re.compile(r"market-cap artifact|Simpson|sorted by <b>company size|sorted by company size|"
                              r"63% small- and mid-cap|82% large-cap|small-caps carried a median|"
                              r"2\.2 for large-caps|-0\.00 for micro|It is a size effect|"
                              r"\b[67]\.[0-9] ?d(?:ays)?\b.{0,80}(?:large-cap|small-|mid-cap)|"
                              r"3(?:&times;|\u00d7|x) (?:more|a large-cap)|move[sd]? (?:about )?3(?:&times;|\u00d7|x)|"
                              r"relationship (?:<b>)?vanishes", re.I | re.S)),
    ("by-tier chart", re.compile(r"short_interest_fda\.png")),
]


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def main():
    errs = []
    if not os.path.exists(PAGE):
        print("FAIL: /research/short-interest-fda is missing (the page keeps its address)")
        return 1
    h = read(PAGE)
    if PLANT:
        h = h.replace("</table>", "<tr><td>Large</td><td>827</td></tr></table>", 1)
    if "data-size-held" not in h:
        errs.append("the held note (data-size-held) is missing from the page")
    # the claims are also matched on the page's text with tags removed: "move <b>3&times;</b> more" is "move 3x more"
    text = re.sub(r"<[^>]+>", "", h)
    for name, rx in PAGE_BAD:
        m = rx.search(h) or (rx.search(text) if name == "size claim" else None)
        if m:
            errs.append(f"page shows a {name}: {m.group(0)[:80]!r}")
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', h, re.S):
        try:
            json.loads(m.group(1))
        except ValueError as e:
            errs.append(f"page schema does not parse: {e}")
    if os.path.exists(os.path.join(SITE, "research", "short_interest_fda.png")):
        errs.append("the by-tier chart research/short_interest_fda.png is still on the site")
    for dp, _, fns in os.walk(SITE):
        for fn in fns:
            if not fn.endswith((".html", ".xml", ".txt", ".json", ".mjs")):
                continue
            p = os.path.join(dp, fn)
            try:
                if "short_interest_fda.png" in read(p):
                    errs.append(f"{os.path.relpath(p, SITE)} points at the held by-tier chart")
            except (UnicodeDecodeError, OSError):
                pass
    r = read(os.path.join(SITE, "research", "index.html"))
    if "market-cap artifact" in r:
        errs.append("/research card still says the move gap is a market-cap artifact")
    if "why short interest does not predict FDA outcomes" in read(os.path.join(SITE, "llms.txt")):
        errs.append("llms.txt still carries the 'does not predict FDA outcomes' line")
    if "We compute the tier" in read(os.path.join(SITE, "glossary", "index.html")):
        errs.append("glossary still says every tier is computed as of the event date")
    if errs:
        print("FAIL: /research/short-interest-fda size figures are held")
        for e in errs:
            print("  -", e)
        return 1
    print("OK: /research/short-interest-fda shows no figure that rests on a market-cap tier")
    return 0


if __name__ == "__main__":
    sys.exit(main())
