# -*- coding: utf-8 -*-
"""apply_0102e_sweep.py -- OMW round 12 accuracy sweep (idempotent).

Sources were opened with WebFetch on 2027-01-02 between about 04:00 and 04:20 UTC (Jan 1, 11:00 to 11:20 PM ET;
8:00 to 8:20 PM PT; RULE 1). The site dates by the Eastern day, which was still 2027-01-01; checks are stamped with
the Eastern day, as record_date_check.py does. Jan 1 is an SEC holiday: anything accepted after 5:30 PM ET on Dec 31
or on Jan 1 is dated Jan 4, 2027 and was not searchable yet. Facts only; not investment advice.

NO PUBLISHED FACT CHANGED, so there is no /corrections entry. Nothing was newly decided.

CHANGED (_date_checks.json only: two rows re-read against a source newer than their last check):
  1. readout_nvct_2027-06-30 (Nuvectis, NXP900 Phase 1b update, first half of 2027; last check 2026-12-24 on the
     Nov 4, 2026 release). Nuvectis release of Dec 31, 2026 (GLOBE NEWSWIRE, Fort Lee, NJ), read through its BioSpace
     press-release copy (GlobeNewswire refuses automated reads; not on EDGAR yet): "updates on the osimertinib and
     lorlatinib NXP900 combinations are expected in the first half of 2027." The row's window holds.
     https://www.biospace.com/press-releases/nuvectis-pharma-highlights-recent-pipeline-progress-and-outlines-2027-development-plans
  2. readout_igc_2027-01-31-calma (IGC Pharma, CALMA topline, "December 2026/January 2027"; last check 2026-12-30).
     IGC Form S-3 filed Dec 31, 2026 (accession 0001185185-26-006336): the company "anticipated reporting topline
     results during the December 2026/January 2027 timeframe" and "The trial remains ongoing". No results yet; the
     row's window holds.
     https://www.sec.gov/Archives/edgar/data/1326205/000118518526006336/igcs3122926.htm

READ, NOT CHANGED (details in .task-notes/.../r0102e/sweep.md):
  - 143 open rows dated Jan 2 through Apr 30, 2027 (50 PDUFA goal dates incl. 6 Q1 or month rows, 93 guided
    readouts); 22 registry-estimated readouts in the window follow ClinicalTrials.gov and were not re-read by hand.
    All 50 PDUFA source quotes state the row's date or window (script check). SEC EDGAR full-text search, all forms,
    filed 2026-12-20 through 2027-01-04, for every drug, code or trial name of the 143 rows (24 OR-batches): no
    filing moves a date, reports a result or records an FDA action; hits were row sources already on the site, S-3
    and proxy filings, and the Sanofi/Insmed merger proxy (DEFM14A Dec 28; ARIKAYCE goal Jan 28 not mentioned).
  - Broad EDGAR 8-K/6-K searches: "PDUFA" Dec 29-Jan 4 (2 hits: Cogent, Biofrontera, both on the site);
    "topline"/"top-line" Dec 15-Jan 4 (79 hits); "primary endpoint" Dec 15-Jan 4 (45 hits); "Food and Drug
    Administration" Dec 30-Jan 4 (16 hits). Every hit's company was matched to open rows dated in 2027; each match
    was the row's own source or predated the row's last check. Vicore Dec 30 6-K: share count only.
  - FDA: Novel Drug Approvals 2026 current as of 12/21/2026 (ends No. 61); press announcements end Dec 18; oncology
    approval notifications end Dec 21 (ZENDDMYA, on the site). No FDA action on an open row.
  - Goal dates passed Dec 15, 2026 through Jan 1, 2027: none still open (every December row is decided). Savara
    MOLBREEVI (goal Nov 22, 2026): no newer source than the Dec 31 check (EDGAR 0 hits; no FDA listing).
  - BioSpace press-release list Dec 30-31: Sarepta Dec 31 = inducement grants only; Nuvectis (changed above).

    python apply_0102e_sweep.py
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.chdir(HERE)
from record_date_check import load as dc_load, save as dc_save, record as dc_record, current_sig  # noqa: E402

P = os.path.join("pdufa_site_src", "api", "v1", "dataset.mjs")

NVCT_URL = ("https://www.biospace.com/press-releases/nuvectis-pharma-highlights-recent-pipeline-progress-and-outlines-"
            "2027-development-plans")
IGC_URL = "https://www.sec.gov/Archives/edgar/data/1326205/000118518526006336/igcs3122926.htm"

CHECKS = [
    ("readout_nvct_2027-06-30", "CONFIRMED", NVCT_URL,
     "Re-read 2027-01-02 ~04:10 UTC (Jan 1, 11:10 PM ET). Nuvectis Dec 31, 2026 release (GLOBE NEWSWIRE, read on its "
     "BioSpace copy): \"updates on the osimertinib and lorlatinib NXP900 combinations are expected in the first half "
     "of 2027.\" First half of 2027 holds."),
    ("readout_igc_2027-01-31-calma", "CONFIRMED", IGC_URL,
     "Re-read 2027-01-02 ~04:10 UTC (Jan 1, 11:10 PM ET). IGC Form S-3 filed Dec 31, 2026: the company \"anticipated "
     "reporting topline results during the December 2026/January 2027 timeframe\"; \"The trial remains ongoing\". No "
     "CALMA results release found; window holds."),
]


def main():
    src = io.open(P, encoding="utf-8", errors="replace").read()
    ids = {r.get("id") for r in json.loads(src[src.index("["):src.rindex("]") + 1])}
    dc = dc_load()
    nd, missing = 0, []
    for rid, verdict, url, note in CHECKS:
        if rid not in ids:
            missing.append(rid)
            continue
        cur = dc["checks"].get(rid) or {}
        if cur.get("source") == url and cur.get("verdict") == verdict and cur.get("note") == note \
                and cur.get("sig") == current_sig(rid):
            print(f"  {rid}: already recorded")
            continue
        prev = dict(cur)
        e = dc_record(dc, rid, verdict, url, note)
        if prev:
            pr = prev.get("prior") if str(prev.get("by", "")).startswith("auto re-check") else prev
            if pr:
                e["prior"] = pr
        nd += 1
        print(f"  {rid}: {verdict} {e['checked']}")
    if nd:
        dc_save(dc)
    if missing:
        print("rows not in the dataset (skipped): " + ", ".join(missing))
    print(f"done: {nd} check(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
