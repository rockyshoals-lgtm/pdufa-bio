# -*- coding: utf-8 -*-
"""apply_0101e_sweep.py -- OMW round 11 accuracy sweep, Jan 1, 2027 (read 2027-01-01 10:15-10:30 UTC = 5:15-5:30 AM ET =
2:15-2:30 AM PT; RULE 1). The site dates by the Eastern day (2027-01-01). Jan 1 is an SEC holiday: anything accepted
after 5:30 PM ET on Dec 31 or on Jan 1 is dated Jan 4, 2027 and was not searchable yet.

NO PUBLISHED FACT CHANGED, so there is no /corrections entry.

CHANGED (the "checked" day of a passed-window note, 11 rows):
  The 11 company-guided readout rows whose window ended in 2026 (Q4, second half, "later this year", "around year-end",
  "by year-end" or "2026") and that carry a no_topline note were re-read today. For each: SEC EDGAR full-text search of
  8-K and 6-K filings dated 2026-12-28 through 2027-01-01 for the drug or trial name (efts.sec.gov, read through
  WebFetch; 0 hits for every term except ONCY, whose one hit, the Dec 29 SITC Spring poster release, names neither
  GOBLET nor Cohort 4), plus a web search for the company's newest releases on the program. No results release, paper
  or conference report for any of the 11 trials was found, and no company gave new timing. Each row keeps
  state "no_topline" (the repo's pattern for a passed window, apply_1231c_passed.py), with checked moved from
  2026-12-31 to 2027-01-01 and one sentence added to "searched" saying what was read today. A row that already carries
  "reviewed" (ONCY) gets reviewed 2027-01-01 too, because the re-read was by hand. The /readouts passed-windows block
  then prints "No topline found as of 2027-01-01" for these rows.

  readout_cmpx_2026-12-31             Compass, CTX-10726 (later this year): EDGAR "CTX-10726" 0 hits
  readout_rgnx_2026-12-31             REGENXBIO, sura-vec ATMOSPHERE/ASCENT (Q4 2026): EDGAR "RGX-314", "sura-vec" 0 hits
  readout_gpcr_2026-12-31             Structure, aleniglipron supplementary studies (Q4 2026): EDGAR "aleniglipron" 0 hits
  readout_sndx_2026-12-31-revumenib   Syndax, NUP98r revumenib publication (Q4 2026): EDGAR "revumenib" 0 hits; PubMed
                                      (entry date from Dec 1, 2026): one review (Blood Rev, doi 10.1016/j.blre.2026.101451,
                                      Yale authors), not this dataset. The JCO SAVE paper (Syndax release Jun 11, 2026)
                                      predates the Nov 2 guidance. The Dec 14, 2026 ASH release carries NUP98r patients
                                      only pooled with NPM1m/KMT2Ar (abstracts #904, #905) and a single-center
                                      real-world poster (#3424, 5 R/R NUP98r patients), not a dedicated R/R NUP98r
                                      safety and efficacy publication (lead for the red team, as last round)
  readout_bhvn_2026-12-31             Biohaven, opakalim RISE 3 (second half of 2026): EDGAR "opakalim" 0 hits
  readout_oncy_2026-12-31             Oncolytics, GOBLET Cohort 4 final results (Q4 2026): EDGAR "GOBLET", "pelareorep":
                                      one hit, the Dec 29 SITC Spring poster release (posters Feb 24 and 25, 2027),
                                      which names neither GOBLET nor Cohort 4. The Oct 27, 2026 release (re-read on
                                      its Finviz copy) "announced updated data from Cohort 4" and does not call them
                                      final; the Oct 14 update said "Oncolytics expects to report final results from
                                      Cohort 4 in the fourth quarter of 2026."
  readout_crsp_2026-12-31             CRISPR, CTX611 Phase 2 update (second half of 2026): EDGAR "CTX611" 0 hits
  readout_wve_2026-12-31              Wave, WVE-006 600 mg multidose cohort (Q4 2026): EDGAR "WVE-006" 0 hits
  readout_nams_2026-12-31             NewAmsterdam, RUBENS (around year-end 2026): EDGAR "obicetrapib" 0 hits
  readout_incy_2026-12-31             Incyte, povorcitinib asthma (by year-end 2026): EDGAR "povorcitinib" 0 hits
  readout_bmy_2026-12-31-delocamten   BMS, delocamten AURORA (2026): EDGAR "delocamten" 0 hits

READ, NOT CHANGED (details in .task-notes/.../r0101e/sweep.md):
  - 38 open PDUFA rows with a goal date in Jan, Feb or Mar 2027: every source quote states the row's date; EDGAR
    full-text search of 8-K/6-K filed 2026-12-28 through 2027-01-01 for every drug name: only Cogent (Dec 30, the
    extension to Mar 30, 2027 already on the site). "PDUFA" in that window: Rafael (Dec 28, row already added),
    Cogent, Biofrontera (Dec 30, row already added). "complete response letter": 0.
  - FDA: Novel Drug Approvals 2026 current as of 12/21/2026 (ends No. 61 Lohypto 12/18); press announcements end
    Dec 18; CBER "What's New" newest 12/29 (Vivotif letter dated Dec 28, Bavarian Nordic, no US listing; ZENDDMYA
    Dec 21 already on the site). No approval or CRL on an open row. Savara MOLBREEVI (goal Nov 22, 2026): no action.
  - January 2027 guided readouts (JSPR, PRQR, TECX, IGC CALMA, TNGX, BCAX, PEPG, ONCY REO 033) and TGTX subcutaneous
    BRIUMVI: no result yet; company timing unchanged (ProQR Dec 9 release, Jasper Dec 8 8-K, IGC Nov 18 release).

Idempotent. Facts only, not investment advice.

    python apply_0101e_sweep.py [--dry-run]
"""
import io
import json
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # noqa: BLE001
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
DAY = "2027-01-01"     # Eastern day of the re-read (fixed, so a rerun writes the same)
WAS = "2026-12-31"
WEB = "and a web search of the company's newest releases on the program"

ROWS = [
    ("readout_cmpx_2026-12-31", "CMPX", 'for "CTX-10726" (no hits)'),
    ("readout_rgnx_2026-12-31", "RGNX", 'for "RGX-314" and "sura-vec" (no hits)'),
    ("readout_gpcr_2026-12-31", "GPCR", 'for "aleniglipron" (no hits)'),
    ("readout_sndx_2026-12-31-revumenib", "SNDX", 'for "revumenib" (no hits), PubMed entries since Dec 1, 2026 '
                                                  '(one review, not this dataset)'),
    ("readout_bhvn_2026-12-31", "BHVN", 'for "opakalim" (no hits)'),
    ("readout_oncy_2026-12-31", "ONCY", 'for "GOBLET" and "pelareorep" (one hit, the Dec 29 SITC Spring poster '
                                        'release, which names neither GOBLET nor Cohort 4)'),
    ("readout_crsp_2026-12-31", "CRSP", 'for "CTX611" (no hits)'),
    ("readout_wve_2026-12-31", "WVE", 'for "WVE-006" (no hits)'),
    ("readout_nams_2026-12-31", "NAMS", 'for "obicetrapib" (no hits)'),
    ("readout_incy_2026-12-31", "INCY", 'for "povorcitinib" (no hits)'),
    ("readout_bmy_2026-12-31-delocamten", "BMY", 'for "delocamten" (no hits)'),
]


def note(what):
    return (f"; re-read {DAY} (Eastern): SEC 8-K/6-K full-text search, 2026-12-28 through 2027-01-01, {what}, {WEB}; "
            "no results release for this trial found")


def main():
    dry = "--dry-run" in sys.argv
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    by = {r["id"]: r for r in rows}
    n = 0
    for rid, tk, what in ROWS:
        r = by.get(rid)
        assert r is not None and r["t"] == tk and r.get("type") == "Readout", rid
        res = (r.get("_d") or {}).get("resolution") or {}
        if r.get("st") != "Guided" or res.get("state") != "no_topline":
            print(f"  {rid}: skipped ({r.get('st')}, {res.get('state')}): a found or changed resolution is never replaced")
            continue
        add = note(what)
        if res.get("checked") == DAY and str(res.get("searched") or "").endswith(add):
            print(f"  {rid}: already checked {DAY}")
            continue
        assert res.get("checked") in (WAS, DAY), (rid, res.get("checked"))
        res["checked"] = DAY
        if res.get("reviewed"):
            res["reviewed"] = DAY
        s = str(res.get("searched") or "")
        if not s.endswith(add):
            res["searched"] = s + add
        n += 1
        print(f"  {rid}: no_topline checked {WAS} -> {DAY}")
    if dry:
        print(f"--dry-run: {n} change(s)")
        return 0
    if n:
        io.open(DATASET, "w", encoding="utf-8", newline="").write(
            src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    print(f"done: {n} change(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
