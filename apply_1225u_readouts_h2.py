# -*- coding: utf-8 -*-
"""apply_1225u_readouts_h2.py -- readout rows whose windows end after June 30, 2027, checked at their sources.

OMW 2026-12-25 (read 2026-12-25 UTC; dates as the sources print them, RULE 1). All 413 readout rows the site shows as
upcoming with a window ending July 2027 or later were read against the sponsor's newest release, filing or deck, or the
ClinicalTrials.gov record. None had already reported or stopped. 397 held as they stood; 16 change here, and the
Bristol Myers Squibb delocamten row (window ending Dec 31, 2026) now cites a copy of its source that can be read.

  BMY  delocamten AURORA "2026": the bms.com PDF of BMS's Oct 29, 2026 deck now answers with a bot check; the same deck
       is EX-99.2 of BMS's 8-K of that day on sec.gov, where slide 5 lists "Delocamten (MYK-224) HFpEF (AURORA)" under
       "Key next wave early-stage data 2026". The row cites the SEC copy. Window unchanged.
  VSTM VS-7375 TARGET-D 101 mPDAC cohort initial data ("early 2027", 600 mg plus cetuximab): Verastem's Dec 15, 2026
       release puts "preliminary data for VS-7375 at 600 mg dose in combination with anti-EGFR therapy" in the ASCO GI
       late-breaking oral LBA537 on January 22, 2027, which the site already lists. The second listing is removed.
  ZLAB zoci epNEC topline: Zai Lab's 8-K of Nov 5, 2026 (EX-99.1) says "first half of 2027"; the row said 2027.
  KZIA paxalisib Stage IV TNBC: the second-half 2027 readout is the warrant-linked PFS milestone; Kazia's prospectus
       supplement of the same day (Aug 28, 2026) expects Phase 1b topline data in early 2027. The row now says so.
  ZBIO ZB021: Zenas's Nov 30, 2026 release names psoriatic arthritis and a Phase 2a start by mid-2027; it gives no
       data date, so the Nov 5 "data anticipated in 2027" stays the timing and the row notes the newer release.
  CALC Auxora: CalciMedica's Dec 3, 2026 release names the trial (CMZ-103, Phase 1b/2a) and CTEPH (Group 4 PH).
  SYRE SPY072 SKYLIGHT and BBIO FORTIFY ("late 2027 or early 2028"): site_windows.window_span now gives such a row's
       stated two-year window as its Event span, not 2028 alone.
  Indications from the source: VKTX (both VANQUISH trials), INBX HexAgon (HPV-positive oropharyngeal), ERAS (RAS-mutant
       solid tumors; the 2027 combination data name no tumor type), AVBP (combination data name no tumor type), NVO
       REIMAGINE SWITCH (type 2 diabetes, NCT07817251), and four registry-dated rows that showed none (AKBA, INBX,
       LLY, INCY), each from its ClinicalTrials.gov record.
Idempotent. Facts only, not investment advice.

    python apply_1225u_readouts_h2.py [--dry-run]
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
CORR = os.path.join(HERE, "_corrections.json")
DAY = "2026-12-25"

BMY_SEC = "https://www.sec.gov/Archives/edgar/data/14272/000001427226000022/q32026resultspresentatio.htm"
ZLAB_SEC = "https://www.sec.gov/Archives/edgar/data/1704292/000162828026070517/zlab-2026115x8kex991.htm"
ZBIO_SEC = "https://www.sec.gov/Archives/edgar/data/0001953926/000110465926132850/tm2630913d1_ex99-1.htm"
KZIA_SEC = "https://www.sec.gov/Archives/edgar/data/0001075880/000121390026095303/ea0303882-424b5_kazia.htm"
CALC_URL = ("https://finviz.com/news/429572/calcimedica-to-initiate-a-poc-phase-1b2a-trial-of-auxora-in-patients-"
            "with-group-4-pulmonary-hypertension-cteph")
VSTM_KEEP = "readout_vstm_2027-01-22"

RETIRE = {
    "readout_vstm_2027-12-31-vs7375": {"page": "/ticker/VSTM",
        "was": "Verastem's initial data from the TARGET-D 101 pancreatic cancer cohort testing VS-7375 600 mg with "
               "cetuximab were listed as a separate upcoming readout for early 2027.",
        "now": "Removed as a second listing of one readout. Verastem said on Dec 15, 2026 that its ASCO GI "
               "late-breaking oral (LBA537) on January 22, 2027 includes preliminary data for VS-7375 at 600 mg with "
               "anti-EGFR therapy; that January 22 row stays.",
        "src": "Verastem Oncology press releases, Nov 5 and Dec 15, 2026 (Business Wire)"},
}

EDITS = {
    "readout_bmy_2026-12-31-delocamten": {
        "source_url": BMY_SEC, "source": "company guidance (BMS Q3 2026 deck, 8-K EX-99.2, Oct 29, 2026)",
        "guided_form": "company presentation (8-K EX-99.2)",
        "source_note": ("Read 2026-12-25 on sec.gov: the bms.com PDF now answers with a bot check. Slide 5, "
                        "\"Significant data expected in 2026\u2026and beyond*\", lists \"Delocamten (MYK-224) HFpEF "
                        "(AURORA)\" under \"Key next wave early-stage data 2026\", with no reported date beside it.")},
    "readout_vktx_vanquish2_2026q3": {
        "indication": "Obesity (VANQUISH-1); obesity with type 2 diabetes (VANQUISH-2)",
        "indication_quote": "VANQUISH-1 in adults with obesity and VANQUISH-2 in adults with obesity and type 2 diabetes"},
    "readout_inbx_2027-12-31": {
        "indication": "HPV-positive oropharyngeal squamous cell carcinoma (head and neck)",
        "indication_quote": "approximately 50 additional HPV-positive Oropharyngeal Squamous Cell Carcinoma patients"},
    "readout_eras_2027-06-30-eras0015": {
        "indication": "RAS-mutant solid tumors (the 2027 combination data name no tumor type)"},
    "readout_avbp_2027-12-31": {
        "indication": "Solid tumors (the combination data name no tumor type; Phase 1 in advanced solid tumors)"},
    "readout_nvo_2027-12-31-cagrilinti-2": {
        "indication": "Type 2 diabetes (switch from semaglutide 1.0/2.0 mg to CagriSema; tolerability and safety)",
        "nct_stated_registry": "NCT07817251",
        "indication_note": ("Novo Nordisk's 6-K of Nov 4, 2026 lists REIMAGINE SWITCH under Diabetes; the matching "
                            "registry record (NCT07817251, Phase 3, switch regimens from semaglutide 1.0 and 2.0 mg) "
                            "enrolls people with type 2 diabetes.")},
    "readout_zbio_2027-12-31": {
        "indication": "Psoriatic arthritis",
        "trial": "Phase 2a proof-of-concept (planned start by mid-2027)",
        "newer_source": {"date": "2026-11-30", "url": ZBIO_SEC,
                         "quote": ("We plan to advance ZB021 into a Phase 2a proof-of-concept trial in patients with "
                                   "psoriatic arthritis by mid-2027."),
                         "note": "The Nov 30 release gives no date for the trial's data."}},
    "readout_calc_2027-12-31": {
        "indication": "Chronic thromboembolic pulmonary hypertension (CTEPH, Group 4 PH)",
        "trial": "Phase 1b/2a CMZ-103 (proof of concept)",
        "source_url": CALC_URL,
        "source": "company guidance (company release, Dec 3, 2026; read on a reprint)",
        "guided_filed": "2026-12-03",
        "guidance_text": ("The Company expects to dose the first patient in the trial in 1Q27 and have initial data in "
                          "mid-2027.")},
    "readout_kzia_2027-12-31": {
        "trial": "Phase 1b Stage IV TNBC study (PFS milestone)",
        "readout_described": "PFS milestone readout (linked to the Series A warrants)",
        "newer_source": {"date": "2026-08-28", "url": KZIA_SEC,
                         "quote": "We currently expect the PFS Milestone Date to occur in the second half of 2027.",
                         "note": ("The same prospectus supplement expects \u201ctopline data from our Phase 1b trial "
                                  "in advanced triple-negative breast cancer in early 2027\u201d.")}},
    "readout_akba_2026-07-15": {
        "indication": "Nonintubated acute respiratory distress syndrome (ARDS) from pathogen-associated lung injury",
        "registry_sponsor": ("Sponsor-investigator Paul Potnuru, UTHealth Houston; Akebia Therapeutics is listed as a "
                             "collaborator (ClinicalTrials.gov NCT07086755)")},
    "readout_inbx_2026-10-15": {
        "indication": "Locally advanced or metastatic solid tumors (Phase 1/2, with pembrolizumab combinations)"},
    "readout_lly_2027-12-15": {"indication": "Pediatric Crohn's disease"},
    "readout_incy_2026-08-15": {"indication": "Nonsegmental vitiligo in children (ruxolitinib cream)"},
}
NAMES = {
    "readout_kzia_2027-12-31": "paxalisib Phase 1b Stage IV TNBC study PFS milestone readout",
    "readout_calc_2027-12-31": "Auxora (zegocractin; CM4620) IV Phase 1b/2a CMZ-103 initial data",
}


def main():
    dry = "--dry-run" in sys.argv
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    by = {r["id"]: r for r in rows}
    n = 0
    for rid, kv in EDITS.items():
        r = by[rid]
        assert r.get("type") == "Readout", rid
        d = r.setdefault("_d", {})
        for k, v in kv.items():
            if d.get(k) != v:
                d[k] = v
                n += 1
        if kv.get("source_url") and r.get("url") != kv["source_url"]:
            r["url"] = kv["source_url"]
            n += 1
    for rid, nm in NAMES.items():
        if by[rid].get("name") != nm:
            by[rid]["name"] = nm
            n += 1
    r = by["readout_zlab_2027-12-31"]
    if r["d"] != "2027-06-30":
        d = r["_d"]
        d.setdefault("date_history", []).append(
            {"date": "2027-06-30", "changed": DAY,
             "why": "Zai Lab's 8-K of Nov 5, 2026 (EX-99.1) says \u201ctopline data expected in the first half of "
                    "2027\u201d; the row said 2027. Keyed on June 30, the window's last day."})
        r["d"] = "2027-06-30"
        d.update({"guided_precision": "half", "guided_window": "2027-H1", "guided_label": "first half of 2027",
                  "guided_form": "SEC filing (8-K EX-99.1)", "source_url": ZLAB_SEC, "source": "company guidance (SEC filing)",
                  "guidance_text": "with topline data expected in the first half of 2027"})
        r["url"] = ZLAB_SEC
        n += 1
    keep = by[VSTM_KEEP]["_d"]
    cov = ("Verastem, Dec 15, 2026: the presentation includes \u201cpreliminary data for VS-7375 at 600 mg dose in "
           "combination with anti-EGFR therapy\u201d (the TARGET-D 101 mPDAC cohort Verastem guided for early 2027 on "
           "Nov 5, 2026).")
    if keep.get("covers") != cov:
        keep["covers"] = cov
        n += 1
    gone = [rid for rid in RETIRE if rid in by]
    rows = [x for x in rows if x["id"] not in RETIRE]
    n += len(gone)
    corr = json.load(io.open(CORR, encoding="utf-8"))
    have = {(e.get("page"), e.get("was")) for e in corr["entries"]}
    nc = 0
    for f in RETIRE.values():
        if (f["page"], f["was"]) not in have:
            corr["entries"].append({"date": DAY, "page": f["page"], "was": f["was"], "now": f["now"], "source": f["src"]})
            nc += 1
    print(f"{n} change(s), {nc} correction(s)")
    if dry:
        return 0
    if n:
        io.open(DATASET, "w", encoding="utf-8", newline="").write(
            src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    if nc:
        io.open(CORR, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
