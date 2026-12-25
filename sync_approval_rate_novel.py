# -*- coding: utf-8 -*-
"""sync_approval_rate_novel.py -- /fda-approval-rate opens with the FDA's own count of novel drug approvals for the
current year, drawn from FDA_NOVEL in build_fda_approvals_months.py, so the page and the /fda-approvals year pages
always give the same figure, read on the same day.

WHY (2026-12-25, search thread; red team by the upkeep thread): the page is hand-maintained, and its opening and its
2026 row had the count typed in ("61 through Dec 18"), which goes stale the day the FDA adds an approval. FDA_NOVEL is
the one place the count is typed; bumping it there now updates both pages on the next rebuild.

Writes, between APRN markers, the opening sentence and the current year's row value. Idempotent. Runs in the rebuild
after build_fda_approvals_months.py. Guard: tests/test_approval_rate_novel.py.

    python sync_approval_rate_novel.py [--dry-run]
"""
import argparse
import datetime as dt
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build_fda_approvals_months import FDA_NOVEL  # noqa: E402

PAGE = os.path.join(HERE, "pdufa_site_src", "fda-approval-rate", "index.html")
LB, LE = "<!--APRN:LEDE:B-->", "<!--APRN:LEDE:E-->"
RB, RE_ = "<!--APRN:ROW:B-->", "<!--APRN:ROW:E-->"
# CDER counts before FDA_NOVEL's years, from the page's own chart (FDA CDER Novel Drug Approvals annual reports)
EARLIER = {2020: 53, 2021: 50, 2022: 37, 2023: 55, 2024: 50}


def long_day(iso):
    d = dt.date.fromisoformat(iso)
    return f"{d.strftime('%B')} {d.day}, {d.year}"


def short_day(iso):
    d = dt.date.fromisoformat(iso)
    return f"{d.strftime('%b')} {d.day}"


def texts():
    yr = max(FDA_NOVEL)
    f = FDA_NOVEL[yr]
    counts = dict(EARLIER)
    counts.update({y: v["n"] for y, v in FDA_NOVEL.items() if y != yr})
    prior = ", ".join(f"{counts[y]} in {y}" for y in sorted(counts, reverse=True))
    prior = prior.rsplit(", ", 1)
    prior = " and ".join(prior) if len(prior) == 2 else prior[0]
    lede = (f"The FDA's drug center (CDER) has approved {f['n']} novel drugs in {yr} through {long_day(f['through'])}, "
            f"according to its Novel Drug Approvals for {yr} page (read {long_day(f['read'])}), after {prior}. Below: "
            f"each year's count, which Commissioner led the FDA, and our own approval rate across review cycles. Facts "
            f"and official counts: never approval predictions.")
    row = f"{yr}: {f['n']} through {short_day(f['through'])}"
    return yr, f, lede, row


def apply(doc):
    yr, f, lede, row = texts()
    if LB not in doc:
        m = re.search(r"(The FDA's drug center \(CDER\) has approved[^<]*never approval predictions\.|How many novel drugs "
                      r"the FDA \(CDER\) approved each year since 2020[^<]*never approval predictions\.)", doc)
        if not m:
            raise SystemExit("fda-approval-rate: opening sentence not found")
        doc = doc[:m.start()] + LB + m.group(0) + LE + doc[m.end():]
    doc = re.sub(re.escape(LB) + r".*?" + re.escape(LE), lambda _m: LB + lede + LE, doc, count=1, flags=re.S)
    if RB not in doc:
        m = re.search(r"<b>" + str(yr) + r": [^<]*</b>", doc)
        if not m:
            raise SystemExit(f"fda-approval-rate: the {yr} row was not found")
        doc = doc[:m.start()] + "<b>" + RB + m.group(0)[3:-4] + RE_ + "</b>" + doc[m.end():]
    doc = re.sub(re.escape(RB) + r".*?" + re.escape(RE_), lambda _m: RB + row + RE_, doc, count=1, flags=re.S)
    return doc


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    doc = io.open(PAGE, encoding="utf-8").read()
    new = apply(doc)
    if new != doc and not a.dry_run:
        io.open(PAGE, "w", encoding="utf-8").write(new)
    yr, f, _, row = texts()
    print(f"/fda-approval-rate: {row} (FDA list read {f['read']})" + (" (dry run)" if a.dry_run else ""))


if __name__ == "__main__":
    main()
