# -*- coding: utf-8 -*-
"""CI guard: every /calendar/{year}/{month} page with rows answers "What are the PDUFA dates in {Month} {Year}?" in
plain, current sentences, and says the same thing on the page and in its FAQ JSON-LD.

WHY (2026-11-30): AI answers to "PDUFA dates December 2026" cited other trackers over us, because our month page was
a grid of ticker tiles with no sentence that answers the question. build_month_pdufa_faq.py now writes that sentence,
visible and in the FAQPage, from the page's own rows. A summary like this goes wrong quietly: a row dropped from the
sentence, a decided drug left as "awaiting", an "as of" date months old, or the JSON-LD saying something the page
doesn't. So, for every month page with rows, this holds:

  1. the page has the section and its heading is the question;
  2. the first FAQPage question is the same question, and its answer is exactly the visible paragraph;
  3. the answer is dated today or yesterday (Eastern);
  4. its counts (total, awaiting, decided, withdrawn) match the page's own rows, and the total matches the count chip;
  5. every row's ticker is named in the answer.

Plants (each must FAIL): PLANT=drop (one row tile removed from a page), PLANT=stale (an answer dated 60 days back).

    python tests/test_month_pdufa_faq.py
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
SITE = os.path.join(HERE, "pdufa_site_src")
sys.path.insert(0, HERE)
import build_month_pdufa_faq as M  # noqa: E402
from site_dates import eastern_today  # noqa: E402

SEC = re.compile(r'<!--MPF:BEGIN--><section class="mpf"[^>]*><h2>(.*?)</h2><p[^>]*>(.*?)</p></section><!--MPF:END-->',
                 re.S)


def count(a, word):
    m = re.search(r"(\d+) (?:is|are|has|have|was|were) " + word, a)
    return int(m.group(1)) if m else 0


def test_month_pdufa_faq():
    plant = os.environ.get("PLANT", "")
    today = eastern_today()
    bad, seen = [], 0
    for p in sorted(glob.glob(os.path.join(SITE, "calendar", "20[0-9][0-9]", "*", "index.html"))):
        month, year = os.path.basename(os.path.dirname(p)), os.path.basename(os.path.dirname(os.path.dirname(p)))
        if month.capitalize() not in M.MONTHS:
            continue
        doc = io.open(p, encoding="utf-8", errors="replace").read()
        if plant == "drop" and seen == 0 and '<a class="row"' in doc:
            doc = re.sub(r'<a class="row".*?</a>', "", doc, count=1, flags=re.S)
        rows = M.parse_rows(doc)
        if not rows:
            continue
        seen += 1
        rel = os.path.relpath(p, SITE)
        q = M.question(month.capitalize(), year)
        m = SEC.search(doc)
        if not m:
            bad.append(f"{rel}: no plain-sentence answer section; run build_month_pdufa_faq.py")
            continue
        h2, a = html.unescape(m.group(1)), html.unescape(m.group(2))
        if plant == "stale" and seen == 1:
            a = re.sub(r"^As of [A-Z][a-z]+ \d{1,2}, \d{4}", "As of "
                       + M.long_date(today - dt.timedelta(days=60)), a)
        if h2 != q:
            bad.append(f"{rel}: heading {h2!r}, expected {q!r}")
        fm = M.faq_script(doc)
        ents = []
        if fm:
            data = json.loads(fm.group(1))
            nodes = data.get("@graph", [data]) if isinstance(data, dict) else data
            faq = next((x for x in nodes if isinstance(x, dict) and x.get("@type") == "FAQPage"), {})
            ents = faq.get("mainEntity", [])
        if not ents or ents[0].get("name") != q:
            bad.append(f"{rel}: first FAQPage question is not {q!r}")
        elif ents[0].get("acceptedAnswer", {}).get("text") != a:
            bad.append(f"{rel}: FAQPage answer differs from the visible paragraph")
        dm = re.match(r"As of ([A-Z][a-z]+) (\d{1,2}), (\d{4}),", a)
        asof = dt.date(int(dm.group(3)), M.MONTHS.index(dm.group(1)), int(dm.group(2))) if dm and dm.group(1) in M.MONTHS else None
        if not asof or not (today - dt.timedelta(days=1) <= asof <= today):
            bad.append(f"{rel}: answer dated {asof}, not today or yesterday (Eastern {today})")
        n = len(rows)
        nw = sum(1 for r in rows if r["wd"])
        nd = sum(1 for r in rows if r["dec"] and not r["wd"])
        npend = n - nw - nd
        tm = re.search(r"lists (\d+) FDA decision dates? in", a)
        got = (int(tm.group(1)) if tm else -1, count(a, "awaiting"), count(a, "already been decided"), count(a, "withdrawn"))
        if got != (n, npend, nd, nw):
            bad.append(f"{rel}: answer counts (total, awaiting, decided, withdrawn) {got}, page rows {(n, npend, nd, nw)}")
        cm = re.search(r"(\d+) PDUFA dates? ·", doc)
        if cm and int(cm.group(1)) != n:
            bad.append(f"{rel}: count chip says {cm.group(1)}, page has {n} rows")
        for r in rows:
            for tk in r["tks"]:
                if not re.search(r"(?<![A-Z])" + re.escape(tk) + r"(?![A-Z])", a):
                    bad.append(f"{rel}: ticker {tk} not named in the answer")
    assert seen >= 6, f"only {seen} month pages with rows found"
    assert not bad, "month PDUFA answers are wrong:\n  " + "\n  ".join(bad[:30])


if __name__ == "__main__":
    test_month_pdufa_faq()
    print("OK month PDUFA answers")
