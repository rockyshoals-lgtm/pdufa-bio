# -*- coding: utf-8 -*-
"""hold_price_figures.py -- take down price charts drawn from saved closes that are held (_price_hold.json).

2026-12-24 (OMW, coordinator): AstraZeneca. Its ordinary shares began trading on the NYSE on February 2, 2026; before
that its US line was ADSs, two per ordinary share (AstraZeneca release, "AstraZeneca to complete direct listing of
ordinary shares ... on the New York Stock Exchange"). FMP's saved AZN closes before that date (_chart_pxcache.json,
conf_study/px_fmp.json) are noisy (median daily move 1.4%-1.7% with alternating up and down days, against 0.6%-1.0% for
Novartis and GSK) and do not match the Polygon closes recorded for the same days before the 2026-11-10 cutover
(stock_runup_cache.json: 167.66 against FMP's 169.12 on 2025-10-16). Only the charts use those closes. The run-up
study's AZN decision-day moves (pdufa_runup_bifrost_v2.csv) match the Polygon closes to 0.01 point on the 13 of its 17
2025-26 rows that the Polygon series covers, and its 120-day run-ups on the 9 whose T-120 start it covers; upkeep matched
2025-03-31 against trading; the decision pages' "120-day run-up" and
"Decision-day move" figures (sync_decision_runup_chip.py), the /ticker/{T} run-up box and the API runup_summary all come
from the study, so they are not held.

For each held ticker and date (`before`), while it is in _price_hold.json:
  * /fda-decision/{T}-{date} whose chart window starts before `before`: the price chart and its note are replaced by
    one line saying the chart is held and the run-up figures are not affected.
Runs in CI after hold_size_figures.py (after every page writer). Guard: tests/test_price_figures_held.py.

    python hold_price_figures.py [--dry-run]
"""
import argparse
import datetime as dt
import glob
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
FLAG = os.path.join(HERE, "_price_hold.json")
sys.path.insert(0, HERE)



def holds():
    try:
        d = json.load(io.open(FLAG, encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in d.items() if not k.startswith("_") and isinstance(v, dict) and v.get("before")}


def note(t, before):
    b = dt.date.fromisoformat(before)
    when = f"{b.strftime('%B')} {b.day}, {b.year}"
    return (f'<p class="note" data-price-held style="color:#9db3d4;font-size:13px">The price chart for this decision '
            f'is held while the chart&rsquo;s saved {t} closes before {when} are re-checked against a second source '
            f'(<a href="/corrections" style="color:#f0c86a">correction</a>). The run-up and decision-day figures come '
            f'from the run-up study and are not affected.</p>')


def mdy(s):
    m, d, y = s.split("/")
    return dt.date(2000 + int(y), int(m), int(d))


def decision_page(h, t, before):
    """Returns (html, chart_held)."""
    m = re.search(r"T-120 \((\d{1,2}/\d{1,2}/\d{2})\)", h)
    if not m or mdy(m.group(1)).isoformat() >= before:
        return h, "data-price-held" in h
    # the chart block and the note under it; the 120-day run-up and decision-day figures stay (they are written by
    # sync_decision_runup_chip.py from the run-up study, not from the chart's saved closes)
    h = re.sub(r"<!--PH:B-->.*?<!--PH:E-->(?:<div class=\"note\">[^<]*</div>)?", note(t, before), h, count=1, flags=re.S)
    return h, True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    H = holds()
    if not H:
        print("hold_price_figures: nothing held")
        return 0
    for t, spec in sorted(H.items()):
        before = spec["before"]
        charts = 0
        for p in sorted(glob.glob(os.path.join(SITE, "fda-decision", f"{t}-20*", "index.html"))):
            h = io.open(p, encoding="utf-8").read()
            h2, c = decision_page(h, t, before)
            charts += c
            if h2 != h and not a.dry_run:
                io.open(p, "w", encoding="utf-8").write(h2)
        print(f"hold_price_figures: {t} before {before}: {charts} decision page chart(s) held")
    return 0


if __name__ == "__main__":
    sys.exit(main())
