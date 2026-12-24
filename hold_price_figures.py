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



def t120_window_held(ticker, decision_date):
    """True when a T-120 window for this event would reach back before its ticker's hold date (_price_hold.json):
    add_t120_baseline.py and backfill_runup_blanks.py then leave its T-120 cells blank rather than fill them from the
    held closes. 120 sessions are about 175 calendar days; 180 keeps a margin."""
    spec = holds().get((ticker or "").strip().upper())
    if not spec or len(decision_date or "") < 10:
        return False
    start = dt.date.fromisoformat(decision_date[:10]) - dt.timedelta(days=180)
    return start.isoformat() < spec["before"]

def second_source(t, d):
    """The row's entry in _runup_t120_second_source.json (check_runup_second_source.py), or {}."""
    try:
        rows = json.load(io.open(os.path.join(HERE, "_runup_t120_second_source.json"), encoding="utf-8")).get("rows") or {}
    except (OSError, ValueError):
        rows = {}
    return rows.get(f"{(t or '').upper()}|{d}") or {}


def note(t, before, has_runup=True, d=""):
    b = dt.date.fromisoformat(before)
    when = f"{b.strftime('%B')} {b.day}, {b.year}"
    # 2026-12-24 (upkeep red team, PR 913): say only what is on record. A run-up the study added after its research set
    # is described by what was done: recomputing it from the Polygon closes the study itself uses for AZN before the
    # hold date (price_source._apply_recorded) reproduces it, so it was not drawn from the held FMP closes. That is
    # a reproduction, not an independent second series (upkeep red team). "not affected" alone was a claim.
    chk = second_source(t, d) if d else {}
    if has_runup and chk.get("match"):
        tail = ("The run-up and decision-day figures come from the run-up study, not from the chart; the study&rsquo;s "
                "120-day run-up for this decision is computed from Polygon closes recorded before November 10, 2026, "
                "not from the closes under re-check.")
    elif has_runup:
        tail = "The run-up and decision-day figures come from the run-up study, not from the chart&rsquo;s saved closes."
    else:
        tail = ("The decision-day figure comes from the run-up study, not from the chart&rsquo;s saved closes; the study "
                "has no 120-day run-up for this decision, because its window reaches into the same held closes.")
    return (f'<p class="note" data-price-held style="color:#9db3d4;font-size:13px">The price chart for this decision '
            f'is held while the chart&rsquo;s saved {t} closes before {when} are re-checked against a second source '
            f'(<a href="/corrections" style="color:#f0c86a">correction</a>). {tail}</p>')


def mdy(s):
    m, d, y = s.split("/")
    return dt.date(2000 + int(y), int(m), int(d))


def decision_page(h, t, before, d=""):
    """Returns (html, chart_held)."""
    m = re.search(r"T-120 \((\d{1,2}/\d{1,2}/\d{2})\)", h)
    has_runup = "<span>120-day run-up (T-120→T-1)</span>" in h
    if "data-price-held" in h:
        # already held: keep the note true to the page (a run-up row can be dropped later by the study)
        h = re.sub(r'<p class="note" data-price-held[^>]*>.*?</p>', lambda _: note(t, before, has_runup, d), h, count=1,
                   flags=re.S)
        return h, True
    if not m or mdy(m.group(1)).isoformat() >= before:
        return h, False
    # the chart block and the note under it; the 120-day run-up and decision-day figures stay (they are written by
    # sync_decision_runup_chip.py from the run-up study, not from the chart's saved closes)
    h = re.sub(r"<!--PH:B-->.*?<!--PH:E-->(?:<div class=\"note\">[^<]*</div>)?", note(t, before, has_runup, d), h, count=1,
               flags=re.S)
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
            h2, c = decision_page(h, t, before, os.path.basename(os.path.dirname(p))[len(t) + 1:])
            charts += c
            if h2 != h and not a.dry_run:
                io.open(p, "w", encoding="utf-8").write(h2)
        print(f"hold_price_figures: {t} before {before}: {charts} decision page chart(s) held")
    return 0


if __name__ == "__main__":
    sys.exit(main())
