# -*- coding: utf-8 -*-
"""CI guard: the "already approved" line on open applications (prior_approvals.py, _prior_approvals.json, 2027-01-01).

Fails when:
- a note has no FDA document behind it, or names a day that no source label or sentence carries twice over (each
  "FDA letter, <day>" label must be a day its text gives);
- a listed event page exists but its open application is no longer an original NDA or BLA (a supplement says it itself);
- a built event page carries the line without the open-application block, more than once, or with other words;
- a drug page with an open application and a note answers the approval question in other words.

    python tests/test_prior_approvals.py
"""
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
import prior_approvals as P  # noqa: E402

FDA = re.compile(r"^https://www\.(accessdata\.)?fda\.gov/")
ODDS = re.compile(r"\b(likely|unlikely|expected to be approved|odds|probab|chance|should be approved)\b", re.I)


def main():
    fails, seen = [], set()
    ns = P.notes()
    types = {os.path.basename(os.path.dirname(f)): x["application_type"] for f, (x, _) in G.open_rows(U.eastern_today()).items()}
    for n in ns:
        k = n["ingredient"]
        if not n["sources"] or not FDA.match(n["sources"][0]["url"]):
            fails.append(f"{k}: the first source is not an FDA document")
        for s in n["sources"]:
            m = re.search(r"letter, ([A-Z][a-z]+ \d{1,2}, \d{4})", s["label"])
            if m and m.group(1) not in n["text"]:
                fails.append(f"{k}: source dated {m.group(1)}, which the sentence does not give")
        if ODDS.search(" ".join((n["text"], n["now"], n["answer"]))):
            fails.append(f"{k}: speaks of the open application's outcome")
        if n["drugs"] and not n["answer"]:
            fails.append(f"{k}: a drug page is listed without a direct answer")
        for s in n["events"]:
            if s in seen:
                fails.append(f"{s}: listed twice")
            seen.add(s)
            if types.get(s, "NDA") not in ("NDA", "BLA"):
                fails.append(f"{s}: now a {types[s]}; a supplement states its own approval")
    want = {s: P.event_block(n) for n in ns for s in n["events"]}
    placed = 0
    root = os.path.join(P.SITE, "pdufa")
    for s in sorted(os.listdir(root)):
        f = os.path.join(root, s, "index.html")
        if not os.path.exists(f):
            continue
        doc = io.open(f, encoding="utf-8", errors="replace").read()
        got = re.findall(re.escape(P.B) + ".*?" + re.escape(P.E), doc, re.S)
        open_ = P.ANCHOR in doc
        if got and (not open_ or got != [want.get(s)]):
            fails.append(f"/pdufa/{s}: the line is stale, doubled or on a page with no open application")
        elif os.environ.get("GITHUB_ACTIONS") and open_ and s in want and not got:
            fails.append(f"/pdufa/{s}: the line is missing")
        placed += bool(got)
    for n in ns:
        for s in n["drugs"]:
            f = os.path.join(P.SITE, "drug", s, "index.html")
            if not os.path.exists(f):
                continue
            q, a = P.drug_answer(s)
            doc = io.open(f, encoding="utf-8", errors="replace").read()
            if json.dumps(q)[1:-1] in doc and a not in html.unescape(doc):
                fails.append(f"/drug/{s}: answers {q!r} in other words")
    for x in fails[:20]:
        print("  FAIL " + x)
    if fails:
        return 1
    print(f"OK -- {len(ns)} notes, each with an FDA document; {placed} built event page(s) carry their line.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
