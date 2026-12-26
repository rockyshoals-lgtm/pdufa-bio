# -*- coding: utf-8 -*-
"""Decided /pdufa/ titles lead with the drug and the outcome, not the ticker.

2026-12-25 (SEO thread, from Bing AI Performance, 3 months to Dec 23): we are cited in 40-94% of Copilot answers to
"<drug> pdufa date" but only 7-19% of answers to "<drug> fda approval" (anitocel 14%, asundexian 15%, neladalkib
13%), the question readers ask once the FDA has acted. The tracker Bing ranks first for "anito-cel fda approval"
titles its page "Zenddmya (Anito-cel) FDA Approval for Multiple Myeloma"; ours read
"GILD FDA decision: ZENDDMYA (Anito-cel), Approved December 21, 2026". Same facts, ticker first.

This step rewrites only titles already in the decided form that mark_event_pages_decided.py,
fix_decided_event_meta.py and canonicalise_duplicate_event_pages.py write, using only the words already in them:
  "{TK} FDA decision: {drug}, Approved {Month D, YYYY}"          -> "{drug} FDA Approval: Approved {Mon D, YYYY} ({TK})"
  "{TK} FDA decision: {drug}, Approval announced {date}"         -> "{drug} FDA Approval Announced {date} ({TK})"
  "{TK} FDA decision: {drug}, Complete Response Letter {date}"   -> "{drug} FDA Decision: Complete Response Letter {date} ({TK})"
  "{TK} FDA decision: {drug}, CRL announced {date}"              -> "{drug} FDA Decision: CRL Announced {date} ({TK})"
The <title>, og:title, twitter:title and any JSON-LD string equal to the old title change together. Titles fit
title_fit.TITLE_LIMIT the usual way: " | pdufa.bio" goes first, then the full month name, then the drug's bracket.
Any other title is left as it is. decided_title.is_decided_title() reads both forms.
Runs after canonicalise_duplicate_event_pages.py in the rebuild.
"""
import glob
import html
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
sys.path.insert(0, HERE)
from title_fit import TITLE_LIMIT  # noqa: E402

OLD = re.compile(r"^(?P<tk>[A-Z][A-Z.]{0,7}(?: / [A-Z][A-Z.]{0,7})*) FDA decision: (?P<drug>.+), "
                 r"(?P<word>Approved|Approval announced|Complete Response Letter|CRL announced) "
                 r"(?P<day>[A-Z][a-z]+ \d{1,2}, \d{4})(?P<brand> \| pdufa\.bio)?$")
MON = {"January": "Jan", "February": "Feb", "March": "Mar", "April": "Apr", "May": "May", "June": "Jun",
       "July": "Jul", "August": "Aug", "September": "Sep", "October": "Oct", "November": "Nov", "December": "Dec"}
PHRASE = {"Approved": "FDA Approval: Approved", "Approval announced": "FDA Approval Announced",
          "Complete Response Letter": "FDA Decision: Complete Response Letter", "CRL announced": "FDA Decision: CRL Announced"}


def short_day(day):
    m, rest = day.split(" ", 1)
    return f"{MON.get(m, m)} {rest}"


def new_title(old):
    m = OLD.match(old)
    if not m:
        return None
    tk, drug, word, day = m.group("tk"), m.group("drug").strip(), m.group("word"), m.group("day")
    bare = re.sub(r"\s*\([^()]*\)\s*$", "", drug).strip() or drug
    forms = []
    for d in (drug, bare):
        for dy in (day, short_day(day)):
            forms += [f"{d} {PHRASE[word]} {dy} ({tk}) | pdufa.bio", f"{d} {PHRASE[word]} {dy} ({tk})"]
    for f in forms:
        if len(f) <= TITLE_LIMIT:
            return f
    return min(forms, key=len)


def convert(doc):
    tm = re.search(r"<title>(.*?)</title>", doc, re.S)
    if not tm:
        return doc, None
    old = html.unescape(tm.group(1).strip())
    new = new_title(old)
    if not new or new == old:
        return doc, None
    e_old, e_new = html.escape(old, quote=False), html.escape(new, quote=False)
    q_old, q_new = html.escape(old, quote=True), html.escape(new, quote=True)
    doc = doc.replace(f"<title>{tm.group(1)}</title>", f"<title>{e_new}</title>", 1)
    for a, b in ((f'content="{q_old}"', f'content="{q_new}"'), (f'content="{e_old}"', f'content="{q_new}"')):
        doc = doc.replace(a, b)
    for a, b in ((json_str(old), json_str(new)),):
        doc = doc.replace(a, b)
    return doc, (old, new)


def json_str(s):
    import json
    return json.dumps(s, ensure_ascii=False)


def main():
    n = 0
    for p in sorted(glob.glob(os.path.join(SITE, "pdufa", "*", "index.html"))):
        doc = io.open(p, encoding="utf-8", errors="replace").read()
        new, ch = convert(doc)
        if ch:
            io.open(p, "w", encoding="utf-8", newline="").write(new)
            n += 1
            if os.environ.get("VERBOSE"):
                print(f"  {os.path.basename(os.path.dirname(p))}: {ch[0]} -> {ch[1]}")
    print(f"answer_first_decided_titles: {n} decided /pdufa/ title(s) now lead with the drug and the outcome")
    return 0


if __name__ == "__main__":
    sys.exit(main())
