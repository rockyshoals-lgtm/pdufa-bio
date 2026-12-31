# -*- coding: utf-8 -*-
"""apply_1231c_passed.py -- OMW 2026-12-31 (ET): the 20 readout rows whose window ends in December 2026, or in a 2026
quarter, half or year, join the passed-windows list on /readouts at midnight ET tonight (Jan 1, 2027). The daily resolver
(resolve_past_readouts.py) checks such rows through FMP's press-release search, which answers 429 today, so each row was
read by hand instead.

For each row we read the company's own press releases and its SEC 8-K/6-K filings (EDGAR full-text search for the drug or
trial name, 8-K and 6-K, from 45 days before the window start, or from the company's own guidance when it was later,
through 2026-12-31) and, where the row has an NCT number, the ClinicalTrials.gov record (2026-12-31). No results release
for any of the 20 trials was found, so each row gets

    _d.resolution = {"state": "no_topline", "checked": "2026-12-31", "searched": "<what was read>"}

in the shape resolve_past_readouts.py writes. "reviewed" is NOT set, so the daily resolver re-checks every row when FMP
answers again and replaces the note if a release turns up (it keeps an existing resolution when a fetch fails; lines
~388-418). No /corrections entry: nothing published was wrong, and the note is first shown on Jan 1.

Rows (registry estimates, window December 2026; ClinicalTrials.gov: no results posted, active, not recruiting):
  readout_adct_2026-12-15  ADCT loncastuximab + acalabrutinib in CLL, NCT05971251 (sponsor University of Alabama at Birmingham)
  readout_agen_2026-12-15  AGEN balstilimab + vorbipiprant, NCT05205330 (sponsor Rottapharm Biotech)
  readout_bcda_2026-12-15  BCDA CardiALLO, NCT05925608
  readout_beam_2026-12-15  BEAM BEAM-201, NCT05885464
  readout_crdf_2026-12-15  CRDF onvansertib + paclitaxel in TNBC, NCT05383196 (sponsor-investigator at Dana-Farber)
  readout_supn_2026-12-15  SUPN BIS-001ER (huperzine A), NCT03474770
  readout_traw_2026-12-15  TRAW TRX-100 (tivoxavir marboxil), NCT07371650
  readout_aplm_2027-01-15  APLM vebreltinib (APL-101) + osimertinib, NCT04743505 (sponsor Washington University)
Rows (company-guided; last company statement in the Dec 31 sweep notes, r1231c/sweep.md):
  readout_cmpx_2026-12-31 CTX-10726 (later this year), readout_rgnx_2026-12-31 sura-vec ATMOSPHERE/ASCENT (Q4),
  readout_gpcr_2026-12-31 aleniglipron supplementary studies (Q4), readout_sndx_2026-12-31-revumenib NUP98r publication
  (Q4), readout_bhvn_2026-12-31 opakalim RISE 3 (2H), readout_oncy_2026-12-31 GOBLET Cohort 4 final results (Q4; the
  October 27, 2026 release gave "updated data from Cohort 4" and does not call them final), readout_alms_2026-12-31
  envudeucitinib Phase 2 two-year safety (4Q), readout_crsp_2026-12-31 CTX611 Phase 2 update (2H), readout_wve_2026-12-31
  WVE-006 600 mg cohort (Q4), readout_nams_2026-12-31 obicetrapib RUBENS (around year-end), readout_incy_2026-12-31
  povorcitinib asthma (by year-end), readout_bmy_2026-12-31-delocamten AURORA (2026).
Full notes: .task-notes/.../r1231c/passed.md. Facts only, not investment advice. RULE 1: dates are Eastern calendar days.

    python apply_1231c_passed.py [--dry-run]
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
DAY = "2026-12-31"          # the Eastern day the rows were read (fixed, so a rerun on Jan 1 writes the same note)
TAIL = "; read by hand 2026-12-31 (Eastern), no results release for this trial found"


def _reg(nct):
    return f"; ClinicalTrials.gov {nct} read 2026-12-31: no results posted"


ROWS = [
    ("readout_adct_2026-12-15", "ADCT",
     "ADC Therapeutics press releases Nov 4 to Dec 14, 2026 and SEC 8-K/6-K full-text search for loncastuximab with "
     "acalabrutinib, 2026-10-17 through 2026-12-31 (one hit, the Nov 4 ASH deck, no CLL data)" + _reg("NCT05971251")),
    ("readout_agen_2026-12-15", "AGEN",
     "Agenus press releases Oct 22 to Dec 5, 2026 and SEC 8-K/6-K full-text search for balstilimab, 2026-10-17 through "
     "2026-12-31 (no release on the vorbipiprant combination)" + _reg("NCT05205330")),
    ("readout_bcda_2026-12-15", "BCDA",
     "BioCardia press releases Oct 19 to Dec 22, 2026 and SEC 8-K full-text search for CardiALLO, 2026-10-17 through "
     "2026-12-31 (six 8-Ks; the Dec 22 update says funding is sought to complete the trial, no data)" + _reg("NCT05925608")),
    ("readout_beam_2026-12-15", "BEAM",
     "Beam press releases Oct 13 to Dec 17, 2026 and SEC 8-K/6-K full-text search for BEAM-201, 2026-10-17 through "
     "2026-12-31 (no hits)" + _reg("NCT05885464")),
    ("readout_crdf_2026-12-15", "CRDF",
     "Cardiff Oncology press releases Oct 21 to Dec 15, 2026 (the Dec 15 review names no TNBC or paclitaxel trial) and "
     "SEC 8-K/6-K full-text search for onvansertib, 2026-10-17 through 2026-12-31" + _reg("NCT05383196")),
    ("readout_supn_2026-12-15", "SUPN",
     "Supernus press releases Oct 19 to Dec 2, 2026 and SEC 8-K/6-K full-text search for BIS-001 and huperzine, "
     "2026-10-17 through 2026-12-31 (no hits)" + _reg("NCT03474770")),
    ("readout_traw_2026-12-15", "TRAW",
     "Traws Pharma releases Nov 12 to Dec 23, 2026 and SEC 8-K/6-K full-text search for tivoxavir, 2026-10-17 through "
     "2026-12-31 (Nov 12 and Nov 16 releases, no influenza-patient Phase 2a data)" + _reg("NCT07371650")),
    ("readout_aplm_2027-01-15", "APLM",
     "Apollomics SEC 6-K full-text search for vebreltinib, 2026-10-17 through 2026-12-31 (Nov 6 and Dec 7 6-Ks, no "
     "osimertinib combination data)" + _reg("NCT04743505")),
    ("readout_cmpx_2026-12-31", "CMPX",
     "Compass press releases Oct 14 to Nov 23, 2026 and SEC 8-K/6-K full-text search for CTX-10726, 2026-08-17 through "
     "2026-12-31 (one hit, the Nov 9 release that gave the guidance)"),
    ("readout_rgnx_2026-12-31", "RGNX",
     "REGENXBIO press releases Nov 3 to Dec 17, 2026 and SEC 8-K/6-K full-text search for ATMOSPHERE and ASCENT, "
     "2026-08-17 through 2026-12-31 (one hit, the Nov 5 release that gave the guidance)"),
    ("readout_gpcr_2026-12-31", "GPCR",
     "Structure press releases Sep 3 to Nov 9, 2026 and SEC 8-K/6-K full-text search for aleniglipron, 2026-08-17 "
     "through 2026-12-31 (Sep 8 and Nov 9 only)"),
    ("readout_sndx_2026-12-31-revumenib", "SNDX",
     "Syndax press releases Nov 2 to Dec 14, 2026, SEC 8-K/6-K full-text search for NUP98, 2026-08-17 through "
     "2026-12-31 (one hit, the Nov 2 release that gave the guidance), and PubMed for revumenib with NUP98 (entries since "
     "Aug 1, 2026: no paper of this dataset)"),
    ("readout_bhvn_2026-12-31", "BHVN",
     "Biohaven press releases Oct 8 to Dec 3, 2026 and SEC 8-K full-text search for RISE 3 with opakalim, 2026-05-17 "
     "through 2026-12-31 (latest, Dec 3: no topline, no timing)"),
    ("readout_oncy_2026-12-31", "ONCY",
     "Oncolytics press releases Oct 12 to Dec 10, 2026 and SEC 8-K full-text search for GOBLET, 2026-08-17 through "
     "2026-12-31 (the Oct 27 release gave updated Cohort 4 data and does not call them final; the Dec 10 update does "
     "not report final Cohort 4 results)"),
    ("readout_alms_2026-12-31", "ALMS",
     "Alumis press releases Oct 9 to Dec 9, 2026 and SEC 8-K full-text search for envudeucitinib, 2026-08-17 through "
     "2026-12-31 (Sep 1, Nov 12, Dec 9; no two-year Phase 2 safety data)"),
    ("readout_crsp_2026-12-31", "CRSP",
     "CRISPR Therapeutics press releases Oct 25 to Dec 13, 2026 and SEC 8-K full-text search for CTX611, 2026-05-17 "
     "through 2026-12-31 (Aug 3 and Nov 2 only)"),
    ("readout_wve_2026-12-31", "WVE",
     "Wave press releases Oct 20 to Nov 25, 2026 and SEC 8-K full-text search for WVE-006, 2026-08-17 through "
     "2026-12-31 (one hit, the Oct 27 filing that gave the guidance)"),
    ("readout_nams_2026-12-31", "NAMS",
     "NewAmsterdam press releases Nov 4 to Dec 4, 2026 and SEC 8-K full-text search for RUBENS, 2026-08-17 through "
     "2026-12-31 (Sep 29 and Nov 4 only), and for obicetrapib, 2026-11-05 through 2026-12-31 (no hits)"),
    ("readout_incy_2026-12-31", "INCY",
     "Incyte press releases Nov 4 to Dec 24, 2026 and SEC 8-K full-text search for povorcitinib with asthma, 2026-08-17 "
     "through 2026-12-31 (one hit, the Oct 29 release that gave the guidance)"),
    ("readout_bmy_2026-12-31-delocamten", "BMY",
     "Bristol Myers Squibb press releases Nov 19 to Dec 17, 2026 and SEC 8-K full-text search for delocamten, "
     "2025-11-17 through 2026-12-31 (the Jul 30 and Oct 29 results decks only)"),
]


# 2026-12-31 upkeep red team: three of the 20 notes would mislead, so they carry none until the OMW thread records what
# was released (the daily resolver still re-checks them). Each reason was read by the red team on Dec 31.
HELD = {
    "readout_alms_2026-12-31": "Alumis authors published 112-week Phase 2 extension safety results in the Journal of "
                               "Investigative Dermatology on Dec 24, 2026 (doi 10.1016/j.jid.2026.12.010): the guided data",
    "readout_oncy_2026-12-31": "the Oct 27, 2026 release gave updated Cohort 4 durability and survival data; a bare "
                               "'no topline found' would read as if nothing came out",
    "readout_beam_2026-12-15": "initial BEAM-201 data were presented at ASH 2024; a bare 'no topline found' would read "
                               "as if none ever came out",
}


def main():
    dry = "--dry-run" in sys.argv
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    by = {r["id"]: r for r in rows}
    n = 0
    for rid, tk, searched in ROWS:
        if rid in HELD:
            r = by.get(rid) or {}
            res = (r.get("_d") or {}).get("resolution") or {}
            # only this script's own note (its TAIL); apply_1231d_reported.py's hand-read notes stay
            if res.get("state") == "no_topline" and res.get("checked") == DAY and str(res.get("searched")).endswith(TAIL):
                del r["_d"]["resolution"]
                n += 1
                print(f"  {rid}: no-topline note taken off ({HELD[rid]})")
            continue
        r = by.get(rid)
        assert r is not None and r["t"] == tk and r.get("type") == "Readout", rid
        assert str(r.get("st")) in ("Estimated", "Guided"), (rid, r.get("st"))
        d = r.setdefault("_d", {})
        old = d.get("resolution") or {}
        if old.get("state") == "sponsor_release" or old.get("reviewed"):
            print(f"  {rid}: kept existing {old.get('state')} (found or reviewed resolution is never replaced)")
            continue
        res = {"state": "no_topline", "checked": DAY, "searched": searched + TAIL}
        if old != res:
            d["resolution"] = res
            n += 1
            print(f"  {rid}: resolution -> no_topline as of {DAY}")
    if dry:
        print(f"--dry-run: {n} row change(s)")
        return 0
    if n:
        io.open(DATASET, "w", encoding="utf-8", newline="").write(
            src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    print(f"done: {n} row change(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
