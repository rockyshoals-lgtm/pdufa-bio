# -*- coding: utf-8 -*-
"""CI guard (OMW 2027-01-02): an open event page whose only date source says the company EXPECTS an FDA decision by a
day (goal_wording.expected_by) does not call that day a PDUFA date or the FDA's goal date.

Genentech: "The FDA is expected to make a decision on approval in MOGAD by January 10, 2027"; Roche: "... by
9 February 2027"; Verastem: "FDA decision on NDA ... by February 7, 2027". None names a PDUFA date, goal date or
target action date. Fails when such a row's /pdufa page (or its event.ics) carries a goal-date label, or lacks
"FDA decision expected by". Also fails if fewer rows qualify than the three known on 2027-01-02 while all three are
still open (a silent change in goal_wording would otherwise pass).
Plant: PLANT_EXPECTED_BY_DAY=1 puts "FDA PDUFA target date" back on the Enspryng MOGAD page and must FAIL.

    python tests/test_expected_by_day.py
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import goal_wording as GW  # noqa: E402

SITE = os.path.join(HERE, "pdufa_site_src")
BANNED = ("PDUFA date: ", "PDUFA Date: <span", "FDA decision (PDUFA) target", "FDA PDUFA target date",
          "This is the FDA's goal date", "FDA PDUFA goal date", "PDUFA date?", "FDA PDUFA target is",
          "FDA PDUFA target decision date")
KNOWN = {"/pdufa/RHHBY-enspryng-mogad", "/pdufa/RHHBY-lunsumio-polivy", "/pdufa/VSTM-avmapki-fakzynja-blister-pack"}


def main():
    src = io.open(os.path.join(SITE, "api", "v1", "dataset.mjs"), encoding="utf-8").read()
    rows = json.loads(src[src.index("["):src.rindex("]") + 1])
    fails, seen = [], set()
    open_urls = {str(r.get("url")) for r in rows if r.get("type") == "PDUFA" and str(r.get("st")) != "Decided"}
    for r in rows:
        x = GW.expected_by(r)
        if not x or not str(r.get("url") or "").startswith("/pdufa/"):
            continue
        p = os.path.join(SITE, r["url"].strip("/"), "index.html")
        if not os.path.exists(p):
            continue
        seen.add(r["url"])
        doc = io.open(p, encoding="utf-8").read()
        if os.environ.get("PLANT_EXPECTED_BY_DAY") == "1" and r["url"] == "/pdufa/RHHBY-enspryng-mogad":
            doc = doc.replace("<span>FDA decision expected by</span>", "<span>FDA PDUFA target date</span>")
        for b in BANNED:
            if b in doc:
                fails.append(f"{r['url']}: says {b!r} for a day {x['who']} only expects a decision by")
        if "FDA decision expected by" not in doc:
            fails.append(f"{r['url']}: lacks 'FDA decision expected by'")
        ics = os.path.join(os.path.dirname(p), "event.ics")
        if os.path.exists(ics):
            t = io.open(ics, encoding="utf-8").read().replace("\r\n ", "").replace("\n ", "")
            if "FDA PDUFA goal date" in t or f"SUMMARY:{str(r['t']).upper()} PDUFA:" in t:
                fails.append(f"{r['url']}/event.ics: calls the day a PDUFA goal date")
    for u in sorted((KNOWN & open_urls) - seen):
        fails.append(f"{u}: no longer recognised as an expected-by day (goal_wording.py or the row changed)")
    if fails:
        print("FAIL test_expected_by_day:\n  " + "\n  ".join(fails))
        sys.exit(1)
    print(f"OK test_expected_by_day: {len(seen)} open page(s) state the company's expected-by day, no goal-date label")


if __name__ == "__main__":
    main()
