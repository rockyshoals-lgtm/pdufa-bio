# -*- coding: utf-8 -*-
"""test_ticker_faq_runup.py -- a hub's run-up FAQ never denies the run-up table above it.

Red team 2026-11-30: 87 ticker hubs showed a table of their own measured study decisions
(n=1 to 4, too few for a median), while the FAQ just below said "We have no measured history
for KPTI itself". build_ticker_faq.study_rows now reads that table. This guard fails when:

  1. a hub with a study table still answers "no measured history", or
  2. its FAQ does not quote every eve and peak figure the table shows, or
  3. no hub at all has a short study table (the layout changed and this guard went blind).

Its self-check plants a one-row table, a two-row table, a row that does not parse and a count
that disagrees with the rows, and fails if study_rows answers any of them wrongly.
"""
import glob, html, os, re, sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from build_ticker_faq import study_rows  # noqa: E402

SITE = os.path.join(HERE, "pdufa_site_src")
TABLE = re.compile(r"FDA decisions in the run-up study \(n=(\d+)\)</div>(.*?)</tbody>", re.S)
FAQ = re.compile(r"<!--TICKERFAQ:BEGIN-->(.*?)<!--TICKERFAQ:END-->", re.S)


def row(day, out, eve, peak):
    return (f'<tr><td class="lit">{day}</td><td>{out}</td><td><b>{eve}</b></td>'
            f'<td><b>{peak}</b></td></tr>')


def plant(n, rows):
    return (f"<div>XYZ's FDA decisions in the run-up study (n={n})</div><table><tbody>"
            + "".join(rows) + "</tbody></table><div>With only 1 decision on record, "
            "no median is shown.</div>")


def self_check():
    bad = []
    one = study_rows(plant(1, [row("2023-11-10", "APPROVAL", "+4.2%", "+28.6%")]), "XYZ")
    if not one.startswith("XYZ has one FDA decision") or "+4.2%" not in one or "+28.6%" not in one \
            or "November 10, 2023" not in one or "an approval" not in one:
        bad.append(f"one-row table read wrongly: {one!r}")
    two = study_rows(plant(2, [row("2020-12-18", "CRL", "-15.6%", "+9.5%"),
                               row("2020-06-22", "APPROVAL", "-1.3%", "+44.0%")]), "XYZ")
    if "2 FDA decisions" not in two or "a Complete Response Letter" not in two or "-1.3%" not in two:
        bad.append(f"two-row table read wrongly: {two!r}")
    if study_rows(plant(1, [row("2023-11-10", "PENDING", "+4.2%", "+28.6%")]), "XYZ"):
        bad.append("a row with an unknown outcome was read, not refused")
    if study_rows(plant(2, [row("2023-11-10", "APPROVAL", "+4.2%", "+28.6%")]), "XYZ"):
        bad.append("a count that disagrees with the rows was read, not refused")
    if study_rows("<div>nothing here</div>", "XYZ"):
        bad.append("a page with no study table produced an answer")
    return bad


def main():
    bad = self_check()
    seen = 0
    for p in sorted(glob.glob(os.path.join(SITE, "**", "index.html"), recursive=True)):
        doc = open(p, encoding="utf-8", errors="replace").read()
        t, f = TABLE.search(doc), FAQ.search(doc)
        if not t or not f or "no median is shown" not in doc:
            continue
        seen += 1
        rel = os.path.relpath(p, SITE)
        faq = html.unescape(f.group(1))
        if "We have no measured history" in faq:
            bad.append(f"/{rel}: FAQ says no measured history above a table of "
                       f"{t.group(1)} study decision(s) -- run build_ticker_faq.py")
            continue
        figs = re.findall(r"<b[^>]*>([+-]\d+(?:\.\d)?%)</b>", t.group(2))
        missing = [x for x in figs if x not in faq]
        if missing:
            bad.append(f"/{rel}: FAQ omits table figure(s) {missing}")
    if not seen:
        bad.append("no hub has a short run-up study table: the layout changed, this guard is blind")
    for b in bad:
        print("FAIL", b)
    print(f"ticker FAQ run-up: {seen} hub(s) with a short study table checked, {len(bad)} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
