# -*- coding: utf-8 -*-
"""Guard: /fda-approvals/novel lists exactly the FDA's novel drugs, 2009 on, as the data holds them.

2027-01-02. Checks:
  * data: the yearly counts of 2009-2025 are the FDA's own (26, 21, 30, 39, 27, 41, 45, 22, 46, 59, 48, 53, 50, 37, 55,
    50, 46); numbered 1..N in each year; every row has a brand, an ingredient, a day in its year, an NDA or BLA number
    and an fda.gov list; no application twice
  * the current year on the page is the FDA's list as the site last read it (_fda_novel_approvals.json)
  * page: one table row per drug on its day, linked to an FDA record; the lede and the year table match the data; the page
    says CBER products are not counted
  * the CSV has one row per drug, and the rebuild commits it (*.csv is ignored by git)

    python tests/test_novel_approvals_since_2009.py        (PLANT=1 moves one date on the page; the guard must fail)
"""
import collections
import csv
import datetime as dt
import html
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import build_novel_approvals as B  # noqa: E402

ROOT = os.path.join(HERE, "pdufa_site_src", *B.PATH.strip("/").split("/"))
FDA = {2009: 26, 2010: 21, 2011: 30, 2012: 39, 2013: 27, 2014: 41, 2015: 45, 2016: 22, 2017: 46, 2018: 59, 2019: 48,
       2020: 53, 2021: 50, 2022: 37, 2023: 55, 2024: 50, 2025: 46}


def data_checks(rows):
    f = []
    c = B.counts(rows)
    for y, n in FDA.items():
        if c[y] != n:
            f.append(f"{y}: {c[y]} rows, the FDA counts {n}")
    for y in c:
        if sorted(r["n"] for r in rows if r["year"] == y) != list(range(1, c[y] + 1)):
            f.append(f"{y}: rows are not numbered 1 to {c[y]}")
    for a, n in collections.Counter(r["application"] for r in rows if r["application"]).items():
        if n > 1:
            f.append(f"{a}: on {n} rows")
    for r in rows:
        i = f"{r['year']} no. {r['n']} {r['brand']}"
        try:
            if dt.date.fromisoformat(r["date"]).year != r["year"]:
                f.append(f"{i}: date {r['date']} outside its year")
        except ValueError:
            f.append(f"{i}: date {r['date']!r} is not a day")
        if not r["brand"] or not r["ingredient"]:
            f.append(f"{i}: no name or ingredient")
        if not re.fullmatch(r"(NDA|BLA) \d{6}", r["application"]) and r["year"] <= 2026:
            f.append(f"{i}: application {r['application']!r}")
        if not re.match(r"https://(www|www\.accessdata)\.fda\.gov/", r["listed_in"]):
            f.append(f"{i}: not listed in an FDA page: {r['listed_in']!r}")
        if r["use"].endswith(("…", "...")):
            f.append(f"{i}: the use is cut off")
    return f


def page_checks(rows, doc):
    f = []
    got = dict(re.findall(r'<tr id="(n\d{4}-\d+)" data-nov="([\d-]+)">', doc))
    want = {f'n{r["year"]}-{r["n"]}': r["date"] for r in rows}
    for k in sorted(set(got) ^ set(want)):
        f.append(f"{k}: on {'the page' if k in got else 'the data'} only")
    for r in rows:
        k = f'n{r["year"]}-{r["n"]}'
        m = re.search(rf'<tr id="{k}" .*?</tr>', doc, re.S)
        if not m:
            continue
        t = html.unescape(m.group(0))
        if got[k] != r["date"] or B.day(r["date"], False) not in t or r["brand"] not in t:
            f.append(f"{k}: the row does not show {r['brand']} on {r['date']}")
        if B.record(r) not in t:
            f.append(f"{k}: FDA record link missing")
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", doc)))
    if B.lede(rows) not in text:
        f.append("the lede does not match the data")
    if "through another center (CBER) and are not in it" not in text:
        f.append("the page does not say that CBER products are not counted")
    c = B.counts(rows)
    if {int(y): int(n) for y, n in re.findall(r'<tr data-novy="(\d{4})"><td>.*?</td><td>(\d+)', doc)} != dict(c):
        f.append("the year table does not match the data")
    return f


def test_novel_approvals_since_2009():
    rows = B.load()
    f = data_checks(rows)
    cur = B.current()
    if cur and cur[0] >= 2026 and B.counts(rows)[cur[0]] < len(cur[1]):
        f.append(f"{cur[0]}: {B.counts(rows)[cur[0]]} rows, the FDA's list holds {len(cur[1])}")
    p = os.path.join(ROOT, "index.html")
    if not os.path.isfile(p):
        f.append(f"{B.PATH} is not built; run python build_novel_approvals.py")
    else:
        doc = io.open(p, encoding="utf-8").read()
        if os.environ.get("PLANT"):
            doc = doc.replace('data-nov="2018-', 'data-nov="2017-', 1)
        f += page_checks(rows, doc)
        with io.open(os.path.join(ROOT, B.CSVNAME), encoding="utf-8", newline="") as fh:
            n = sum(1 for _ in csv.DictReader(fh))
        if n != len(rows):
            f.append(f"the CSV has {n} rows, the data {len(rows)}")
    wf = io.open(os.path.join(HERE, ".github", "workflows", "pdufa-rebuild.yml"), encoding="utf-8").read()
    if f"git add -f pdufa_site_src{B.PATH}/{B.CSVNAME}" not in wf:
        f.append("the workflow does not force-add the CSV")
    assert not f, f"{len(f)} problem(s):\n  " + "\n  ".join(f[:40])
    print(f"  PASS: {len(rows)} novel drugs since 2009, counts as the FDA gives them, each linked to its FDA record")


if __name__ == "__main__":
    try:
        test_novel_approvals_since_2009()
    except AssertionError as e:
        print(f"FAIL test_novel_approvals_since_2009: {e}")
        sys.exit(1)
