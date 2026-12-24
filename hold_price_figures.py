# -*- coding: utf-8 -*-
"""hold_price_figures.py -- take down chart and move figures built from saved closes that are held (_price_hold.json).

2026-12-24 (OMW, coordinator): AstraZeneca. Its ordinary shares began trading on the NYSE on February 2, 2026; before
that its US line was ADSs, two per ordinary share (AstraZeneca release, "AstraZeneca to complete direct listing of
ordinary shares ... on the New York Stock Exchange"). FMP's saved AZN closes before that date (_chart_pxcache.json,
conf_study/px_fmp.json) are noisy (median daily move 1.4%-1.7% with alternating up and down days, against 0.6%-1.0% for
Novartis and GSK) and do not match the Polygon closes recorded for the same days before the 2026-11-10 cutover
(stock_runup_cache.json: 167.66 against FMP's 169.12 on 2025-10-16). The run-up study's own AZN figures match those
Polygon closes to the decimal (checked 2026-12-24 on 13 of its 17 2025-26 rows; upkeep matched 2025-03-31 against
trading), so the /ticker/{T} run-up box and the API runup_summary, which come from the study, are not held.

For each held ticker and date (`before`), while it is in _price_hold.json:
  * /fda-decision/{T}-{date} whose chart window starts before `before`: the price chart and its note are replaced by
    one line, and the "120-day run-up" figure reads "Held";
  * of those, a page whose decision-day move uses a close before `before`: the "Decision-day move" figure reads "Held"
    and the FAQ answer on how the stock reacted (visible and JSON-LD) says the move is held;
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

HELD = "Held"


def holds():
    try:
        d = json.load(io.open(FLAG, encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in d.items() if not k.startswith("_") and isinstance(v, dict) and v.get("before")}


def note(t, before):
    b = dt.date.fromisoformat(before)
    when = f"{b.strftime('%B')} {b.day}, {b.year}"
    return (f'<p class="note" data-price-held style="color:#9db3d4;font-size:13px">The price chart and the run-up '
            f'figures for this decision are held while {t}&rsquo;s saved closes before {when} are re-checked against '
            f'a second source (<a href="/corrections" style="color:#f0c86a">correction</a>).</p>')


def mdy(s):
    m, d, y = s.split("/")
    return dt.date(2000 + int(y), int(m), int(d))


def decision_page(h, t, before):
    """Returns (html, chart_held, move_held)."""
    m = re.search(r"T-120 \((\d{1,2}/\d{1,2}/\d{2})\)", h)
    if not m or mdy(m.group(1)).isoformat() >= before:
        if "data-price-held" in h:
            return h, True, "data-price-move-held" in h
        return h, False, False
    # the chart block and the note under it
    h = re.sub(r"<!--PH:B-->.*?<!--PH:E-->(?:<div class=\"note\">[^<]*</div>)?", note(t, before), h, count=1, flags=re.S)
    h = re.sub(r'(<div class="kv"><span>120-day run-up \(T-120→T-1\)</span><b>)[^<]*(</b>)', r"\g<1>" + HELD + r"\2", h)
    mv = re.search(r"Move measured on</span><b>(\d{4}-\d{2}-\d{2}) close[^<]*?against the (\d{4}-\d{2}-\d{2}) close", h)
    move_held = bool(mv and mv.group(2) < before)
    if move_held:
        h = re.sub(r'(<div class="kv"><span>Decision-day move</span><b)(?: data-price-move-held)?(>)[^<]*(</b>)',
                   r"\1 data-price-move-held\2" + HELD + r"\3", h)
        ans = (f"The day's move is held while {t}'s saved closes before this date are re-checked against a second "
               f"source (see pdufa.bio/corrections).")
        h = re.sub(r"(How did " + re.escape(t) + r" stock react to the FDA decision\?</h3><p[^>]*>)[^<]*(</p>)",
                   r"\g<1>" + ans + r"\2", h)
        h = re.sub(r'("name":"How did ' + re.escape(t) + r' stock react to the FDA decision\?","acceptedAnswer":'
                   r'\{"@type":"Answer","text":")[^"]*(")', lambda m: m.group(1) + ans + m.group(2), h)
    return h, True, move_held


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
        charts = moves = 0
        for p in sorted(glob.glob(os.path.join(SITE, "fda-decision", f"{t}-20*", "index.html"))):
            h = io.open(p, encoding="utf-8").read()
            h2, c, mvh = decision_page(h, t, before)
            charts += c
            moves += mvh
            if h2 != h and not a.dry_run:
                io.open(p, "w", encoding="utf-8").write(h2)
        print(f"hold_price_figures: {t} before {before}: {charts} decision page chart(s) held, {moves} day move(s) "
              f"held")
    return 0


if __name__ == "__main__":
    sys.exit(main())
