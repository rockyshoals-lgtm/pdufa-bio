# -*- coding: utf-8 -*-
"""apply_0101d_readouts.py -- five readout rows a red team flagged, checked against primary sources (OMW, Jan 1, 2027).

Pages were read with WebFetch on the Eastern day Jan 1, 2027 (fetch-tool stored copies noted where the tool gave one).
Quotes are the page's own words; " ... " joins fragments the fetch tool split.

1. readout_eikn_2027-12-31 (Eikon, TeLuRide-008): CHANGED (name only).
   Eikon Q3 2026 release, "MILLBRAE, Calif., Nov. 12, 2026 (GLOBE NEWSWIRE)",
   https://www.globenewswire.com/news-release/2026/11/12/3401358/0/en/eikon-therapeutics-reports-third-quarter-2026-financial-results-and-provides-clinical-updates.html
   : "The trial is actively enrolling, with a prespecified interim analysis for dose selection ... anticipated in the
   second half of 2027." The stored quote and window (2H 2027) were right, but the row's name was cut at
   "prespecified interim..." so no surface said the interim is for dose selection. The name now says it
   (the full combination stays in the program field). Window unchanged. One /corrections entry (/ticker/EIKN).

2. readout_zlab_2027-12-31-zocilurtat (Zai Lab, DLLEVATE): CHANGED (name and quote).
   Zai Lab 8-K exhibit 99.1, Nov 5, 2026 (Q3 2026 results),
   https://www.sec.gov/Archives/edgar/data/1704292/000162828026070517/zlab-2026115x8kex991.htm
   : "Registrational global Phase 3 DLLEVATE study evaluating zoci in 2L+ SCLC is ongoing, with a potential interim
   analysis in the second half of 2027" and "Complete enrollment in the global pivotal Phase 3 DLLEVATE study
   followed by a potential interim analysis ... in the second half of 2027." The interim is only "potential". The
   old name ("... DLLEVATE Potential Phase...") was cut on the site's lists to "... Phase 3 DLLEVATE", which read as
   a firm readout. The name now leads with "potential interim analysis", and the stored quote is the first
   sentence, whole (no "..."). Window (2H 2027) unchanged. One /corrections entry (/ticker/ZLAB).

3. readout_ints_2027-12-15 (Intensity, INVINCIBLE-3, NCT06263231): HELD, note only.
   ClinicalTrials.gov record (read through the registry connector, Jan 1, 2027): status RECRUITING, record verified
   2026-08, primary completion 2027-12 (estimated), completion 2028-12, enrollment 333 (estimated); the dataset's
   registry sync stores a last update of 2026-11-13. So the sponsor's registry estimate, the row's only basis, was
   kept after the restart and is still Dec 2027; the row shows it as a registry estimate, not company guidance.
   Intensity 8-K exhibit 99.1, November 5, 2026,
   https://www.sec.gov/Archives/edgar/data/0001567264/000156726426000068/ints20261105ex99120260930p.htm
   : "New patient enrollment activities resumed in the third quarter of 2026." and "In March 2025, the Company paused
   new site activations and patient enrollment due to funding constraints." The Q3 10-Q
   (https://www.sec.gov/Archives/edgar/data/0001567264/000156726426000066/intensity-20260930.htm) says "Prior to
   this pause, the trial had enrolled 21 patients." Neither gives any readout timing, so there is no company date
   to replace the registry's. A red_team note records this; nothing a reader sees changes.

4. Phase 3 in a row whose cited source does not say it. Three rows say Phase 3 in the name while the quoted source
   names no phase (all three are on /readouts/oncology's Phase 3 list). Each phase claim is now backed by a primary
   record stored in _d.phase_source (url, quote, checked); names unchanged, nothing a reader sees changes.
   * readout_pfe_2027-03-31 (MEVPRO-1) and readout_pfe_2027-12-31 (MEVPRO-2). Pfizer's prepared remarks and the Q3
     call transcript do not call either trial Phase 3. Pfizer's own ClinicalTrials.gov records do:
     NCT06551324, "A PHASE 3, RANDOMIZED, OPEN-LABEL STUDY OF PF-06821497 (MEVROMETOSTAT) IN COMBINATION WITH
     ENZALUTAMIDE ... (MEVPRO-1)" (phase PHASE3, sponsor Pfizer), and NCT06629779, "A PHASE 3, RANDOMIZED, DOUBLE
     BLIND, PLACEBO CONTROLLED STUDY OF PF-06821497 (MEVROMETOSTAT) WITH ENZALUTAMIDE IN METASTATIC CASTRATION
     RESISTANT PROSTATE CANCER (MEVPRO-2)" (phase PHASE3, sponsor Pfizer). The rows already name those records
     (nct_stated). Pfizer's release of April 23, 2025 (Pfizer IR) also says "a robust registrational program that
     includes two Phase 3 trials in mCRPC".
   * readout_regn_2027-12-31-linvoselta (Lynozyfic confirmatory trial). The Q3 2026 call quote says "our confirmatory
     trial of Lynozyfic monotherapy versus standard of care" with no phase. Regeneron's 10-K filed 2026-02-04,
     https://www.sec.gov/Archives/edgar/data/872589/000087258926000008/regn-20251231.htm : "Completed enrollment in
     Phase 3 confirmatory trial (LINKER-MM3) in relapsed/refractory multiple myeloma".
   * Checked, no change: readout_regn_2026-12-22-access1. Its release (GlobeNewswire, Dec. 22, 2026) says "the
     registrational Cohort B of the Phase 3 ACCESS-1 trial". The other Pfizer and Regeneron rows that say Phase 3
     (or Phase II/III) quote a source that says it.

5. readout_pfe_2027-12-31 (MEVPRO-2): CHANGED, window year 2027 -> Q4 2027 (date key Dec 31, 2027 unchanged).
   Pfizer Q3 2026 earnings call transcript on Pfizer IR (Nov 3, 2026),
   https://s206.q4cdn.com/795948973/files/content_files/PFE-USQ_Transcript_2026-11-03.pdf , Chris Boshoff (Pfizer's
   Chief Scientific Officer): "So MEVPRO-1 will now read out Q1 2027 and MEVPRO-2 Q3 2027." then "Just to correct,
   MEVPRO-2 is actually Q4 2027, the update in clinicaltrials.gov." Pfizer's own last word is Q4 2027; the row had
   widened it to the whole year. The registry record (NCT06629779) gives primary completion 2027-09-30
   (estimated); a readout follows primary completion, so Q4 2027 does not conflict with it. date_history entry;
   one /corrections entry (/ticker/PFE).

Idempotent. Facts only, not investment advice. RULE 1: dates are the companies' own calendar dates; the fix day is
the Eastern day, Jan 1, 2027.
"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
CORR = os.path.join(HERE, "_corrections.json")
DAY = "2027-01-01"
TAG = "2027-01-01 (0101d): "

EIKN_URL = ("https://www.globenewswire.com/news-release/2026/11/12/3401358/0/en/eikon-therapeutics-reports-third-"
            "quarter-2026-financial-results-and-provides-clinical-updates.html")
ZLAB_URL = "https://www.sec.gov/Archives/edgar/data/1704292/000162828026070517/zlab-2026115x8kex991.htm"
PFE_CALL = "https://s206.q4cdn.com/795948973/files/content_files/PFE-USQ_Transcript_2026-11-03.pdf"

NAMES = {
    "readout_eikn_2027-12-31": (
        "EIK1001 + pembrolizumab + chemotherapy Phase 2/3 TeLuRide-008 prespecified interim\u2026",
        "EIK1001 combination Phase 2/3 TeLuRide-008 interim analysis (dose selection)"),
    "readout_zlab_2027-12-31-zocilurtat": (
        "zocilurtatug pelitecan (zoci, DLL3 ADC) Global pivotal Phase 3 DLLEVATE Potential Phase\u2026",
        "zocilurtatug pelitecan (zoci) Phase 3 DLLEVATE potential interim analysis"),
}
FIELDS = {
    "readout_zlab_2027-12-31-zocilurtat": {
        "guidance_text": "Registrational global Phase 3 DLLEVATE study evaluating zoci in 2L+ SCLC is ongoing, with a "
                         "potential interim analysis in the second half of 2027",
    },
}
PHASE = {
    "readout_pfe_2027-03-31": {
        "url": "https://clinicaltrials.gov/study/NCT06551324",
        "quote": "A PHASE 3, RANDOMIZED, OPEN-LABEL STUDY OF PF-06821497 (MEVROMETOSTAT) IN COMBINATION WITH "
                 "ENZALUTAMIDE",
        "note": "Pfizer's registry record for MEVPRO-1 (phase PHASE3, sponsor Pfizer).",
        "checked": DAY,
    },
    "readout_pfe_2027-12-31": {
        "url": "https://clinicaltrials.gov/study/NCT06629779",
        "quote": "A PHASE 3, RANDOMIZED, DOUBLE BLIND, PLACEBO CONTROLLED STUDY OF PF-06821497 (MEVROMETOSTAT) WITH "
                 "ENZALUTAMIDE IN METASTATIC CASTRATION RESISTANT PROSTATE CANCER (MEVPRO-2)",
        "note": "Pfizer's registry record for MEVPRO-2 (phase PHASE3, sponsor Pfizer).",
        "checked": DAY,
    },
    "readout_regn_2027-12-31-linvoselta": {
        "url": "https://www.sec.gov/Archives/edgar/data/872589/000087258926000008/regn-20251231.htm",
        "quote": "Completed enrollment in Phase 3 confirmatory trial (LINKER-MM3) in relapsed/refractory multiple "
                 "myeloma",
        "note": "Regeneron 10-K filed 2026-02-04, clinical programs table, Lynozyfic row.",
        "checked": DAY,
    },
}
MEVPRO2 = "readout_pfe_2027-12-31"
MEVPRO2_FIELDS = {"guided_precision": "quarter", "guided_window": "2027-Q4", "guided_label": "Q4 2027"}

NOTES = {
    "readout_eikn_2027-12-31": TAG + "Eikon Q3 2026 release (Nov 12, 2026) re-read: \u201cThe trial is actively "
        "enrolling, with a prespecified interim analysis for dose selection\u201d, \u201canticipated in the second half "
        "of 2027.\u201d The name was cut before \u201cdose selection\u201d; it now says it. Window unchanged.",
    "readout_zlab_2027-12-31-zocilurtat": TAG + "Zai Lab 8-K Ex 99.1 (Nov 5, 2026) re-read: \u201cRegistrational "
        "global Phase 3 DLLEVATE study evaluating zoci in 2L+ SCLC is ongoing, with a potential interim analysis in "
        "the second half of 2027\u201d. The interim is only potential; the name now leads with that, and the quote "
        "is the whole sentence. Window unchanged.",
    "readout_ints_2027-12-15": TAG + "Registry re-read: NCT06263231 RECRUITING, verified 2026-08, primary completion "
        "2027-12 (estimated), enrollment 333 (estimated). Intensity 8-K Ex 99.1 (Nov 5, 2026): \u201cNew patient "
        "enrollment activities resumed in the third quarter of 2026.\u201d; Q3 10-Q: \u201cPrior to this pause, the "
        "trial had enrolled 21 patients.\u201d No company readout timing, so the registry estimate stays, shown as a "
        "registry estimate. Held.",
    "readout_pfe_2027-03-31": TAG + "The quoted remarks name no phase; Phase 3 is backed by Pfizer's registry record "
        "NCT06551324 (phase_source).",
    MEVPRO2: TAG + "Window set to Q4 2027, Pfizer's own corrected word on the Q3 call (Boshoff: \u201cJust to correct, "
        "MEVPRO-2 is actually Q4 2027, the update in clinicaltrials.gov.\u201d). Registry NCT06629779: primary "
        "completion 2027-09-30 (estimated), consistent with a Q4 readout. Phase 3 backed by that record "
        "(phase_source).",
    "readout_regn_2027-12-31-linvoselta": TAG + "The quoted call remark names no phase; Phase 3 is backed by "
        "Regeneron's 10-K filed 2026-02-04 (\u201cPhase 3 confirmatory trial (LINKER-MM3)\u201d, phase_source).",
}

CORRS = [
    {"date": DAY, "page": "/ticker/EIKN",
     "was": "Eikon's TeLuRide-008 readout (EIK1001 with pembrolizumab and chemotherapy, first-line stage 4 NSCLC, "
            "second half of 2027) was named \u201cprespecified interim\u2026\u201d, cut before what the interim is for.",
     "now": "It is named as Eikon describes it: a prespecified interim analysis for dose selection. The second half "
            "of 2027 is unchanged.",
     "source": EIKN_URL},
    {"date": DAY, "page": "/ticker/ZLAB",
     "was": "Zai Lab's DLLEVATE row (zocilurtatug pelitecan, small cell lung cancer, second line or later) showed on the site's "
            "lists as \u201c... Phase 3 DLLEVATE\u201d, which read as a firm readout in the second half of 2027.",
     "now": "It is named a potential interim analysis, as Zai Lab's filing says (\u201cwith a potential interim "
            "analysis in the second half of 2027\u201d). The window is unchanged.",
     "source": ZLAB_URL},
    {"date": DAY, "page": "/ticker/PFE",
     "was": "Pfizer's MEVPRO-2 readout (mevrometostat with enzalutamide, mCRPC) was listed for 2027, the whole year.",
     "now": "It is listed for Q4 2027, Pfizer's own corrected statement on its Q3 2026 call: \u201cJust to correct, "
            "MEVPRO-2 is actually Q4 2027\u201d.",
     "source": PFE_CALL},
]


def main():
    src = io.open(DATASET, encoding="utf-8").read()
    a, b = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[a:b])
    by = {r["id"]: r for r in rows}
    n = 0
    for rid in set(NAMES) | set(FIELDS) | set(PHASE) | set(NOTES) | {MEVPRO2}:
        if rid not in by:
            raise SystemExit(f"missing row {rid}")
    for rid, (old, new) in NAMES.items():
        r = by[rid]
        if r["name"] == old:
            r["name"] = new
            n += 1
        elif r["name"] != new:
            raise SystemExit(f"{rid}: name is {r['name']!r}; expected the old or new name")
    for rid, f in FIELDS.items():
        d = by[rid]["_d"]
        for k, v in f.items():
            if d.get(k) != v:
                d[k] = v
                n += 1
    for rid, ps in PHASE.items():
        d = by[rid]["_d"]
        if d.get("phase_source") != ps:
            d["phase_source"] = ps
            n += 1
    r = by[MEVPRO2]
    d = r["_d"]
    if r.get("d") != "2027-12-31":
        raise SystemExit(f"{MEVPRO2}: date is {r.get('d')}, not 2027-12-31")
    if d.get("guided_window") != "2027-Q4":
        d.setdefault("date_history", []).append(
            {"date": "2027-12-31", "changed": DAY,
             "why": "Pfizer's Q3 2026 call (transcript on Pfizer IR, Nov 3, 2026): \u201cJust to correct, MEVPRO-2 is "
                    "actually Q4 2027, the update in clinicaltrials.gov.\u201d Window was 2027 (the whole year), now "
                    "Q4 2027; date key unchanged."})
        d.update(MEVPRO2_FIELDS)
        r["dp"] = "quarter"
        r["dm"] = "2027-12"
        n += 1
    for rid, note in NOTES.items():
        d = by[rid]["_d"]
        old = d.get("red_team") or ""
        if not old.startswith(TAG):
            d["red_team"] = note + ((" " + old) if old else "")
            n += 1
    if n:
        out = src[:a] + json.dumps(rows, indent=1) + src[b:]
        io.open(DATASET, "w", encoding="utf-8", newline="").write(out)
    c = json.load(io.open(CORR, encoding="utf-8"))
    have = {(e.get("date"), e.get("page"), e.get("was")) for e in c["entries"]}
    add = [e for e in CORRS if (e["date"], e["page"], e["was"]) not in have]
    if add:
        c["entries"].extend(add)
        io.open(CORR, "w", encoding="utf-8", newline="").write(json.dumps(c, indent=1, ensure_ascii=False) + "\n")
    print(f"apply_0101d_readouts: {n} dataset change(s), {len(add)} correction(s) added")


if __name__ == "__main__":
    main()
