# -*- coding: utf-8 -*-
"""CI guard (2026-12-25, OMW): every 2026 novel-drug count /fda-approval-rate states is the count, last approval date
and read date in _fda_novel_approvals.json (the FDA's own list, read by sync_novel_approvals.py), as
inject_novel_count.py writes them. A page that states no such count passes (nothing to check).

Self-tests: the writer turns stale figures into the cache's, leaves a page with a bad cache untouched, and the check
fails on a stale count (PLANT=1 on the live page).

    python tests/test_novel_count_current.py
"""
import io
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import inject_novel_count as inc  # noqa: E402


def stale(doc, f):
    return inc.apply(doc, f) != doc


def main():
    bad = []
    # self-tests
    f = (2026, 61, inc.dt.date(2026, 12, 18), inc.dt.date(2026, 12, 25))
    old = ("approvals by year: 59 in 2026 through Dec 4, 46 in 2025 ... has approved 59 novel drugs in 2026 through "
           "December 4, according to its Novel Drug Approvals for 2026 page (read December 10, 2026) ... "
           "<b>2026: 59 through Dec 4</b>")
    want = ("approvals by year: 61 in 2026 through Dec 18, 46 in 2025 ... has approved 61 novel drugs in 2026 through "
            "December 18, according to its Novel Drug Approvals for 2026 page (read December 25, 2026) ... "
            "<b>2026: 61 through Dec 18</b>")
    if inc.apply(old, f) != want:
        bad.append(f"writer: got {inc.apply(old, f)!r}")
    if inc.apply(want, f) != want:
        bad.append("writer: not idempotent")
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "c.json")
        io.open(p, "w", encoding="utf-8").write(json.dumps(
            {"year": 2026, "read_at": "2026-12-25", "rows": [{"n": 1, "date": "2026-01-05"}, {"n": 3, "date": "2026-02-01"}]}))
        if inc.facts(p) is not None:
            bad.append("facts(): a list with a gap in its numbering was accepted")
    # the live page
    live = inc.facts()
    if live and os.path.exists(inc.PAGE):
        doc = io.open(inc.PAGE, encoding="utf-8").read()
        if os.environ.get("PLANT"):
            doc = doc.replace(f"{live[1]} in {live[0]} through", f"{live[1] - 1} in {live[0]} through")
            doc = doc.replace(f"{live[1]} novel drugs in {live[0]}", f"{live[1] - 1} novel drugs in {live[0]}")
            doc += f" {live[0]}: {live[1] - 1} through Jan 2"
        if stale(doc, live):
            bad.append(f"/fda-approval-rate states a 2026 novel-drug figure other than the FDA list's "
                       f"({live[1]} through {live[2]}, read {live[3]}); run inject_novel_count.py")
    if bad:
        print("FAIL --", "; ".join(bad))
        sys.exit(1)
    print("OK -- /fda-approval-rate's 2026 novel-drug count, last approval date and read date match "
          "_fda_novel_approvals.json (or the page states none).")


if __name__ == "__main__":
    main()
