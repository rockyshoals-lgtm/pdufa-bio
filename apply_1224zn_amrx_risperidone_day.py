# -*- coding: utf-8 -*-
"""apply_1224zn_amrx_risperidone_day.py -- Amneal's risperidone ER injectable approval moves to the day the news traded.

OMW 2026-12-24 (Eastern). /fda-decision/AMRX-2025-09-04 measured the share move on the September 4, 2025 close and
called itself verified against Drugs@FDA ANDA 077953 with an action on September 11, 2025, while its own "Verified
against" line said that record was not matched to this decision. Each fact below was read at its source on 2026-12-24:

  Amneal release (GlobeNewswire, BRIDGEWATER, N.J., Sept. 04, 2025), shown on Nasdaq as published 4:01 PM EDT, a
  Thursday, after the 4:00 PM close: FDA approval of risperidone extended-release injectable suspension (12.5, 25, 37.5
  and 50 mg vials), referencing Risperdal Consta, for schizophrenia and for maintenance treatment of Bipolar I disorder.
  It gives no FDA action day and no application number.

The page moves to AMRX-2025-09-05, the first session after the news, gives no FDA action day (as PHAR-2026-02-02 does),
drops the unrelated ANDA 077953 verification, and measures the decision-day move on the September 5 close against the
September 4 close (_chart_pxcache.json: 9.62 vs 9.55; no new price calls).

    python build_decision_page.py --events decision_pages_2026_12_24_amrx_risperidone.json   (first)
    python apply_1224zn_amrx_risperidone_day.py
    sh finalize_decision_page.sh

Same machinery as apply_1224zb_rybelsus_day.py. Idempotent. Facts only, not investment advice. RULE 1: times as printed.
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import apply_1224zb_rybelsus_day as R  # noqa: E402

R.OLD, R.NEW, R.DAY, R.EVE = "AMRX-2025-09-04", "AMRX-2025-09-05", "2025-09-05", "2025-09-04"
R.FDA, R.ANN_DAY = None, "2025-09-04"
R.STUDY_FIX = {"asset": "Risperidone extended-release injectable suspension (generic of Risperdal Consta)",
               "indication": "Schizophrenia; maintenance treatment of Bipolar I disorder, alone or with lithium or valproate"}
SRC = "https://www.nasdaq.com/press-release/amneal-receives-us-fda-approval-risperidone-extended-release-injectable-suspension"
REASON = ("the FDA's action day is not stated: Amneal's release of September 4, 2025 does not give it or the application "
          "number")
R.B.MOVES = [dict(
    old=R.OLD, new=R.NEW,
    ann="2025-09-04, 4:01 PM ET, after the US close",
    src=SRC,
    why="Amneal announced the FDA's approval of its risperidone extended-release injectable suspension, a generic of "
        "Risperdal Consta, at 4:01 PM ET on September 4, 2025, after the US close. The decision now has its page on "
        "September 5, the first day Amneal's shares traded on the news, its decision-day move is measured on September 5, "
        "and it no longer cites Drugs@FDA ANDA 077953 (an action on September 11, 2025) as its verification, since nothing "
        "ties that record to this approval. The release gives no FDA action day, so the page gives none.",
    was="A decision page dated September 4, 2025 that gave that day as the FDA's decision date, measured the share move "
        "on the September 4 close, before the news came out, and called itself verified against Drugs@FDA ANDA 077953 "
        "with an action date of September 11, 2025.")]


def ledgers_after(dry):
    """The copied verification entry rests on ANDA 077953, which nothing ties to this approval: drop it. The archive
    records that the FDA's day is not stated (as for PHAR-2026-02-02)."""
    vp = os.path.join(HERE, "_decision_verification.json")
    v = json.load(io.open(vp, encoding="utf-8"))
    ch = v["results"].pop(R.NEW, None) is not None
    ap = os.path.join(HERE, "_fda_action_archive.json")
    a = json.load(io.open(ap, encoding="utf-8"))
    want = {"checked": "2026-12-24", "name": "Risperidone extended-release injectable suspension (Amneal)",
            "reason": REASON, "terms": ["risperidone"]}
    if a.get(R.NEW) != want:
        a[R.NEW] = want
        a.pop(R.OLD, None)
        ch = True
    if ch and not dry:
        io.open(vp, "w", encoding="utf-8", newline="").write(json.dumps(v, indent=1, ensure_ascii=False) + "\n")
        io.open(ap, "w", encoding="utf-8").write(json.dumps(dict(sorted(a.items())), indent=1, ensure_ascii=False) + "\n")
    print(f"{R.NEW}: verification {'updated' if ch else 'already current'}")


def patch_pages(dry):
    p = os.path.join(R.SITE, "fda-decision", R.NEW, "index.html")
    doc = io.open(p, encoding="utf-8").read()
    m = R.B.MOVES[0]
    new = doc
    for a in (f'<div class="kv"><span>Announced</span><b>{R.DAY}</b></div>',
              f'<div class="kv"><span>Announced</span><b>{R.ANN_DAY}</b></div>'):
        new = new.replace(a, f'<div class="kv"><span>Announced</span><b>{m["ann"]}</b></div>'
                             f'<div class="kv"><span>First US trading day</span><b>{R.DAY}</b></div>')
    # no FDA action day on record: say so, as PHAR-2026-02-02 does, with the announcement and the trading day after it
    k = f'<div class="kv"><span>FDA decision date</span><b>{R.DAY}</b></div>'
    if k in new:
        new = new.replace(k, '<div class="kv"><span>FDA decision date</span><b>not found in a public FDA record</b></div>'
                             f'<div class="kv"><span>Announced</span><b>{m["ann"]}</b></div>'
                             f'<div class="kv"><span>First US trading day</span><b>{R.DAY}</b></div>', 1)
    if new != doc and not dry:
        io.open(p, "w", encoding="utf-8", newline="").write(new)
    print(f"{R.NEW}: key facts {'patched' if new != doc else 'already current'}")


R.B.patch_pages = patch_pages

if __name__ == "__main__":
    dry = "--dry-run" in sys.argv
    R.B.main()
    ledgers_after(dry)
