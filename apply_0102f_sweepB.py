# -*- coding: utf-8 -*-
"""apply_0102f_sweepB.py -- OMW accuracy sweep B: open rows dated Sep 1 through Dec 31, 2027, and open 2027 rows
with no day (idempotent).

Sources were opened with WebFetch on 2027-01-02 between about 04:35 and 05:10 UTC (Jan 1, 11:35 PM to Jan 2,
12:10 AM ET; Jan 1, 8:35 to 9:10 PM PT; RULE 1). The checks are stamped with the Eastern day on which this script
runs (2027-01-02 after 05:00 UTC), as record_date_check.py does. Jan 1 is an SEC holiday: anything accepted after
5:30 PM ET on Dec 31 or on Jan 1 is dated Jan 4, 2027 and was not searchable yet. Facts only; not investment advice.

NO PUBLISHED FACT CHANGED, so there is no /corrections entry. Nothing was newly decided, moved, stopped or withdrawn.

CHANGED (_date_checks.json only):
  First recorded checks for five rows added by the Dec 30 and Jan 1 OMW sweeps that had no ledger entry yet, each
  re-read today against the company's own filing, plus one row re-read against a newer filing than its last check.

  1. readout_rlay_2027-12-31-reinspire (Relay, zovegalisib ReInspire Phase 2, "by the end of 2027"). Relay 8-K
     ex.99.1, "Cambridge, Mass. - December 14, 2026": "Relay Therapeutics anticipates topline data by the end of
     2027 to support a potential accelerated approval filing."
     https://www.sec.gov/Archives/edgar/data/1812364/000119312526495912/rlay-ex99_1.htm
  2. readout_cuvl_2027-12-31-cuv105 (Clinuvel, CUV105 final results, "in the middle of 2027"). Clinuvel 6-K ex.99.1,
     "Melbourne - 16 December 2026": "Final results from CUV105 are expected in the middle of 2027." EDGAR full text
     "CUV105", Dec 17, 2026 to Jan 4, 2027: no hits (the Dec 23 and Dec 31 Clinuvel 6-Ks do not name CUV105).
     https://www.sec.gov/Archives/edgar/data/1290877/000149315226056944/ex99-1.htm
  3. readout_okyo_2027-12-31-neptune (OKYO, urcosimod NEPTUNE Phase 3, "at the end of 2027"). OKYO 6-K ex.99.1,
     "LONDON and NEW YORK, NY, December 31, 2026": "We anticipate top line results from this trial at the end of
     2027." Same release: "Full enrolment is expected mid-2027."
     https://www.sec.gov/Archives/edgar/data/1849296/000149315226059057/ex99-1.htm
  4. readout_crdl_2027-12-31-maveric (Cardiol, MAVERIC Phase III, "in mid-2027"). Cardiol MD&A (6-K ex.99.2, dated
     November 12, 2026): "Topline results are anticipated in mid-2027, following completion of expanded enrollment
     and the required patient follow-up."
     https://www.sec.gov/Archives/edgar/data/1702123/000110465926126269/tm2629596d1_ex99-2.htm
  5. readout_prfx_2027-12-31-ocur2 (PRF Technologies, OcuRing-K OCUR-2 Phase 2, "in mid-2027"). 6-K ex.99.1,
     "Tel Aviv - December 9, 2026": "The trial is expected to enroll approximately 80 patients at six sites, with
     topline results expected in mid-2027."
     https://www.sec.gov/Archives/edgar/data/1801834/000117891326005608/exhibit_99-1.htm
  6. readout_ptix_2027-12-31 (Protagenic, PT00114 Phase 1/2a topline safety data, second half of 2027; last check
     2026-12-30 on the Nov 11 release). Re-read the Nov 11, 2026 8-K ex.99.1: "The Company expects topline safety
     data in the second half of 2027 and exploratory efficacy data in the first half of 2028." The newer Form S-1
     filed Dec 30, 2026 says "We expect to begin a Phase 2 study in the second quarter of 2027" and gives no topline
     timing; it does not contradict the row.
     https://www.sec.gov/Archives/edgar/data/1022899/000149315226052871/ex99-1.htm

READ, NOT CHANGED (details in .task-notes/.../r0102f/sweepB.md):
  - Scope: 354 open rows: 13 PDUFA (4 day-dated goals in September 2027: GOSS, XENE, DBVT, MLTX; 9 with no day:
    AZN Orpathys Q2, AZN Sone-Ve Q2, Zealand dasiglucagon Q2, AZN efzimfotase H1, NVO Mim8, and the IRON, ABBV, TLX
    and CAMRF resubmissions with no goal date), 324 company-guided readouts with a Q3, Q4, second-half, late,
    year-end or year-2027 window, 17 registry-estimated readouts dated Sep-Dec 2027 (3 spot-checked against
    ClinicalTrials.gov: NCT05556512 2027-10, NCT06983028 2027-11, NCT07071623 2027-10-18, all match). No upcoming
    AdComm or device-decision rows exist in the window.
  - Every guided row's source quote or ledger note states its window (script check; 18 quotes that state it in
    other words, such as "next year" in a 2026 filing, or hold only a headline were read against their ledger
    notes, which quote the window).
  - SEC EDGAR full-text search, all forms, filed Nov 1, 2026 to Jan 4, 2027, for the drug, code or trial names of
    all rows (about 300 names in OR-batches): every hit was a row's own source, a filing that predates the row's
    last check (Dec 24 to Dec 30), or a filing that restates the same timing. No filing moves a date, reports a
    result, stops a trial or records an FDA action on an in-scope row.
  - Kazia 424B3 prospectuses of Dec 31, 2026 tie the Series A warrants to "the data readout in Stage IV TNBC" and
    give no date; the row's 2H 2027 window (Kazia 6-K Nov 19, 2026) holds.
  - Regeneron release Dec 22, 2026 (ACCESS-1 Cohort B in PNH met its co-primary endpoints) names SIENNA in
    geographic atrophy without timing; readout_regn_2027-12-31 (GA exploratory cohort, early 2027) holds.
  - Resubmissions (Disc bitopertin Dec 23, AbbVie trenibotE Dec 22, Camurus CAM2029 Dec 22, Telix Zircaix Dec 15):
    no acceptance or PDUFA date announced yet (web search, EDGAR).

    python apply_0102f_sweepB.py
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
READ = "Re-read 2027-01-02 ~05:05 UTC (Jan 2, 12:05 AM ET). "

CHECKS = [
    ("readout_rlay_2027-12-31-reinspire", "CONFIRMED",
     "https://www.sec.gov/Archives/edgar/data/1812364/000119312526495912/rlay-ex99_1.htm",
     READ + "Relay 8-K ex.99.1 (Dec 14, 2026): \"Relay Therapeutics anticipates topline data by the end of 2027 to "
     "support a potential accelerated approval filing.\" No newer Relay filing names ReInspire (EDGAR full text)."),
    ("readout_cuvl_2027-12-31-cuv105", "CONFIRMED",
     "https://www.sec.gov/Archives/edgar/data/1290877/000149315226056944/ex99-1.htm",
     READ + "Clinuvel 6-K ex.99.1 (16 December 2026): \"Final results from CUV105 are expected in the middle of "
     "2027.\" EDGAR full text \"CUV105\", Dec 17, 2026 to Jan 4, 2027: no hits."),
    ("readout_okyo_2027-12-31-neptune", "CONFIRMED",
     "https://www.sec.gov/Archives/edgar/data/1849296/000149315226059057/ex99-1.htm",
     READ + "OKYO 6-K ex.99.1 (December 31, 2026): \"We anticipate top line results from this trial at the end of "
     "2027.\" Same release: \"Full enrolment is expected mid-2027.\""),
    ("readout_crdl_2027-12-31-maveric", "CONFIRMED",
     "https://www.sec.gov/Archives/edgar/data/1702123/000110465926126269/tm2629596d1_ex99-2.htm",
     READ + "Cardiol MD&A (dated November 12, 2026): \"Topline results are anticipated in mid-2027, following "
     "completion of expanded enrollment and the required patient follow-up.\""),
    ("readout_prfx_2027-12-31-ocur2", "CONFIRMED",
     "https://www.sec.gov/Archives/edgar/data/1801834/000117891326005608/exhibit_99-1.htm",
     READ + "PRF Technologies 6-K ex.99.1 (December 9, 2026): \"The trial is expected to enroll approximately 80 "
     "patients at six sites, with topline results expected in mid-2027.\""),
    ("readout_ptix_2027-12-31", "CONFIRMED",
     "https://www.sec.gov/Archives/edgar/data/1022899/000149315226052871/ex99-1.htm",
     READ + "Protagenic 8-K ex.99.1 (Nov 11, 2026): \"The Company expects topline safety data in the second half "
     "of 2027 and exploratory efficacy data in the first half of 2028.\" Newer Form S-1 (filed Dec 30, 2026): "
     "\"We expect to begin a Phase 2 study in the second quarter of 2027\"; it gives no topline timing."),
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
