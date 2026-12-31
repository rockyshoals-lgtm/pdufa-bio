# -*- coding: utf-8 -*-
"""apply_1231d_reported.py -- OMW 2026-12-31 (ET): the three readout rows the PR 1040 red team held back from the
"No topline found" note (apply_1231c_passed.py HELD). Their windows pass at midnight ET tonight (Jan 1, 2027 = 9 PM
PT Dec 31; RULE 1). Each was read at its primary source on Dec 31, 2026 (Eastern) and decided as below.

readout_alms_2026-12-31  Alumis, envudeucitinib, guided "Long-term data: Phase 2, two-year safety data (4Q 2026)"
    (Alumis Q3 release, Nov 12, 2026). REPORTED. PubMed 43240788, J Invest Dermatol, epub Dec 24, 2026,
    doi 10.1016/j.jid.2026.12.010: "ENVUDEUCITINIB LONG-TERM SAFETY IN PLAQUE PSORIASIS: 112 WEEK RESULTS FROM PHASE 2
    EXTENSION STUDY." Five of its ten authors are at Alumis Inc., including the corresponding author (PubMed
    affiliations). 112 weeks of Phase 2 extension safety is the guided two-year Phase 2 safety data. Alumis issued no
    press release on it (its releases after Nov 12: Dec 9 NDA submission and reorganization, which does not mention
    it) and its publications page (read Dec 28) does not list it yet. PubMed carries no abstract, so no outcome is
    stated: the quote is the item's title. Recorded as _d.resolution state sponsor_release, kind "publication",
    reviewed 2026-12-31. Upkeep red team: a journal paper is not a company release, so kind "publication" prints
    "Published paper 2026-12-24" on /readouts, the month pages and the API, and "Results released" on the hubs and
    feeds; the row links the DOI. No
    readout_reported_manual.json entry (that file drives a release-day price reaction; a journal epub has no release
    time). No /corrections entry: nothing published was wrong (the no-topline note never went live).

readout_oncy_2026-12-31  Oncolytics, pelareorep + atezolizumab, GOBLET Cohort 4, guided "Oncolytics expects to report
    final results from Cohort 4 in the fourth quarter of 2026." (Oct 14, 2026 release). NOT the guided readout. The Oct
    27, 2026 release (GlobeNewswire, 09:30 ET) "today announced updated data from Cohort 4 of its Phase 1/2 GOBLET
    study" and says "Although median overall survival has not yet been reached"; it does not call the data final.
    Oncolytics' releases after it (IR news list read Dec 31: Nov 4, Nov 9, Nov 11, Dec 10, Dec 28, Dec 29) report no
    final Cohort 4 results, and the Dec 10 corporate update lists no Cohort 4 readout and gives no new timing (its
    anal cancer milestone is a new study to start in February 2027). The company's last timing for final results is
    therefore still Q4 2026, so the row stays as guided and gets:
      _d.interim_release = the Oct 27 release (readout_interim.py: every passed-window label then adds "interim data
          released Oct 27, 2026" with the release linked; Jasper BEACON precedent, apply_1225zf_interim_release.py);
      _d.resolution = no_topline, checked and reviewed 2026-12-31 (reviewed so the daily headline matcher cannot
          tie the Oct 27 "updated data" release to this "final results" row; an OMW sweep re-checks it by hand).
    Served on Jan 1: "No topline found as of 2026-12-31; interim data released Oct 27, 2026". No /corrections
    entry: nothing published was wrong.

readout_beam_2026-12-15  Beam, BEAM-201 (NCT05885464), month window December 2026. The date is the registry's
    estimated primary completion (ClinicalTrials.gov read Dec 31: Active, not recruiting, enrollment 5 actual,
    primary completion 2026-12 estimated, status last verified 2025-01, no results posted); the row is shown as
    "trial-estimate (not company-confirmed)" and Beam never guided it. Beam's Nov 5, 2024 release (09:00 ET)
    reported "Initial data as of a June 11, 2024, data cut in 3 patients treated with BEAM-201" ahead of ASH 2024
    poster 4838 (Dec 9, 2024). Beam's Oct 19, 2023 restructuring release: "Generate a focused clinical dataset for
    BEAM-201 for the treatment of T-ALL and seek potential partnership". SEC full-text search for "BEAM-201",
    2025-01-01 through 2026-12-31: only the Jan 13, 2025 8-K deck (a one-word mention, not in its pipeline table),
    the 10-K filed Feb 25, 2025 and its ARS copy; no 10-Q or later 10-K names it. Beam gave no completion or results
    timing of its own, so there is nothing to move the row to; the registry trial is named, which meets the site's
    bar for an estimated row (apply_1202_bare_estimates.py), so it stays, and gets:
      _d.interim_release = the Nov 5, 2024 release (initial data, before the window closed);
      _d.resolution = no_topline, checked 2026-12-31 (not reviewed: the daily resolver re-checks it, as for the
          other 1231c rows).
    Served on Jan 1: "No topline found as of 2026-12-31; interim data released Nov 5, 2024". No /corrections entry.

Idempotent. Outcome words are the sources' own; no outcome is inferred. Facts only, not investment advice.
Notes: .task-notes/cmsg_015VmLcJ9Lr2nV4JZZZ8DzU78LJ5xsQxcoz1UWA5S65du8/r1231c/reported.md

    python apply_1231d_reported.py [--dry-run]
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
DAY = "2026-12-31"   # the Eastern day the rows were read (fixed, so a rerun on Jan 1 writes the same)

ALMS_URL = "https://doi.org/10.1016/j.jid.2026.12.010"
ALMS_TITLE = ("ENVUDEUCITINIB LONG-TERM SAFETY IN PLAQUE PSORIASIS: 112 WEEK RESULTS FROM PHASE 2 EXTENSION STUDY.")
ONCY_URL = ("https://www.globenewswire.com/news-release/2026/10/27/3389148/0/en/oncolytics-biotech-reports-strong-"
            "durability-and-survival-data-in-anal-cancer-positioning-pelareorep-as-potential-backbone-immunotherapy-"
            "across-hpv-driven-cancers.html")
BEAM_URL = ("https://investors.beamtx.com/news-releases/news-release-details/"
            "beam-therapeutics-present-data-across-hematology-franchise")

RESOLUTION = {
    "readout_alms_2026-12-31": {
        "state": "sponsor_release", "kind": "publication", "date": "2026-12-24",
        "headline": ALMS_TITLE[:-1] + " (J Invest Dermatol)",
        "url": ALMS_URL,
        "quote": ALMS_TITLE,
        "checked": DAY, "reviewed": DAY,
        "basis": ("read by hand 2026-12-31: Journal of Investigative Dermatology item, epub Dec 24, 2026 (PubMed "
                  "43240788, doi 10.1016/j.jid.2026.12.010), five of ten authors at Alumis Inc. including the "
                  "corresponding author; its title reports 112-week Phase 2 extension safety results, the guided "
                  "Phase 2 two-year safety data. Alumis issued no press release on it; PubMed has no abstract, so no "
                  "outcome is stated"),
    },
    "readout_oncy_2026-12-31": {
        "state": "no_topline", "checked": DAY, "reviewed": DAY,
        "searched": ("Oncolytics press releases Oct 12 to Dec 29, 2026 (IR news list) and SEC 8-K full-text search "
                     "for GOBLET, 2026-08-17 through 2026-12-31: the Oct 27 release gave updated Cohort 4 data and "
                     "does not call them final; no later release reports final Cohort 4 results, and the Dec 10 "
                     "corporate update gives no Cohort 4 timing; read by hand 2026-12-31 (Eastern)"),
    },
    "readout_beam_2026-12-15": {
        "state": "no_topline", "checked": DAY,
        "searched": ("Beam press releases Oct 13 to Dec 17, 2026 and SEC full-text search for BEAM-201, 2025-01-01 "
                     "through 2026-12-31 (last named in the 10-K filed 2025-02-25; no 10-Q or later 10-K names it); "
                     "ClinicalTrials.gov NCT05885464 read 2026-12-31: no results posted, status last verified "
                     "2025-01; initial data were released Nov 5, 2024; read by hand 2026-12-31 (Eastern), no "
                     "completion results release found"),
    },
}

INTERIM = {
    "readout_oncy_2026-12-31": {
        "date": "2026-10-27", "url": ONCY_URL,
        "headline": ("Oncolytics Biotech® Reports Strong Durability and Survival Data in Anal Cancer, Positioning "
                     "Pelareorep as Potential Backbone Immunotherapy Across HPV-Driven Cancers"),
        "quote": "today announced updated data from Cohort 4 of its Phase 1/2 GOBLET study",
        "source": "Oncolytics release, San Diego, Oct 27, 2026, 09:30 ET (GlobeNewswire)",
        "checked": DAY,
    },
    "readout_beam_2026-12-15": {
        "date": "2024-11-05", "url": BEAM_URL,
        "headline": ("Beam Therapeutics to Present Data Across Hematology Franchise, Including First Clinical Data for "
                     "BEAM-101 in Sickle Cell Disease and ESCAPE Non-human Primate Data, at American Society of "
                     "Hematology (ASH) Annual Meeting"),
        "quote": "Initial data as of a June 11, 2024, data cut in 3 patients treated with BEAM-201",
        "source": "Beam release, Cambridge, Mass., Nov 5, 2024, 09:00 ET (ASH 2024 poster 4838, Dec 9, 2024)",
        "checked": DAY,
    },
}

EXPECT = {"readout_alms_2026-12-31": ("ALMS", "2026-12-31"), "readout_oncy_2026-12-31": ("ONCY", "2026-12-31"),
          "readout_beam_2026-12-15": ("BEAM", "2026-12-15")}


def main():
    dry = "--dry-run" in sys.argv
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    by = {r["id"]: r for r in rows}
    n = 0
    for rid, (tk, d) in EXPECT.items():
        r = by.get(rid)
        assert r is not None and r["t"] == tk and r.get("type") == "Readout" and r.get("d") == d, rid
        dd = r.setdefault("_d", {})
        old = dd.get("resolution") or {}
        if old.get("reviewed") and old.get("reviewed") != DAY:
            print(f"  {rid}: already hand-reviewed {old['reviewed']}, left as is")
            continue
        if old.get("state") == "sponsor_release" and RESOLUTION[rid]["state"] != "sponsor_release":
            print(f"  {rid}: a sponsor release was recorded since ({old.get('date')}), left as is")
            continue
        if old != RESOLUTION[rid]:
            dd["resolution"] = dict(RESOLUTION[rid])
            n += 1
            print(f"  {rid}: resolution -> {RESOLUTION[rid]['state']}")
        if rid in INTERIM and dd.get("interim_release") != INTERIM[rid]:
            dd["interim_release"] = dict(INTERIM[rid])
            n += 1
            print(f"  {rid}: interim_release -> {INTERIM[rid]['date']}")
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
