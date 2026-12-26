# -*- coding: utf-8 -*-
"""apply_1226c_new_readouts.py -- 26 company-guided readouts for 2027 that were on no page.

OMW mining, 2026-12-26 (UTC; the machine clock is Pacific, sources' dates as printed). Sponsor releases and SEC filings
of Nov 9 to Dec 21, 2026 were searched for readout timing in 2027 and diffed against api/v1/dataset.mjs; every find was
then re-read blind at its primary source by a second reader. Only statements that promise data (topline, results, a
safety update, a data presentation) are added, each in the company's own words.

Left out: Summit HARMONi-3 (both cohorts) and Daré-style event-only wording ("events needed ... expected to be reached",
"interim analysis completed", DiaMedica ReMEDy2): an event is not a data release. Eloxx EXPRESS (first half of 2029),
City CITY-FXI Phase 2 (early 2028) and Entera EB613 (second half of 2028): not 2027. City's CITY-TFR2 investigator
trial in China (mid-2027 data): the Dec 12 release moved its dosing to early 2027 and did not restate the data timing.
Newron's three ENIGMA-TRS readouts (Q1, Q2, Q3 2027): Newron has no US listing.

Windows follow the site's convention (site_windows.py): a quarter is keyed to its last day; a first half to June 30
and a second half to December 31 (year precision, guided_precision half); "early", "mid", "late" and "by the end of"
2027 to December 31 (year precision); a window that starts in December 2026 keeps its stated span (guided_precision
window). Idempotent. Facts only, not investment advice.

    python apply_1226c_new_readouts.py [--dry-run]
"""
import datetime as dt
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402  (RULE 1)

DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
DAY = eastern_today().isoformat()
NOW = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

MLTX = "https://ir.moonlaketx.com/news-releases/news-release-details/moonlake-announces-pdufa-goal-date-its-biologics-license"
ELOX_FULL = ("The Company expects to report topline data from the 16-week placebo-controlled portion in mid-2027 and final "
             "32-week data by the end of 2027.")   # one sentence, two readouts: each row quotes its own part
ELOX = ("https://www.prnewswire.com/news-releases/eloxx-pharmaceuticals-reports-third-quarter-2026-financial-results-and-"
        "provides-business-update-302939970.html")
ADRX_Q3 = ("https://www.globenewswire.com/news-release/2026/11/12/3402192/0/en/adarx-reports-third-quarter-2026-financial-"
           "results-and-provides-business-updates.html")
CNSY = ("https://www.globenewswire.com/news-release/2026/11/13/3403001/0/en/cerenome-reports-third-quarter-2026-financial-"
        "results-and-business-highlights-featuring-reyobiq-respect-lm-data-and-cnside-commercial-and-reimbursement-"
        "progress.html")
CTY_ASH = ("https://www.globenewswire.com/news-release/2026/12/12/3420327/0/en/city-therapeutics-presents-phase-1-data-for-"
           "city-fxi-and-nonclinical-data-for-city-tfr2-at-ash.html")
CTY_Q3 = ("https://www.globenewswire.com/news-release/2026/11/23/3408223/0/en/city-therapeutics-reports-third-quarter-2026-"
          "financial-results-and-business-highlights.html")
PR, K8 = "press release", "8-K exhibit 99.1"
REL, SEC = "company guidance (company release)", "company guidance (SEC filing)"

# (id suffix, ticker, company, name, ta, program, trial, indication, window, label, form, filed, quote, url, source,
#  described)   window: "2027-Q1".."2027-Q4", "2027-H1", "2027-H2", "2027", or "YYYY-MM-DD..YYYY-MM-DD"
G = [
 ("2027-03-31-nomlabofusp-ole", "LRMR", "Larimar Therapeutics, Inc.", "nomlabofusp open label study safety update",
  "Neurology", "nomlabofusp", "Open label study", "Friedreich's ataxia", "2027-Q1", "Q1 2027", PR, "2026-11-16",
  "Open Label Study Safety Update: Q1 2027",
  "https://www.globenewswire.com/news-release/2026/11/16/3403379/0/en/larimar-therapeutics-reports-third-quarter-2026-"
  "financial-and-business-update.html", REL, "safety update"),
 ("2027-03-31-izar2-wk16", "MLTX", None, "sonelokimab Phase 3 IZAR-2 Week 16 topline (psoriatic arthritis)",
  "Immunology", "sonelokimab", "IZAR-2 (Phase 3)", "Psoriatic arthritis", "2027-Q1", "in Q1 2027", PR, "2026-12-15",
  "Expected to announce Week 16 topline results in Q1 2027", MLTX, REL, "Week 16 topline results"),
 ("2027-06-30-izar1-wk52", "MLTX", None, "sonelokimab Phase 3 IZAR-1 Week 52 topline (psoriatic arthritis)",
  "Immunology", "sonelokimab", "IZAR-1 (Phase 3)", "Psoriatic arthritis", "2027-Q2", "in Q2 2027", PR, "2026-12-15",
  "Expected to announce Week 52 topline results in Q2 2027", MLTX, REL, "Week 52 topline results"),
 ("2027-12-31-izar2-wk52", "MLTX", None, "sonelokimab Phase 3 IZAR-2 Week 52 topline (psoriatic arthritis)",
  "Immunology", "sonelokimab", "IZAR-2 (Phase 3)", "Psoriatic arthritis", "2027-Q4", "in Q4 2027", PR, "2026-12-15",
  "Expected to announce Week 52 topline results in Q4 2027", MLTX, REL, "Week 52 topline results"),
 ("2027-12-31-polaris", "MLTX", None, "sonelokimab Phase 2 P-OLARIS results", "Immunology", "sonelokimab",
  "P-OLARIS (Phase 2)", "Psoriatic arthritis", "2027", "in early 2027", PR, "2026-12-15",
  "Expected to announce results from the P-OLARIS trial in early 2027", MLTX, REL, "results"),
 ("2027-12-31-vela-ole", "MLTX", None, "sonelokimab VELA open-label extension 1-year data (hidradenitis suppurativa)",
  "Immunology", "sonelokimab", "VELA open-label extension (Phase 3)", "Hidradenitis suppurativa", "2027-H2",
  "in H2 2027", PR, "2026-12-15", "Expected presentation of 1-year VELA open-label extension (OLE) data in H2 2027",
  MLTX, REL, "1-year open-label extension data (presentation)"),
 ("2027-03-31-subq-briumvi", "TGTX", "TG Therapeutics, Inc.", "subcutaneous BRIUMVI Phase 3 topline",
  "Neurology", "BRIUMVI (ublituximab), subcutaneous", "Phase 3", "Relapsing multiple sclerosis",
  "2026-12-01..2027-03-31", "by year-end 2026 or early 2027", K8, "2026-11-09",
  "Top-line Phase 3 data are expected by year-end 2026 or early 2027.",
  "https://www.sec.gov/Archives/edgar/data/1001316/000162828026071870/q3-26earningsprxexx991.htm", SEC,
  "topline Phase 3 data"),
 ("2027-03-31-nu3", "LABT", "Lakewood-Amedex Biotherapeutics Inc.", "Nu-3 topical gel Phase 2a topline",
  "Infectious Disease", "Nu-3", "Phase 2a dose-finding study", "Mildly infected diabetic foot ulcers", "2027-Q1",
  "in the first quarter of 2027", PR, "2026-09-24",
  "Topline data from the Phase 2a study are expected in the first quarter of 2027.",
  "https://www.prnewswire.com/news-releases/lakewood-amedex-biotherapeutics-announces-first-patient-dosed-in-phase-2a-"
  "clinical-trial-of-nu-3-for-infected-diabetic-foot-ulcers-302888387.html", REL, "topline data"),
 ("2027-01-31-calma", "IGC", "IGC Pharma, Inc.", "IGC-AD1 Phase 2 CALMA topline (agitation in Alzheimer's dementia)",
  "Neurology", "IGC-AD1", "CALMA (Phase 2)", "Agitation in Alzheimer's dementia", "2026-12-01..2027-01-31",
  "during the December 2026/January 2027 timeframe", PR, "2026-11-18",
  "The Company anticipates reporting topline results during the December 2026/January 2027 timeframe, subject to "
  "clinical trial and data-management uncertainties.",
  "https://www.accessnewswire.com/newsroom/en/biotechnology/igc-pharma-completes-dosing-in-phase-2-calma-trial-of-igc-"
  "ad1-for-agitation-in-alzhei-1253231", REL, "topline results"),
 ("2027-12-31-sunrise-fa2", "LXEO", None, "LX2006 SUNRISE-FA 2 topline (Friedreich ataxia cardiomyopathy)",
  "Rare Disease", "LX2006", "SUNRISE-FA 2 (pivotal)", "Friedreich ataxia cardiomyopathy", "2027-H2",
  "in the second half of 2027", "8-K exhibit 99.3 (corporate presentation)", "2026-11-16",
  "Expect topline data in the second half of 2027 and a potential BLA filing in the first half of 2028",
  "https://www.sec.gov/Archives/edgar/data/1907108/000119312526462015/lxeo-ex99_3.htm", SEC, "topline data"),
 ("2027-12-31-opgx-lca5", "IRD", None, "OPGx-LCA5 registrational Phase 3 six-month efficacy topline",
  "Ophthalmology", "OPGx-LCA5", "Registrational Phase 3", "LCA5-associated inherited retinal disease", "2027",
  "by the end of 2027", PR, "2026-12-17",
  "The Company remains on track to report topline six-month efficacy data by the end of 2027.",
  "https://www.globenewswire.com/news-release/2026/12/17/3423388/0/en/opus-genetics-announces-first-participant-dosed-"
  "in-registrational-phase-3-trial-of-opgx-lca5-for-lca5-associated-inherited-retinal-disease.html", REL,
  "topline six-month efficacy data"),
 ("2027-12-31-dreamzz", "IXHL", None, "IHL-42X Phase 2 DReAMzz topline (obstructive sleep apnea)", "Other",
  "IHL-42X", "DReAMzz (Phase 2)", "Obstructive sleep apnea", "2027", "in mid-2027", PR, "2026-12-16",
  "The study remains on track to deliver topline results in mid-2027.",
  "https://www.globenewswire.com/news-release/2026/12/16/3422540/0/en/incannex-healthcare-reports-significant-"
  "clinical-and-corporate-progress-in-2026-and-outlines-priorities-for-2027.html", REL, "topline results"),
 ("2027-12-31-neutralize-aki", "ICU", "SeaStar Medical Holding Corp.",
  "Selective Cytopheretic Device NEUTRALIZE-AKI pivotal topline (device)", "Nephrology",
  "Selective Cytopheretic Device (medical device)", "NEUTRALIZE-AKI (pivotal device trial)", "Acute kidney injury",
  "2027", "by year-end 2027", PR, "2026-12-21",
  "The Company continues to anticipate complete enrollment by mid-year 2027 with topline results from the pivotal "
  "trial by year-end 2027.",
  "https://globenewswire.com/news-release/2026/12/21/3425122/0/en/seastar-medical-achieves-80-enrollment-in-"
  "neutralize-aki-pivotal-trial-for-acute-kidney-injury-aki.html", REL, "pivotal topline results"),
 ("2027-12-31-exact-16wk", "ELOX", "Eloxx Pharmaceuticals, Inc.", "exaluren Phase 2b EXACT 16-week topline (Alport syndrome)",
  "Nephrology", "exaluren", "EXACT (Phase 2b, NCT07523581)", "Nonsense mutation Alport syndrome", "2027",
  "in mid-2027", PR, "2026-11-16",
  "The Company expects to report topline data from the 16-week placebo-controlled portion in mid-2027", ELOX, REL, "16-week placebo-controlled topline data"),
 ("2027-12-31-exact-32wk", "ELOX", "Eloxx Pharmaceuticals, Inc.", "exaluren Phase 2b EXACT final 32-week data (Alport syndrome)",
  "Nephrology", "exaluren", "EXACT (Phase 2b, NCT07523581)", "Nonsense mutation Alport syndrome", "2027",
  "by the end of 2027", PR, "2026-11-16",
  "final 32-week data by the end of 2027.", ELOX, REL, "final 32-week data"),
 ("2027-12-31-stop-hae", "ADRX", "ADARx Pharmaceuticals", "onvuzosiran Phase 3 STOP-HAE topline (hereditary angioedema)",
  "Immunology", "onvuzosiran", "STOP-HAE (Phase 3)", "Hereditary angioedema", "2027-H2", "in the second half of 2027",
  PR, "2026-12-21", "Topline data from the STOP-HAE trial are anticipated in the second half of 2027.",
  "https://www.globenewswire.com/news-release/2026/12/21/3425011/0/en/adarx-completes-enrollment-in-phase-3-clinical-"
  "trial-for-onvuzosiran-in-hereditary-angioedema.html", REL, "topline data"),
 ("2027-12-31-agazisiran-igan-9mo", "ADRX", "ADARx Pharmaceuticals",
  "agazisiran Phase 2 IgAN 9-month UPCR reduction data", "Nephrology", "agazisiran", "Phase 2", "IgA nephropathy",
  "2027", "mid-2027", PR, "2026-11-12", "IgAN - mid-2027 (9-month UPCR reduction data)", ADRX_Q3, REL,
  "9-month UPCR reduction data"),
 ("2027-12-31-agazisiran-igan-1yr", "ADRX", "ADARx Pharmaceuticals",
  "agazisiran Phase 2 IgAN 1-year eGFR stabilization data", "Nephrology", "agazisiran", "Phase 2", "IgA nephropathy",
  "2027-H2", "2H 2027", PR, "2026-11-12", "2H 2027 (1-year eGFR stabilization data)", ADRX_Q3, REL,
  "1-year eGFR stabilization data"),
 ("2027-12-31-agazisiran-c3g", "ADRX", "ADARx Pharmaceuticals", "agazisiran Phase 2 C3G data", "Nephrology",
  "agazisiran", "Phase 2", "C3 glomerulopathy", "2027-H2", "2H 2027", PR, "2026-11-12", "C3G - 2H 2027", ADRX_Q3, REL,
  "Phase 2 data"),
 ("2027-12-31-agazisiran-pnh", "ADRX", "ADARx Pharmaceuticals", "agazisiran Phase 2 PNH data", "Hematology",
  "agazisiran", "Phase 2", "Paroxysmal nocturnal hemoglobinuria", "2027-H2", "2H 2027", PR, "2026-11-12",
  "PNH - 2H 2027", ADRX_Q3, REL, "Phase 2 data"),
 ("2027-12-31-respect-gbm", "CNSY", "Cerenome", "REYOBIQ (rhenium Re-186 obisbemeda) Phase 2 ReSPECT-GBM topline",
  "Oncology", "REYOBIQ (rhenium Re-186 obisbemeda)", "ReSPECT-GBM (Phase 2)", "Recurrent glioblastoma", "2027",
  "in mid-2027", PR, "2026-11-13",
  "Cerenome expects topline data in mid-2027 following additional patient follow-up, and plans to hold an End-of-Phase "
  "2 meeting with the FDA thereafter.", CNSY, REL, "topline data"),
 ("2027-12-31-respect-lm", "CNSY", "Cerenome", "REYOBIQ (rhenium Re-186 obisbemeda) ReSPECT-LM multi-dose topline",
  "Oncology", "REYOBIQ (rhenium Re-186 obisbemeda)", "ReSPECT-LM multi-dose study", "Leptomeningeal metastases",
  "2027", "mid-2027", PR, "2026-11-13",
  "Continue dose escalation in LM Multi-dose study and follow patients in ReSPECT-GBM for the anticipated mid-2027 "
  "topline readouts from both trials.", CNSY, REL, "topline readout"),
 ("2027-12-31-cityfxi-sad", "CTY", None, "CITY-FXI Phase 1 additional SAD data", "Hematology", "CITY-FXI",
  "Phase 1 (SAD cohorts)", "Prevention of thromboembolic diseases", "2027", "in mid-2027", PR, "2026-12-12",
  "City expects to report additional data from the SAD cohorts of the Phase 1 trial in mid-2027 and data from the MAD "
  "portion of the study in late 2027.", CTY_ASH, REL, "additional SAD data"),
 ("2027-12-31-cityfxi-mad", "CTY", None, "CITY-FXI Phase 1 MAD data", "Hematology", "CITY-FXI", "Phase 1 (MAD portion)",
  "Prevention of thromboembolic diseases", "2027", "in late 2027", PR, "2026-12-12",
  "City expects to report additional data from the SAD cohorts of the Phase 1 trial in mid-2027 and data from the MAD "
  "portion of the study in late 2027.", CTY_ASH, REL, "MAD data"),
 ("2027-12-31-cityrbp4", "CTY", None, "CITY-RBP4 Phase 1 initial data (Stargardt disease)", "Ophthalmology",
  "CITY-RBP4", "Phase 1", "Stargardt disease", "2027", "in mid-2027", PR, "2026-11-23",
  "Report initial data from Phase 1 trial in mid-2027.", CTY_Q3, REL, "initial data"),
 ("2027-12-31-citytfr2", "CTY", None, "CITY-TFR2 Phase 1/2 data (anemia of chronic disease)", "Hematology",
  "CITY-TFR2", "Phase 1/2", "Anemia associated with chronic diseases", "2027", "in late 2027", PR, "2026-11-23",
  "File investigational new drug application or equivalent in late 2026 and initiate a Phase 1/2 trial in early 2027, "
  "with data expected in late 2027.", CTY_Q3, REL, "data"),
]


def window(w):
    """(d, dp, dm, guided_precision, guided_window) for a stated window, per site_windows.py."""
    if ".." in w:
        return w[12:], "year", None, "window", w
    if "-Q" in w:
        y, q = int(w[:4]), int(w[-1])
        last = {1: "03-31", 2: "06-30", 3: "09-30", 4: "12-31"}[q]
        return f"{y}-{last}", "quarter", f"{y}-{last[:2]}", "quarter", w
    if w.endswith("-H1"):
        return f"{w[:4]}-06-30", "year", None, "half", w
    if w.endswith("-H2"):
        return f"{w[:4]}-12-31", "year", None, "half", w
    return f"{w}-12-31", "year", None, "year", w


def main():
    dry = "--dry-run" in sys.argv
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    ids = {r["id"] for r in rows}
    n = 0
    for (sfx, tk, company, name, ta, program, trial, ind, w, label, form, filed, quote, url, source, desc) in G:
        rid = f"readout_{tk.lower()}_{sfx}"
        d, dp, dm, gp, gw = window(w)
        assert rid.split("_", 2)[2].startswith(d), rid
        if rid in ids:
            continue
        known = next((r for r in rows if r.get("t") == tk and r.get("company")), None)
        company = company or (known or {}).get("company")
        assert company, tk
        assert any(s in quote for s in (label.replace("in ", "", 1), label)) or gp == "window", (rid, label)
        row = {"id": rid, "t": tk, "company": company, "d": d, "dp": dp, "name": name, "type": "Readout", "ta": ta,
               "cap": (known or {}).get("cap") or "", "st": "Guided", "url": url, "ua": NOW,
               "_d": {"nct_id": None, "indication": ind, "market_cap_usd": None, "program": program, "trial": trial,
                      "guided_precision": gp, "guided_window": gw, "guided_label": label, "guided_form": form,
                      "guided_filed": filed, "guidance_text": quote, "source_url": url, "source": source,
                      "readout_described": desc, "date_quote": ELOX_FULL if tk == "ELOX" else quote,
                      "red_team": (f"{DAY}: found by an OMW sweep of sponsor releases and filings, then re-read blind at "
                                   f"its primary source by a second reader; quote, program, timing and date checked."),
                      "date_history": [{"date": d, "note": f"created {DAY} from the company's own statement "
                                                           f"({form} {filed})"}],
                      "ta_basis": f"indication named in company source: {ind}"}}
        if dm:
            row["dm"] = dm
        rows.append(row)
        ids.add(rid)
        n += 1
        print(f"  + {rid}: {tk} {d} ({gp} {gw}) {label}")
    print(f"{n} readout row(s) {'would be ' if dry else ''}added")
    if n and not dry:
        io.open(DATASET, "w", encoding="utf-8", newline="").write(
            src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    return 0


if __name__ == "__main__":
    sys.exit(main())
