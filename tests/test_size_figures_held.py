# -*- coding: utf-8 -*-
"""test_size_figures_held.py -- while _size_hold.json holds them, no figure that rests on an unmeasured market-cap tier
is published anywhere.

2026-12-24. When the hold began, only 64 of the run-up study's 1,165 tiers rested on a market cap measured at the
decision date; 953 were size labels copied from an older file (Amneal labeled Micro while worth $2-4B, argenx Mid while
worth $18-35B) and 148 had no market cap on record (80 / 939 / 146 once Amneal's rows were measured). hold_size_figures.py takes every by-size figure down after the builders run. This fails, while
the hold is on, if any indexable page (or the API dataset) still shows:

  1. a home cohort chip (<span class="coh">) or the home "Cohort: the median decision-day stock move" note;
  2. a "Cohort decision-day move (history)" line, or the "Cohort move is the historical median ..." note;
  3. a "<tier>-cap names had a median decision-day move" / "-cap decisions in our ... run-up study" sentence, the
     "What typically happens to a <tier>-cap stock" FAQ (card or FAQPage schema), or a cohort histogram;
  4. a by-size table or chart: /learn's "Decision-day move by company size (history)", /runup-by-year's "Run-up by
     market-cap tier" or "Decision-day move by market-cap tier", the market-cap study's charts, its "falls cleanly with
     size" / "N x more" claims or Dataset schema, a "N% for nano-caps" sentence, or a tier count on /research;
  5. a market-cap tier on a decision page whose study row has no market cap measured at the decision date (it must
     read "Being re-measured"), or a measured row's page showing another tier than the measured one;
  6. a figure in the market-cap study's title, description or heading;
  7. a number in the dataset's cohort fields (cohort_move_median_pct, _p25_pct, _p75_pct, cohort_n).

With the hold off it checks nothing and passes. PLANT=1 plants a cohort chip on the home page; the test must FAIL.

    python tests/test_size_figures_held.py
"""
import glob
import io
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
sys.path.insert(0, HERE)
import hold_size_figures as H  # noqa: E402

PLANT = os.environ.get("PLANT", "") == "1"

ANY_PAGE = [
    ("home cohort chip", re.compile(r'<span class="coh"[\s>]')),
    ("home cohort note", re.compile(r"Cohort: the median decision-day stock move")),
    ("cohort decision-day line", re.compile(r"Cohort decision-day move \(history\)")),
    ("cohort note", re.compile(r"Cohort move is the historical median absolute decision-day move")),
    ("tier median sentence", re.compile(r"-cap names had a median decision-day move")),
    ("tier decisions sentence", re.compile(r"\d[\d,]* (?:nano|micro|small|mid|large)-cap decisions in our")),
    ("tier FAQ", re.compile(r"What typically happens to an? \w+-cap stock into a PDUFA date")),
    ("cohort histogram", re.compile(r'class="coh-dist-v1"')),
    ("by-size table (/learn)", re.compile(r"Decision-day move by company size \(history\)")),
    ("by-size table (/runup-by-year)", re.compile(r"<h2>(?:Run-up|Decision-day move) by market-cap tier</h2>")),
    ("by-size chart", re.compile(r'aria-label="(?:Median decision reaction \(absolute\)|Median T-120 run-up into the date|'
                                 r'Median run-up from T-120 to T-1) by market-cap tier')),
    ("by-size claim", re.compile(r"falls cleanly with size|swings about \d+&times; more than a large-cap|"
                                 r"median decision-day move scales with size|Smaller companies move far more")),
    ("nano-cap figure", re.compile(r"\d+(?:\.\d)?% for nano-caps")),
    ("pointer to held cohort figures", re.compile(r"cohort figures on the (?:<a [^>]*>)?run-up study(?:</a>)? are the larger statistical base")),
    ("market-cap study Dataset", re.compile(r"<!--CAPDS:BEGIN-->")),
    ("research tier count", re.compile(r"run-up by market cap \([\d,]+ decisions\)|[\d,]+ FDA decisions \(20\d\d-20\d\d\) "
                                       r"with pre-decision stock run-up by market-cap cohort")),
]
TIER_KV = re.compile(r"<span>Market-cap tier</span><b>([^<]*)</b>")


def check(rel, doc, meas, bad):
    for name, rx in ANY_PAGE:
        m = rx.search(doc)
        if m:
            bad.append(f"/{rel}: {name} still shown ({doc[max(0, m.start() - 30):m.end() + 30]!r})")
    if rel.startswith("fda-decision/"):
        slug = rel.split("/")[1]
        m = re.match(r"(.+)-(\d{4}-\d{2}-\d{2})$", slug)
        want = meas.get((m.group(1).upper(), m.group(2))) if m else None
        for t in TIER_KV.findall(doc):
            if want and t != want:
                bad.append(f"/{rel}: tier '{t}', the study measured {want} at the decision date")
            elif not want and t != H.PENDING:
                bad.append(f"/{rel}: tier '{t}' for a decision whose size was not measured at the decision date "
                           f"(must read '{H.PENDING}')")


def main():
    if not H.is_held():
        print("OK -- _size_hold.json does not hold the size figures; nothing to check")
        return 0
    meas = H.measured()
    bad, n = [], 0
    for p in glob.glob(os.path.join(SITE, "**", "*.html"), recursive=True):
        rel = os.path.relpath(p, SITE).replace("\\", "/")
        if H.SKIP.search(rel):
            continue
        doc = io.open(p, encoding="utf-8", errors="replace").read()
        if PLANT and rel == "index.html":
            doc = doc.replace("</main>", '<span class="coh" title="Mid-cap median decision-day move, up or down, '
                              'n=163"><span aria-hidden="true">2.4%<i>cohort</i></span></span></main>', 1)
            if "coh" not in doc:
                doc += '<span class="coh"><span>2.4%<i>cohort</i></span></span>'
        n += 1
        check(rel, doc, meas, bad)
    # 6. the study page's title, description and heading state no figure
    cap = os.path.join(SITE, H.CAP_REL)
    if os.path.exists(cap):
        doc = io.open(cap, encoding="utf-8").read()
        for lab, rx in (("title", r"<title>([^<]*)</title>"), ("description", r'<meta name="description" content="([^"]*)"'),
                        ("heading", r"<h1>(.*?)</h1>")):
            m = re.search(rx, doc, re.S)
            if m and re.search(r"\d", re.sub(r"<[^>]+>", "", m.group(1))):
                bad.append(f"/{H.CAP_REL}: {lab} states a figure: {m.group(1)[:90]!r}")
        if "re-measured" not in doc:
            bad.append(f"/{H.CAP_REL}: does not say the company sizes are being re-measured")
    # 7. the API dataset's cohort fields
    ds = os.path.join(SITE, "api", "v1", "dataset.mjs")
    if os.path.exists(ds):
        src = io.open(ds, encoding="utf-8").read()
        k = len(re.findall(r'"cohort_(?:move_median_pct|move_p25_pct|move_p75_pct|n)"\s*:\s*-?\d', src))
        if k:
            bad.append(f"/api/v1/dataset.mjs: {k} cohort field(s) still carry a number")
    if bad:
        print(f"FAIL: {len(bad)} held size figure(s) published (_size_hold.json holds them since "
              f"{H.flag().get('since', '?')}):")
        for b in bad[:25]:
            print("   " + b)
        if len(bad) > 25:
            print(f"   ... and {len(bad) - 25} more")
        print("   fix: python hold_size_figures.py (it runs after the builders in the rebuild)")
        return 1
    print(f"OK -- no by-size figure on {n} pages or in the API dataset while the hold is on; {len(meas)} decisions "
          f"with a measured size keep their tier")
    return 0


if __name__ == "__main__":
    sys.exit(main())
