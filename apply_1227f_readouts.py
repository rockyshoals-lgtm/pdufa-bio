# -*- coding: utf-8 -*-
"""apply_1227f_readouts.py -- five company-guided readouts for January to June 2027 that were on no page.

OMW mining, 2026-12-27 (machine clock Pacific; sources' dates as printed). Leads came from a second reader's notes
(r1227b); every row below was re-opened at the company's own source here and the quote copied word for word.

Added:
  GMAB  readout_gmab_2027-03-31-liger-hn2  petosemtamab Phase 3 LiGeR-HN2 topline. Genmab "2026 R&D Update and ASH Data
        Review" slides, December 16, 2026 (genmab.gcs-web.com), slide 4: "Phase 3 LiGeR-HN2 topline results expected Q1
        2027". Quarter precision, keyed to March 31.
  NBTX  readout_nbtx_2027-01-23-asco-gi  JNJ-1900 (NBTXR3) Phase 1 pancreatic cancer study (MD Anderson), capecitabine
        cohort, updated data. Nanobiotix 6-K exhibit 99.1, December 17, 2026: "updated data from the completed
        capecitabine cohort, including safety and early efficacy signals to be presented at the 2027 ASCO
        Gastrointestinal Cancers Symposium." The release gives no session day. The meeting runs January 21-23, 2027
        (Moscone Center event listing; same dates as the site's conf_asco gi_2027-01-21 row), so the row keeps that
        window, keyed to its last day at month precision, as the SABCS rows were (apply_1129_meeting_windows.py).
  AZN   readout_azn_2027-06-30-balanced-hf  balcinrenone/dapagliflozin Phase III BalanceD-HF (NCT06307652). AstraZeneca
        9M and Q3 2026 clinical trials appendix, October 30, 2026, BalanceD-HF block: "Data anticipated: H1 2027".
  AZN   readout_azn_2027-06-30-baxduo-baltic  baxdrostat/dapagliflozin Phase II BaxDuo-Baltic (NCT07222917). Same
        appendix, BaxDuo-Baltic block: "Data anticipated: H1 2027". (The notes left this row out for want of the drug
        name; the block's heading names baxdrostat/dapagliflozin.)
  SXTP  readout_sxtp_2027-01-31-babesiosis  tafenoquine randomized, placebo-controlled study in hospitalized
        babesiosis (NCT06207370). 60 Degrees 8-K exhibit 99.2, October 6, 2026: "The Company plans to unblind the study
        and report its primary and secondary endpoint results in January 2027, and to submit a request for a pre-
        supplemental New Drug Application (sNDA) meeting with the U.S. Food and Drug Administration (FDA) that same
        month." Its October 27, 2026 release (wire copy) again says it "expects to unblind" the study "in January
        2027". Month precision, keyed to January 31.

Left out (see the PR body for the full list): Summit HARMONi-3 (non-squamous "number of events needed to conduct the PFS
analysis ... expected to be reached"; squamous "interim analysis for OS ... planned") and DiaMedica ReMEDy2 ("interim
analysis to be completed"), as apply_1226c_new_readouts.py left them out: an event or an analysis is not a data
release. Nanobiotix CONVERGE ("data analysis is projected for H1 2027"): same reason. Orchestra BioMed BACKBEAT: the
company's own copy naming HRS 2027 in May was not opened (only a wire copy), and its own October 1 release speaks of a
submission "for consideration". Newron, OSE, Alebund, Suven: no US listing. Existing rows named in the notes as
changed (DARE, VRCA, NBIX, TARA, VRTX, CYTK, AVIR, VTVT, COAG, INBX, ADRX, ANRO) already carry the company's newest
wording: unchanged.

Idempotent. Facts only, not investment advice.

    python apply_1227f_readouts.py [--dry-run]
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

GMAB_URL = "https://genmab.gcs-web.com/static-files/0ef844b2-a6f4-4a82-94c0-d6e8e560bc0d"
NBTX_URL = "https://www.sec.gov/Archives/edgar/data/0001760854/000117184326008149/exh_991.htm"
AZN_URL = "https://www.astrazeneca.com/content/dam/az/PDF/2026/9mq3/9M-and-Q3-2026-results-clinical-trials-appendix.pdf"
SXTP_URL = "https://www.sec.gov/Archives/edgar/data/0001946563/000121390026106979/ea030776101ex99-2.htm"
MOSCONE = "https://moscone.com/events/american-society-clinical-oncology-gi-cancers-symposium-2027"
SXTP_Q = ("The Company plans to unblind the study and report its primary and secondary endpoint results in January 2027, "
          "and to submit a request for a pre- supplemental New Drug Application (sNDA) meeting with the U.S. Food and "
          "Drug Administration (FDA) that same month.")
NBTX_Q = ("updated data from the completed capecitabine cohort, including safety and early efficacy signals to be "
          "presented at the 2027 ASCO Gastrointestinal Cancers Symposium.")
REL, SEC = "company guidance (company release)", "company guidance (SEC filing)"

# (id suffix, ticker, name, ta, program, trial, indication, window, dp, label, form, filed, quote, url, source,
#  described, nct, extra red-team words)
#  window: "2027-Q1", "2027-H1", "2027-01" (month) or "YYYY-MM-DD..YYYY-MM-DD" (meeting)
G = [
 ("2027-03-31-liger-hn2", "GMAB", "petosemtamab Phase 3 LiGeR-HN2 topline (head and neck cancer)", "Oncology",
  "petosemtamab", "LiGeR-HN2 (Phase 3)", "Head and neck squamous cell carcinoma (HNSCC)", "2027-Q1", "quarter",
  "Q1 2027", "company presentation (R&D Update slides)", "2026-12-16",
  "Phase 3 LiGeR-HN2 topline results expected Q1 2027", GMAB_URL, REL, "topline results", None,
  "Slide 5 (2027 Priorities) also reads \u201cLiGeR-HN2 topline results in Q1\u201d. The slides name HNSCC for "
  "petosemtamab (LiGeR-HN1 in 1L HNSCC); the LiGeR-HN2 line of therapy is not stated there."),
 ("2027-01-23-asco-gi", "NBTX",
  "NBTXR3 Phase 1 pancreatic cancer capecitabine cohort (JNJ-1900), updated data at 2027 ASCO GI", "Oncology",
  "JNJ-1900 (NBTXR3) with radiotherapy and concurrent capecitabine",
  "Phase 1 study sponsored by MD Anderson (capecitabine cohort)",
  "Locally advanced or borderline resectable pancreatic ductal adenocarcinoma", "2027-01-21..2027-01-23", "month",
  "2027 ASCO Gastrointestinal Cancers Symposium, January 21-23, 2027", "6-K exhibit 99.1", "2026-12-17", NBTX_Q,
  NBTX_URL, SEC, "updated safety and early efficacy data (presentation)", None,
  "The release gives no session day; the Moscone Center event listing gives the meeting as January 21 - January 23, "
  "2027, matching the site's ASCO GI conference row. The study is listed under the release's heading for studies of "
  "NBTXR3 sponsored by The University of Texas MD Anderson Cancer Center."),
 ("2027-06-30-balanced-hf", "AZN", "balcinrenone/dapagliflozin Phase 3 BalanceD-HF data readout", "Cardiovascular",
  "balcinrenone/dapagliflozin", "Phase 3 BalanceD-HF",
  "Heart failure patients with renal impairment (eGFR 20-60 ml/min) with heart failure event within the last 6 months",
  "2027-H1", "year", "Data anticipated: H1 2027", "company presentation", "2026-10-30", "Data anticipated: H1 2027",
  AZN_URL, REL, "data readout", "NCT06307652",
  "The appendix's BalanceD-HF block (NCT06307652, Phase III, balcinrenone/dapagliflozin) reads \u201cData anticipated: "
  "H1 2027\u201d."),
 ("2027-06-30-baxduo-baltic", "AZN", "baxdrostat/dapagliflozin Phase 2 BaxDuo-Baltic data readout", "Nephrology",
  "baxdrostat/dapagliflozin", "Phase 2 BaxDuo-Baltic", "CKD and high blood pressure", "2027-H1", "year",
  "Data anticipated: H1 2027", "company presentation", "2026-10-30", "Data anticipated: H1 2027", AZN_URL, REL,
  "data readout", "NCT07222917",
  "The appendix's BaxDuo-Baltic block (NCT07222917, Phase II, baxdrostat/dapagliflozin) reads \u201cData anticipated: "
  "H1 2027\u201d."),
 ("2027-01-31-babesiosis", "SXTP",
  "tafenoquine study in hospitalized babesiosis (randomized, placebo-controlled): primary and secondary endpoint results",
  "Infectious Disease", "tafenoquine (added to standard of care)",
  "Randomized, placebo-controlled study (NCT06207370)", "Severe babesiosis (hospitalized patients)", "2027-01",
  "month", "in January 2027", "8-K exhibit 99.2", "2026-10-06", SXTP_Q, SXTP_URL, SEC,
  "primary and secondary endpoint results", "NCT06207370",
  "The company's October 27, 2026 release (wire copy) again says it \u201cexpects to unblind\u201d the study \u201cin "
  "January 2027.\u201d No later company statement moving it was found."),
]
COMPANY = {"SXTP": "60 Degrees Pharmaceuticals, Inc."}


def window(w, dp):
    """(d, guided_precision, guided_window) for a stated window, per site_windows.py and earlier apply scripts."""
    if ".." in w:
        return w[12:], "window", w
    if "-Q" in w:
        y, q = int(w[:4]), int(w[-1])
        return f"{y}-{ {1: '03-31', 2: '06-30', 3: '09-30', 4: '12-31'}[q] }", "quarter", w
    if w.endswith("-H1"):
        return f"{w[:4]}-06-30", "half", w
    if len(w) == 7:   # month
        y, m = int(w[:4]), int(w[5:7])
        last = (dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1)).day
        return f"{w}-{last:02d}", "month", w
    raise ValueError(w)


def main():
    dry = "--dry-run" in sys.argv
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    ids = {r["id"] for r in rows}
    n = 0
    for (sfx, tk, name, ta, program, trial, ind, w, dp, label, form, filed, quote, url, source, desc, nct, rt) in G:
        rid = f"readout_{tk.lower()}_{sfx}"
        d, gp, gw = window(w, dp)
        assert rid.split("_", 2)[2].startswith(d), rid
        if rid in ids:
            continue
        known = next((r for r in rows if r.get("t") == tk and r.get("company")), None)
        company = COMPANY.get(tk) or (known or {}).get("company")
        assert company, tk
        assert label.replace("in ", "", 1) in quote or gp == "window", (rid, label)
        row = {"id": rid, "t": tk, "company": company, "d": d, "dp": dp, "name": name, "type": "Readout", "ta": ta,
               "cap": (known or {}).get("cap") or "", "st": "Guided", "url": url, "ua": NOW,
               "_d": {"nct_id": None, "indication": ind, "market_cap_usd": None, "program": program, "trial": trial,
                      "guided_precision": gp, "guided_window": gw, "guided_label": label, "guided_form": form,
                      "guided_filed": filed, "guidance_text": quote, "source_url": url, "source": source,
                      "readout_described": desc, "date_quote": quote,
                      "red_team": (f"{DAY}: found by an OMW sweep (second reader's notes), then re-opened at the "
                                   f"company's own source; quote, program, timing and date checked. {rt}"),
                      "date_history": [{"date": d, "note": f"created {DAY} from the company's own statement "
                                                           f"({form} {filed})"}],
                      "ta_basis": f"indication named in company source: {ind}"}}
        if nct:
            row["_d"]["nct_stated"] = nct
        if gp == "window":
            row["_d"]["meeting_dates"] = "moscone.com lists the 2027 ASCO GI Cancers Symposium as January 21 - January 23, 2027"
            row["_d"]["meeting_dates_url"] = MOSCONE
        if dp in ("quarter", "month"):
            row["dm"] = d[:7]   # tests/test_api_precision_honesty.py: month and quarter rows carry date_month
        rows.append(row)
        ids.add(rid)
        n += 1
        print(f"  + {rid}: {tk} {d} ({dp}, {gp} {gw}) {label}")
    print(f"{n} readout row(s) {'would be ' if dry else ''}added")
    if n and not dry:
        io.open(DATASET, "w", encoding="utf-8", newline="").write(
            src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    return 0


if __name__ == "__main__":
    sys.exit(main())
