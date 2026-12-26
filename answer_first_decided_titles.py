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

2026-12-25 (upkeep red team, second-run check): the steps that write the decided form (fix_decided_event_meta.py,
mark_event_pages_decided.py) read the old form, and on the next day's run they rewrote 16 new-form titles from their
own guesses (RPRX came out "(NUVL)", a duplicate title). So each converted page keeps its old title in a head marker,
<!--AFT:"..."-->, and `--restore`, the rebuild's first page step, puts the old title back before anything reads it.
Every other step then sees exactly what it saw before this change, and this step converts again at the end. A page
whose title no longer matches the stored conversion (rebuilt, or changed by hand) just loses the marker.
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


MARK = re.compile(r'<!--AFT:("(?:[^"\\]|\\.)*")-->')


def swap(doc, raw_title, old, new):
    """Every carrier of `old` (title, og/twitter title, JSON-LD strings) becomes `new`."""
    e_old, e_new = html.escape(old, quote=False), html.escape(new, quote=False)
    q_old, q_new = html.escape(old, quote=True), html.escape(new, quote=True)
    doc = doc.replace(f"<title>{raw_title}</title>", f"<title>{e_new}</title>", 1)
    for a, b in ((f'content="{q_old}"', f'content="{q_new}"'), (f'content="{e_old}"', f'content="{q_new}"')):
        doc = doc.replace(a, b)
    return doc.replace(json_str(old), json_str(new))


def convert(doc):
    if MARK.search(doc):
        return doc, None
    tm = re.search(r"<title>(.*?)</title>", doc, re.S)
    if not tm:
        return doc, None
    old = html.unescape(tm.group(1).strip())
    new = new_title(old)
    if not new or new == old:
        return doc, None
    doc = swap(doc, tm.group(1), old, new)
    doc = doc.replace(f"<title>{html.escape(new, quote=False)}</title>",
                      f"<title>{html.escape(new, quote=False)}</title><!--AFT:{marker_str(old)}-->", 1)
    return doc, (old, new)


def restore(doc):
    m = MARK.search(doc)
    if not m:
        return doc, None
    import json
    old = json.loads(m.group(1))
    doc = doc.replace(m.group(0), "", 1)
    tm = re.search(r"<title>(.*?)</title>", doc, re.S)
    cur = html.unescape(tm.group(1).strip()) if tm else ""
    new = new_title(old)
    if not tm or cur != new:
        return doc, ("marker dropped", cur)
    return swap(doc, tm.group(1), new, old), (new, old)


def marker_str(s):
    # JSON string with "--" and ">" escaped so it can never close the HTML comment
    return json_str(s).replace("--", "-\\u002d").replace(">", "\\u003e")


def json_str(s):
    import json
    return json.dumps(s, ensure_ascii=False)


def main():
    back = "--restore" in sys.argv
    n = 0
    for p in sorted(glob.glob(os.path.join(SITE, "pdufa", "*", "index.html"))):
        doc = io.open(p, encoding="utf-8", errors="replace").read()
        new, ch = (restore if back else convert)(doc)
        if ch:
            io.open(p, "w", encoding="utf-8", newline="").write(new)
            n += 1
            if os.environ.get("VERBOSE"):
                print(f"  {os.path.basename(os.path.dirname(p))}: {ch[0]} -> {ch[1]}")
    print(f"answer_first_decided_titles: {n} decided /pdufa/ title(s) "
          + ("restored to the form the decided-page steps read" if back else "now lead with the drug and the outcome"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
