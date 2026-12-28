# -*- coding: utf-8 -*-
"""CI guard: the weekend and holiday goal-date line on open /pdufa event pages (2026-12-28).

Fails if _federal_holidays.json is missing, does not cite OPM, disagrees with the statutory holiday rules in
build_fda_approval_weekdays.holiday_of for a year it covers, or does not cover the year of an open goal date; if an
open goal date known to the day that falls on a Saturday, Sunday or federal holiday lacks the line, or its line names
the wrong weekday or the wrong last federal business day before it; if a weekday goal date that is not a holiday, or
a goal date known only to a month, quarter or year, carries the line; or if a weekend or holiday line lacks its one
link line to the decision timing study, or any /pdufa page shows counts from that study (red team, Dec 28: counts
under a drug's own goal date read as a timing base rate for that drug). The weekday and business-day arithmetic
here is this test's own, not the injector's.

    python tests/test_weekend_goal_dates.py      (PLANT=wk shifts one expected weekday and must FAIL;
                                                  PLANT=n puts a count in one study line and must FAIL)
"""
import datetime as dt
import glob
import html
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import build_upcoming_csv as U  # noqa: E402
import inject_goal_date_facts as G  # noqa: E402
from build_fda_approval_weekdays import holiday_of  # noqa: E402

MON = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
       "November", "December"]
WD = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
WK = re.compile(r'<p data-gdf="weekend"[^>]*>(.*?) <span', re.S)
STUDYL = re.compile(r'<p data-gdf="study"[^>]*>(.*?)</p>', re.S)
TAG = re.compile(r"<[^>]+>")
STUDY_TEXT = "How past FDA action dates compared with weekend and holiday goal dates: see the decision timing study."
# wording of the counts line that was taken off event pages; none of it may come back
COUNT_WORDS = re.compile(r"Past counts|FDA actions in this site|acted before the goal date in \d|data-gdf=\"past\"")


def say(d):
    return f"{MON[d.month - 1]} {d.day}, {d.year}"


def main():
    bad = []
    if not os.path.exists(G.HOLIDAYS):
        print("FAIL: _federal_holidays.json is missing")
        return 1
    doc = json.load(io.open(G.HOLIDAYS, encoding="utf-8"))
    if not str(doc.get("source_url", "")).startswith("https://www.opm.gov/"):
        bad.append("_federal_holidays.json does not cite OPM's federal holiday page")
    hol = {dt.date.fromisoformat(h["date"]): h["name"] for h in doc["holidays"]}
    years = set(doc["years"])
    for y in years:                       # OPM's list and the statute rules must agree, day for day
        d = dt.date(y, 1, 1)
        while d.year == y:
            if bool(holiday_of(d)) != (d in hol):
                bad.append(f"_federal_holidays.json and holiday_of() disagree on {d}")
            d += dt.timedelta(days=1)
    for d in hol:
        if d.year not in years and d.year + 1 not in years:
            bad.append(f"_federal_holidays.json lists {d} outside its years")

    def prior(d):
        p = d - dt.timedelta(days=1)
        while p.weekday() >= 5 or p in hol:
            p -= dt.timedelta(days=1)
        return p

    # the injector's own sentence on fixed cases (holiday on a weekday; a weekend after a Friday holiday; a plain weekday)
    today = dt.date(2026, 12, 28)
    G_hol, G_years, _ = G.load_holidays()
    cases = {"2027-02-15": "February 15, 2027 is Washington's Birthday, a US federal holiday. The last federal business "
                           "day before it is Friday, February 12, 2027.",
             "2027-01-03": "January 3, 2027 is a Sunday. The last federal business day before it is Thursday, "
                           "December 31, 2026.",
             "2026-11-22": "November 22, 2026 was a Sunday. The last federal business day before it was Friday, "
                           "November 20, 2026."}
    for day, want in cases.items():
        got = G.weekend_fact(day, today, G_hol, G_years)
        if not got or got[0] != want:
            bad.append(f"weekend_fact({day}) = {got and got[0]!r}, want {want!r}")
    if G.weekend_fact("2027-01-21", today, G_hol, G_years) is not None:
        bad.append("weekend_fact gives a line for Thursday, January 21, 2027")

    today = U.eastern_today()
    pages = G.open_rows(today)
    plant = os.environ.get("PLANT") == "wk"
    plant_n = os.environ.get("PLANT") == "n"
    n_line = 0
    for f, (x, _row) in sorted(pages.items()):
        rel = os.path.relpath(f, G.SITE)
        s = io.open(f, encoding="utf-8", errors="replace").read()
        if s.count(G.B) > 1:
            bad.append(f"{rel}: {s.count(G.B)} goal-date blocks, want at most 1")
        lines = WK.findall(s)
        if not (x["date"] and x["date_precision"] == "day"):
            if lines:
                bad.append(f"{rel}: weekend line on a {x['date_precision']}-precision goal")
            continue
        d = dt.date.fromisoformat(x["date"])
        if d.weekday() < 5 and d not in hol:
            if lines:
                bad.append(f"{rel}: weekend or holiday line on {WD[d.weekday()]}, {say(d)}, a federal business day")
            continue
        if d.year not in years or prior(d).year not in years:
            bad.append(f"{rel}: _federal_holidays.json does not cover {d.year}; add it from OPM's page")
            continue
        p = prior(d)
        verb = "was" if d < today else "is"
        what = f"a {WD[d.weekday()]}" if d.weekday() >= 5 else f"{hol[d]}, a US federal holiday"
        want = (f"{say(d)} {verb} {what}. The last federal business day before it {verb} "
                f"{WD[p.weekday()]}, {say(p)}.")
        if plant is True:
            want = want.replace(WD[d.weekday()], WD[(d.weekday() + 1) % 7], 1)
            plant = "done"
        if len(lines) != 1:
            bad.append(f"{rel}: {len(lines)} weekend line(s) for {say(d)}, want 1 (python inject_goal_date_facts.py)")
            continue
        n_line += 1
        if html.unescape(lines[0]) != want:
            bad.append(f"{rel}: weekend line reads {html.unescape(lines[0])!r}, want {want!r}")
        st = STUDYL.findall(s)
        if len(st) != 1:
            bad.append(f"{rel}: {len(st)} decision timing study link line(s), want 1")
            continue
        txt = html.unescape(TAG.sub("", st[0]))
        if plant_n is True:
            txt = txt.replace("dates:", "dates (71):", 1)
            plant_n = "done"
        if txt != STUDY_TEXT:
            bad.append(f"{rel}: study link line reads {txt!r}, want {STUDY_TEXT!r}")
        if re.search(r"\d", txt):
            bad.append(f"{rel}: study link line shows a number: {txt!r}")
        if f'<a href="{G.STUDY}">' not in st[0]:
            bad.append(f"{rel}: study link line does not link {G.STUDY}")
    # a closed event's page must not keep the line; no /pdufa page may show the study's counts
    for f in glob.glob(os.path.join(G.SITE, "pdufa", "*", "index.html")):
        s = io.open(f, encoding="utf-8", errors="replace").read()
        if f not in pages and G.B in s:
            bad.append(f"{os.path.relpath(f, G.SITE)}: event is not open but the page keeps the goal-date block")
        for m in G.STRIP.finditer(s):
            if COUNT_WORDS.search(m.group(0)):
                bad.append(f"{os.path.relpath(f, G.SITE)}: goal-date block shows decision timing counts")
    if plant is True:
        bad.append("PLANT=wk found no weekend goal date to plant on")
    if plant_n is True:
        bad.append("PLANT=n found no study link line to plant on")
    if bad:
        print("FAIL:\n  " + "\n  ".join(bad))
        return 1
    print(f"PASS: {n_line} open weekend or holiday goal date(s) carry the right weekday and prior business day; "
          f"holiday file covers {sorted(years)}")
    return 0


def test_weekend_goal_dates():
    assert main() == 0


if __name__ == "__main__":
    sys.exit(main())
