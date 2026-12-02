# -*- coding: utf-8 -*-
"""apply_goal_mine.py -- add red-teamed, sponsor-stated PDUFA goal dates to _decision_goal_dates_manual.json.

One command instead of hand edits. Input: a JSON object keyed by decision-page slug (e.g. "MRK-2026-07-16"):

  {"SLUG": {"goal": "YYYY-MM-DD", "goal_original": "YYYY-MM-DD"|null, "extended": bool,
            "source_url": "https://...", "doc_date": "YYYY-MM-DD", "source_type": "sponsor"|"sec",
            "quote": "verbatim sentence naming the goal date", "note": "...",
            "rt_verdict": "CONFIRMED", "rt_reason": "what the independent red team read"}}

Only rt_verdict CONFIRMED entries are written. Each must pass the same checks tests/test_decision_goal_manual.py
enforces (page exists, goal is a day, document dated on or before the decision, https source) plus one more: the
quote must name the goal date itself (month name and day, or the ISO/numeric day), so a quote that only says
"first half of 2026" can never land. Existing ledger entries are kept unless --replace. Then the Verified-against
injector is rerun so the pages carry the line. Facts only, not investment advice.

    python apply_goal_mine.py <mine.json> [--dry-run] [--replace]
"""
import argparse
import datetime as dt
import io
import json
import os
import re
import subprocess
import sys
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "_decision_goal_dates_manual.json")
PAGES = os.path.join(HERE, "pdufa_site_src", "fda-decision")
DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
FIELDS = ("goal", "source_url", "doc_date", "source_type", "extended", "goal_original", "action", "quote", "checked")


def quote_names(quote, iso):
    """True when the quote states this calendar day (e.g. 'March 20, 2026', 'March 20th', '20 March 2026', '3/20/2026')."""
    d = dt.date.fromisoformat(iso)
    q = quote
    mon = ("January February March April May June July August September October November December").split()[d.month - 1]
    ab = "Sept?" if d.month == 9 else mon[:3]
    sfx = r"(st|nd|rd|th)?\b"
    noyr = rf"(?!,?\s+(?!{d.year}\b)\d{{4}}\b)"  # a year right after the day must be the goal year
    pats = [rf"\b{mon}\s+{d.day}{sfx}{noyr}", rf"\b{d.day}{sfx}\s+{mon}\b{noyr}",
            rf"\b{ab}\.?\s+{d.day}{sfx}{noyr}", rf"\b0?{d.month}/0?{d.day}/({d.year}|{d.year % 100})\b", iso]
    return any(re.search(p, q, re.I) for p in pats)


def check(slug, e):
    errs = []
    page = os.path.join(PAGES, slug, "index.html")
    if not os.path.exists(page):
        errs.append("no decision page")
    m = re.search(r"(\d{4}-\d{2}-\d{2})$", slug)
    action = m.group(1) if m else None
    for k in ("goal", "doc_date"):
        if not DAY.match(str(e.get(k) or "")):
            errs.append(f"{k} is not a day")
    if not str(e.get("source_url", "")).startswith("https://"):
        errs.append("source_url not https")
    if e.get("source_type") not in ("sponsor", "sec"):
        errs.append("source_type must be sponsor or sec")
    if action and DAY.match(str(e.get("doc_date") or "")) and e["doc_date"] > action:
        errs.append(f"document dated {e['doc_date']} after the decision {action}")
    if DAY.match(str(e.get("goal") or "")) and not quote_names(e.get("quote") or "", e["goal"]):
        errs.append("quote does not name the goal date")
    if e.get("extended") and not DAY.match(str(e.get("goal_original") or "")):
        errs.append("extended without goal_original")
    return action, errs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mine")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--replace", action="store_true")
    a = ap.parse_args()
    mine = json.load(io.open(a.mine, encoding="utf-8"))
    led = json.load(io.open(LEDGER, encoding="utf-8"))
    today = dt.datetime.now(ZoneInfo("America/New_York")).date().isoformat()  # ET day (RULE 1)
    add, bad, skip = 0, 0, 0
    for slug, e in sorted(mine.items()):
        if str(e.get("rt_verdict", "")).upper() != "CONFIRMED":
            skip += 1
            continue
        if slug in led and not a.replace:
            print(f"  {slug}: already in the ledger (kept)")
            skip += 1
            continue
        action, errs = check(slug, e)
        if errs:
            print(f"  {slug}: REFUSED -- {'; '.join(errs)}")
            bad += 1
            continue
        row = {"goal": e["goal"], "source_url": e["source_url"], "doc_date": e["doc_date"],
               "source_type": e["source_type"], "extended": bool(e.get("extended")),
               "goal_original": e.get("goal_original") if e.get("extended") else None, "action": action,
               "quote": e["quote"], "checked": today}
        if e.get("note"):
            row["note"] = e["note"]
        led[slug] = row
        add += 1
        print(f"  {slug}: goal {e['goal']} ({e['source_type']}, {e['doc_date']})")
    print(f"{add} added, {bad} refused, {skip} skipped")
    if a.dry_run or not add:
        print("--dry-run: nothing written" if a.dry_run else "nothing to write")
        return 1 if bad else 0
    io.open(LEDGER, "w", encoding="utf-8").write(json.dumps(led, indent=1, ensure_ascii=False) + "\n")
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "inject_verified_against.py")], check=True)
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "tests", "test_decision_goal_manual.py")], check=True)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
