# -*- coding: utf-8 -*-
"""apply_0102f_sweepA.py -- OMW accuracy sweep A: open rows dated May 1 through Aug 31, 2027 (idempotent).

Sources were opened with WebFetch on 2027-01-02 between about 04:00 and 05:00 UTC (Jan 1, 11:00 PM to midnight ET;
8:00 to 9:00 PM PT; RULE 1). The site dates by the Eastern day, which was still 2027-01-01; checks are stamped with
the Eastern day, as record_date_check.py does. Jan 1 is an SEC holiday: anything accepted after 5:30 PM ET on Dec 31
or on Jan 1 is dated Jan 4, 2027 and was not searchable yet. Facts only; not investment advice.

NO PUBLISHED FACT CHANGED, so there is no /corrections entry. Nothing was newly decided, moved, stopped or withdrawn.

CHANGED (_date_checks.json only: two rows re-read against a source newer than their last check):
  1. pdufa_cogt_2027-06-29 (Cogent, bezuclastinib in AdvSM, goal June 29, 2027; last check 2026-12-30, whose note
     said no filing after Nov 18 named bezuclastinib). Cogent 8-K filed Dec 30, 2026 (accession 0001193125-26-514026):
     "The PDUFA target action date is now March 30, 2027." That extension covers only the NonAdvSM NDA; the filing
     does not mention AdvSM or June 29, 2027. The AdvSM date stays as the Nov 5, 2026 8-K EX-99.1 states it
     ("AdvSM PDUFA target action date June 29, 2027").
     https://www.sec.gov/Archives/edgar/data/1622229/000119312526514026/d159866d8k.htm
  2. pdufa_camrf_cam2029_resub (Camurus, CAM2029 NDA resubmission, goal date not announced; last check 2026-12-28).
     Camurus press-release list read: newest items are "Change in number of shares and votes in Camurus"
     (30 December 2026) and the 23 December 2026 resubmission release ("The FDA will assign a new PDUFA target
     action date on acceptance of the resubmission."). No acceptance or goal date yet; the row stays a sort key.
     https://www.camurus.com/media/press-releases/2026/camurus-resubmits-nda-to-the-fda-for-cam2029-in-acromegaly-in-the-us/

READ, NOT CHANGED (details in .task-notes/.../r0102f/sweepA.md):
  - Scope: 34 PDUFA rows (26 day-dated goals May 1 to Aug 5, 2027; 3 second-quarter rows; 5 first-half or not yet
    announced sort keys), 136 company-guided readouts (105 first half of 2027, 21 second quarter, 10 third quarter),
    14 registry-estimated readouts (spot-checked 3 against ClinicalTrials.gov: NCT05025605 PCD 2027-07-31,
    NCT07104500 PCD 2027-07-01, NCT06935357 PCD 2027-05-31, all as on the site). No upcoming AdComm or device-decision
    row is dated in the window. Every PDUFA day row's source quote states its date (script check); the quarter,
    half and resubmission rows' quotes state their window or that no date is set.
  - SEC EDGAR full-text search, 8-K and 6-K, filed 2026-11-01 through 2027-01-04, 33 OR-batches of drug, code and
    trial names for all 170 PDUFA and guided rows: every hit was the row's own source, a filing the row's last check
    already covered, or a filing that does not touch the row (offerings, reverse splits, other programs). Hits read
    by hand: Cogent Dec 30 8-K (change 1), Clene Dec 23 8-K (offering; CNM-Au8 June 9, 2027 not affected),
    Karyopharm Dec 4 8-K (KPTIQ listing, already on the row). "clinical hold", "discontinue the", "terminated the",
    "strategic alternatives" 8-K/6-K Dec 15 to Jan 4: MacroGenics Dec 21 (lorigerlimab; the MGC028 name search
    returns no filing after Nov 13), no other company with a row in the window.
  - Resubmission rows: AbbVie trenibotE (Dec 22 resubmission), Disc bitopertin (Dec 23 resubmission), Camurus
    (change 2): no acceptance or goal date published. Novo denecimig: Novo's newest US news found (Dec 17, Glemway
    approval) does not mention denecimig; the H1 2027 sort key stands.
  - Company news lists (Dec 24 to Jan 1) for ABSI, BMEA, BOLT, CNTX, COYA, EQ, FDMT, JBIO, ARVN, AVBP, DNLI, IOVA:
    no release moves a window; Kodiak's Dec 15 PEAK result and Equillium's Dec 22 EQ504 timing are already recorded.
    The WebFetch hourly limit ended the company-page pass before the remaining tickers (listed in the notes).

    python apply_0102f_sweepA.py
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

COGT_URL = "https://www.sec.gov/Archives/edgar/data/1622229/000119312526514026/d159866d8k.htm"
CAMRF_URL = "https://www.camurus.com/media/press-releases/2026/camurus-resubmits-nda-to-the-fda-for-cam2029-in-acromegaly-in-the-us/"

CHECKS = [
    ("pdufa_cogt_2027-06-29", "CONFIRMED", COGT_URL,
     "Re-read 2027-01-02 ~04:20 UTC (Jan 1, 11:20 PM ET). Cogent 8-K filed Dec 30, 2026: \"The PDUFA target action "
     "date is now March 30, 2027.\" The extension is for the NonAdvSM NDA only; the filing does not mention AdvSM. "
     "The AdvSM goal of June 29, 2027 stands on the Nov 5, 2026 8-K EX-99.1."),
    ("pdufa_camrf_cam2029_resub", "CONFIRMED", CAMRF_URL,
     "Re-read 2027-01-02 ~04:25 UTC (Jan 1, 11:25 PM ET). Camurus press-release list: newest items are the Dec 30, "
     "2026 share-count notice and the Dec 23 resubmission release (\"The FDA will assign a new PDUFA target action "
     "date on acceptance of the resubmission.\"). No acceptance or goal date yet; row stays a sort key."),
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
