# -*- coding: utf-8 -*-
"""Guard: /research/phase-3-results-2025 says only what phase3_results_2025.json holds, and every row there is sourced.

2027-01-02. Checks:
  * data: unique ids; a real day in 2025; a known outcome; Phase 3 or 2/3; an https source that is a company release or
    an SEC, FDA or registry page, never a tracker or news site; a quote behind it under 200 characters; a registry
    number, when given, in the right form and on one row only unless the note says why; no dashes, no advice words
  * no claim from a later document: a result sentence does not say "later"
  * page: one table row per trial with its outcome, source link and id; the lede and month table match the data; the
    page says its counts do not measure how often trials succeed
  * the CSV has one row per trial, and the rebuild commits it (*.csv is ignored by git)

    python tests/test_phase3_results.py        (PLANT=1 flips one outcome on the page; the guard must fail)
"""
import collections
import csv
import datetime as dt
import html
import io
import os
import re
import sys
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import build_phase3_results as B  # noqa: E402

ROOT = os.path.join(HERE, "pdufa_site_src", *B.PATH.strip("/").split("/"))
TRACKERS = re.compile(r"biopharmcatalyst|bpiq|fdatracker|benzinga|stocktwits|fiercebiotech|fiercepharma|endpts|statnews"
                      r"|biopharmadive|wikipedia|reddit|investing\.com|seekingalpha|bioworld|oncolive", re.I)
BANNED = re.compile(r"\b(buy|sell|upside|undervalued|overvalued|bullish|bearish|investors should|price target|odds)\b", re.I)


def data_checks(rows):
    f = []
    for k, n in collections.Counter(d["id"] for d in rows).items():
        if n > 1:
            f.append(f"{k}: id used {n} times")
    nct = collections.defaultdict(list)
    for d in rows:
        i = d["id"]
        try:
            if dt.date.fromisoformat(d["date"]).year != B.YEAR:
                f.append(f"{i}: date {d['date']} is not in {B.YEAR}")
        except ValueError:
            f.append(f"{i}: date {d['date']!r} is not a day")
        if d["date_is"] not in ("day", "by"):
            f.append(f"{i}: date_is {d['date_is']!r}")
        if d["outcome"] not in B.ORDER:
            f.append(f"{i}: outcome {d['outcome']!r}")
        if d["phase"] not in ("3", "3b", "2/3", "2b/3"):
            f.append(f"{i}: phase {d['phase']!r} is not Phase 3 or 2/3")
        if not d["source"].startswith("https://") or TRACKERS.search(urlparse(d["source"]).netloc):
            f.append(f"{i}: source {d['source']!r} is not a company, SEC, FDA or registry page")
        if not 12 <= len(d["quote"]) <= 200:
            f.append(f"{i}: quote of {len(d['quote'])} characters")
        for k in ("ticker", "company", "drug", "trial", "indication", "endpoint", "result", "source_label", "checked"):
            if not str(d.get(k) or "").strip():
                f.append(f"{i}: no {k}")
        if d["nct"]:
            if not re.fullmatch(r"NCT\d{8}", d["nct"]):
                f.append(f"{i}: registry number {d['nct']!r}")
            nct[d["nct"]].append(i)
        shown = " ".join([d["result"], d["endpoint"], d["note"], d["drug"], d["indication"]])
        if re.search("[\u2013\u2014]", shown):
            f.append(f"{i}: dash in the text")
        if BANNED.search(shown):
            f.append(f"{i}: advice word {BANNED.search(shown).group(0)!r}")
        if re.search(r"\blater (?:gave|said|showed)\b", d["result"]):
            f.append(f"{i}: the result sentence cites a later document")
        if d["date_is"] == "by" and not d["note"]:
            f.append(f"{i}: a 'by' day needs a note that says why")
    for k, v in nct.items():
        if len(v) > 1 and not any("Study 1" in d["trial"] or "Study 2" in d["trial"] for d in rows if d["id"] in v):
            f.append(f"{k}: on {len(v)} rows: {', '.join(v)}")
    return f


def page_checks(rows, doc):
    f = []
    got = dict(re.findall(r'<tr id="([^"]+)" data-p3="([^"]+)"', doc))
    want = {d["id"]: d["outcome"] for d in rows}
    for i in sorted(set(want) | set(got)):
        if got.get(i) != want.get(i):
            f.append(f"{i}: page says {got.get(i)!r}, data says {want.get(i)!r}")
    for d in rows:
        m = re.search(r'<tr id="' + re.escape(d["id"]) + r'".*?</tr>', doc, re.S)
        if m and html.escape(d["source"], quote=True) not in m.group(0) and d["source"] not in m.group(0):
            f.append(f"{d['id']}: source link not on its row")
    text = html.unescape(re.sub(r"<[^>]+>", "", doc))
    if B.lede(rows) not in text:
        f.append("the lede does not match the data")
    if "do not measure how often trials succeed" not in re.sub(r"\s+", " ", text):
        f.append("the page does not say that its counts do not measure how often trials succeed")
    months = re.findall(r'<tr data-p3r="month"><td>.*?</td><td>(\d+)</td>', doc)
    if sum(map(int, months)) != len(rows):
        f.append(f"the month table adds to {sum(map(int, months))}, not {len(rows)}")
    return f


def test_phase3_results():
    rows = B.load()
    f = data_checks(rows)
    p = os.path.join(ROOT, "index.html")
    if not os.path.isfile(p):
        f.append(f"{B.PATH} is not built; run python build_phase3_results.py")
    else:
        doc = io.open(p, encoding="utf-8").read()
        if os.environ.get("PLANT"):
            doc = doc.replace('data-p3="not met"', 'data-p3="met"', 1)
        f += page_checks(rows, doc)
        with io.open(os.path.join(ROOT, B.CSVNAME), encoding="utf-8", newline="") as fh:
            n = sum(1 for _ in csv.DictReader(fh))
        if n != len(rows):
            f.append(f"the CSV has {n} rows, the data {len(rows)}")
    wf = io.open(os.path.join(HERE, ".github", "workflows", "pdufa-rebuild.yml"), encoding="utf-8").read()
    if f"git add -f pdufa_site_src{B.PATH}/{B.CSVNAME}" not in wf:
        f.append("the workflow does not force-add the CSV")
    assert not f, f"{len(f)} problem(s):\n  " + "\n  ".join(f[:40])
    print(f"  PASS: {len(rows)} Phase 3 results of {B.YEAR}, each sourced and as the data file has it")


if __name__ == "__main__":
    try:
        test_phase3_results()
    except AssertionError as e:
        print(f"FAIL test_phase3_results: {e}")
        sys.exit(1)
