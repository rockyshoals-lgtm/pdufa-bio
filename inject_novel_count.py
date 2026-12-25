# -*- coding: utf-8 -*-
"""inject_novel_count.py -- the 2026 novel-drug count on /fda-approval-rate comes from the FDA's own list.

WHY (2026-12-25, OMW, on the search thread's PR 956): /fda-approval-rate opens with "The FDA's drug center (CDER) has
approved 61 novel drugs in 2026 through December 18, according to its Novel Drug Approvals for 2026 page (read
December 25, 2026)". Typed by hand, that count goes stale with the FDA's next approval. sync_novel_approvals.py already
reads CDER's "Novel Drug Approvals for 2026" table into _fda_novel_approvals.json every rebuild (a failed read keeps the
last good copy). This pass writes the count, the last approval's date and the day the list was read from that file
into every place the page states them:

  - "61 in 2026 through Dec 18" (description, og/twitter description)
  - "has approved 61 novel drugs in 2026 through December 18" and "(read December 25, 2026)" (opening sentence)
  - "2026: 61 through Dec 18" (the Commissioner table)

It changes nothing when the file's rows are not numbered 1..N for 2026 (a bad read never becomes a page figure), or
when the page carries none of these phrases. Runs after hold_size_figures.py, the last page writer that touches this
page. Guard: tests/test_novel_count_current.py.

    python inject_novel_count.py [--dry-run]
"""
import argparse
import datetime as dt
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "_fda_novel_approvals.json")
PAGE = os.path.join(HERE, "pdufa_site_src", "fda-approval-rate", "index.html")
MON = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)"
MONTH = r"(?:January|February|March|April|May|June|July|August|September|October|November|December)"


def facts(path=CACHE):
    """(year, count, last approval date, read date) from the cache, or None if it does not hold together."""
    try:
        d = json.load(io.open(path, encoding="utf-8"))
    except (OSError, ValueError):
        return None
    rows, year = d.get("rows") or [], int(d.get("year") or 0)
    if not rows or not year:
        return None
    try:
        nums = sorted(int(r["n"]) for r in rows)
        days = [dt.date.fromisoformat(str(r["date"])) for r in rows]
        read = dt.date.fromisoformat(str(d.get("read_at")))
    except (KeyError, TypeError, ValueError):
        return None
    if nums != list(range(1, len(rows) + 1)) or any(x.year != year for x in days):
        return None
    return year, len(rows), max(days), read


def short(day):
    return f"{day:%b} {day.day}"


def full(day):
    return f"{day:%B} {day.day}"


def apply(doc, f):
    year, n, last, read = f
    y = str(year)
    doc = re.sub(r"\b\d{1,3} in " + y + r" through " + MON + r" \d{1,2}\b", f"{n} in {y} through {short(last)}", doc)
    doc = re.sub(r"has approved \d{1,3} novel drugs in " + y + r" through " + MONTH + r" \d{1,2}\b",
                 f"has approved {n} novel drugs in {y} through {full(last)}", doc)
    doc = re.sub(r"(Novel Drug Approvals for " + y + r" page \(read )" + MONTH + r" \d{1,2}, \d{4}\)",
                 lambda m: m.group(1) + f"{full(read)}, {read.year})", doc)
    doc = re.sub(r"\b" + y + r": \d{1,3} through " + MON + r" \d{1,2}\b", f"{y}: {n} through {short(last)}", doc)
    return doc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    f = facts()
    if not f:
        print("::warning::inject_novel_count: _fda_novel_approvals.json does not hold together (rows not numbered "
              "1..N within the year, or unreadable); /fda-approval-rate left as it is")
        return
    if not os.path.exists(PAGE):
        print("inject_novel_count: no /fda-approval-rate page")
        return
    doc = io.open(PAGE, encoding="utf-8").read()
    new = apply(doc, f)
    print(f"inject_novel_count: {f[1]} novel drugs in {f[0]} through {f[2]} (list read {f[3]}); "
          f"{'changed' if new != doc else 'already current'}")
    if new != doc and not a.dry_run:
        io.open(PAGE, "w", encoding="utf-8", newline="").write(new)


if __name__ == "__main__":
    main()
