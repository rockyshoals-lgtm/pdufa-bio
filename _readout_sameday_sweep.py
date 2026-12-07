# -*- coding: utf-8 -*-
"""_readout_sameday_sweep.py -- every readout headline of one day, from the whole newswire feed.

Why (2026-12-07): Eupraxia's RESOLVE Phase 2b interim result (GlobeNewswire, 06:30 ET) was missed by the
morning readouts sweep, which asked FMP only about the tickers already on its lead list. Eupraxia had no
forward row, so it was on no list. The PDUFA watcher (watch_fmp_press.py) reads only armed PDUFA sponsors,
and watch_readouts.py asks ClinicalTrials.gov only about rows that already exist. Nothing read the whole day.

This reads the whole day's press-release feed (FMP "press-releases", every page, saved as one JSON list) and
prints every headline that reads like a clinical readout, marking each one whose ticker has no readout row
reported on that day. Pre-announcements ("to announce/report ... results on <date>") are listed too, so the
row can be added before the result lands. It is a lead list for a reviewing session: nothing is written,
and every lead is verified against the company's own release before a mine file is made.
FMP publishedDate is Eastern time (CLAUDE.md RULE 1).

    python3 -X utf8 _readout_sameday_sweep.py <feed.json> [--day YYYY-MM-DD]
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

RESULT = re.compile(
    r"\b(topline|top-line|primary endpoint|met (its|the|both|all)|positive (results|data|topline|interim)|"
    r"interim (analysis|results|data)|phase\s*(1|2|3|i{1,3}|1/2|2/3|1b|2a|2b)\b.*\b(results|data)|"
    r"(results|data) from .*\b(phase|trial|study)|statistically significant|did not meet|failed to meet|"
    r"open-label extension|superior|head-to-head|non-inferior|late-breaking|clinical remission|response rate)", re.I)
PRE = re.compile(r"\bto (announce|report|present|host).{0,80}\b(results|data|topline)\b", re.I)
NOISE = re.compile(r"\b(class action|investigation notice|investor alert|shareholder|law firm|"
                   r"financial results|quarter|fiscal|inducement|dividend|offering)\b", re.I)


def reported_on(day):
    """Tickers with a readout row reported on `day`, from readout_reported_manual.json."""
    out = set()
    try:
        d = json.load(open(os.path.join(HERE, "readout_reported_manual.json"), encoding="utf-8"))
    except Exception:
        return out

    def walk(x):
        if isinstance(x, dict):
            if str(x.get("reported_date") or "")[:10] == day and x.get("t"):
                out.add(str(x["t"]).upper())
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(d)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("feed")
    ap.add_argument("--day")
    a = ap.parse_args()
    items = json.load(open(a.feed, encoding="utf-8"))
    day = a.day or max(str(i.get("publishedDate", ""))[:10] for i in items)
    have = reported_on(day)
    seen = set()
    for i in sorted(items, key=lambda x: x.get("publishedDate", "")):
        t = str(i.get("title") or "")
        if str(i.get("publishedDate", ""))[:10] != day or NOISE.search(t) or (i.get("symbol"), t) in seen:
            continue
        seen.add((i.get("symbol"), t))
        kind = "PRE" if PRE.search(t) else ("RESULT" if RESULT.search(t) else None)
        if not kind:
            continue
        tk = str(i.get("symbol") or "").upper()
        mark = "on site" if (kind == "RESULT" and tk in have) else "LEAD"
        print(f"{kind:6} {mark:7} {i.get('publishedDate')} ET  {tk:6} {t[:150]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
