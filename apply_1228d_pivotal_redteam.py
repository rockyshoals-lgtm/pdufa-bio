# -*- coding: utf-8 -*-
"""apply_1228d_pivotal_redteam.py -- red-team fixes to _pivotal_results.json (PR 1012, 2026-12-28, OMW).

Idempotent: running it twice leaves the file as one run does. The pivotal lines are new in this PR and not yet live,
so no published fact changes and no /corrections entry is due.

Changes, each read from its source on 2026-12-28:

1. ATRA (pdufa_atra_2027-03-31) moves from rows to skipped. Its quote came from Atara's July 2025 release on the
   earlier BLA's acceptance, which predates the FDA's January 9, 2026 complete response letter. Atara's January 12,
   2026 release ("Atara Biotherapeutics Provides Regulatory and Business Update on EBVALLO (tabelecleucel)", Business
   Wire; Form 8-K exhibit 99.1,
   https://www.sec.gov/Archives/edgar/data/1604464/000119312526010342/d34257dex991.htm) says the CRL "claims that the
   single arm ALLELE trial, which was previously confirmed by the FDA as adequate to support the BLA filing, is no
   longer considered to be adequate to provide evidence of effectiveness for accelerated approval."

2. Comparators quoted beside a change-from-baseline or hazard figure, from the same release as the existing quote:
   - VRTX RAINIER (https://www.businesswire.com/news/home/20260601424914/en, June 1, 2026): the quote now runs to
     the end of its sentence, "... (UPCR) at Week 36, with a statistically significant and clinically meaningful
     49.8% UPCR reduction compared to placebo (P<0.0001)."
   - PRAX Essential3 (https://investors.praxismedicines.com/news-releases/news-release-details/
     praxis-precision-medicines-announces-positive-topline-results-1, October 16, 2025): the placebo result is given
     only in the release's Study 1 results table (row "Day 56 CFB mADL11": Ulixacaltamide (n=199) -4.3, Placebo
     (n=233) -1.7, p-value <0.0001), so it is shown as a table_note in plain words, outside quotation marks.
     The Study 1 quote runs on to its "(p<0.0001)".
   - RHHBY Lunsumio SUNMO (https://www.roche.com/media/releases/med-cor-2026-06-18, June 18, 2026): the quote runs
     on through the comparator, "... or death (progression-free survival [PFS]) compared to MabThera\u00ae/Rituxan\u00ae
     (rituximab), gemcitabine and oxaliplatin (R-GemOx)".
   - NTLA HAELO (https://www.sec.gov/Archives/edgar/data/1652130/000119312526385194/ntla-ex99_1.htm, September 8,
     2026), found on checking the other lines: the 87% figure's sentence goes on "for lonvo-z compared with placebo
     during the efficacy evaluation period (weeks 5 to 28)."; the quote now carries the whole sentence.
   Checked and left as they are: COGT, RHHBY Enspryng, BBIO, PVLA and EXEL quote no figure; AGIO and SRPT already
   name placebo; BMY's endpoint was not met and gives no figure; PHAR and CGEM are single-arm trials; DYN's
   registrational cohort had a placebo arm, but the release gives no placebo dystrophin figure.

3. Eight open PDUFA rows with goal dates from Dec 28, 2026 to Mar 31, 2027 were neither covered nor skipped. Each
   is skipped because this site holds its goal date only to the month or the quarter, outside the day-precision
   scope of this read: BHVN, TEVA, TAK, AZN tozorakimab, CRMD (quarter, Q1 2027); ARGX, REGN odronextamab
   (month, February 2027); REGN Libtayo (month, March 2027).

    python apply_1228d_pivotal_redteam.py
"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
F = os.path.join(HERE, "_pivotal_results.json")

ATRA_ID = "pdufa_atra_2027-03-31"
ATRA_WHY = ("the ALLELE result was from Atara's July 2025 release, before the FDA's January 9, 2026 complete response "
            "letter; Atara's January 12, 2026 release says the CRL \"claims that the single arm ALLELE trial, which was "
            "previously confirmed by the FDA as adequate to support the BLA filing, is no longer considered to be "
            "adequate to provide evidence of effectiveness for accelerated approval.\" "
            "(https://www.sec.gov/Archives/edgar/data/1604464/000119312526010342/d34257dex991.htm)")

QUOTES = {
    "pdufa_vrtx_2026-11-30": [
        "The RAINIER trial met its primary objective: patients treated with povetacicept achieved a 52.0% reduction "
        "from baseline in urine protein to creatinine ratio (UPCR) at Week 36, with a statistically significant and "
        "clinically meaningful 49.8% UPCR reduction compared to placebo (P<0.0001).",
    ],
    "pdufa_prax_2027-01-29": [
        "In Study 1, there was a statistically significant and clinically meaningful 4.3 point mean improvement in "
        "the mADL11 score at Week 8 (p<0.0001)",
        "Study 2 met its pre-specified primary endpoint",
    ],
    "pdufa_rhhby_2027-02-09_sunmo": [
        "the Lunsumio VELO and Polivy combination demonstrated a 59% reduction in risk of disease progression or death "
        "(progression-free survival [PFS]) compared to MabThera\u00ae/Rituxan\u00ae (rituximab), gemcitabine and "
        "oxaliplatin (R-GemOx)",
    ],
    "pdufa_ntla_2027-03-10": [
        "HAELO met its primary and all key secondary endpoints, demonstrating an 87% reduction (p<0.0001) in mean "
        "monthly attacks for lonvo-z compared with placebo during the efficacy evaluation period (weeks 5 to 28).",
    ],
}
TABLE_NOTES = {
    "pdufa_prax_2027-01-29": ("The release's Study 1 results table lists the Day 56 change from baseline in mADL11 "
                              "as -4.3 for ulixacaltamide (n=199) and -1.7 for placebo (n=233), p-value <0.0001."),
}

Q = "goal date is held on this site only as the quarter (Q1 2027), outside the day-precision scope"
M_FEB = "goal date is held on this site only as the month (February 2027), outside the day-precision scope"
M_MAR = "goal date is held on this site only as the month (March 2027), outside the day-precision scope"
NEW_SKIPS = [
    ("pdufa_bhvn_2027-03-31", Q),
    ("pdufa_teva_2027-03-31_ecopipam", Q),
    ("pdufa_tak_2027-03-31_zasocitinib", Q),
    ("pdufa_azn_2027-03-31_tozorakimab", Q),
    ("pdufa_crmd_2027-03-31_rezzayo", Q),
    ("pdufa_argx_2027-02-28", M_FEB),
    ("pdufa_regn_2027-02-28", M_FEB),
    ("pdufa_regn_2027-03-31_libtayo", M_MAR),
]

NOTE_ADD = (" A record may carry `table_note`: a plain-words reading of a figure the same release gives only in a "
            "table (for example a placebo arm), rendered after the quotes and outside quotation marks.")


def main():
    d = json.load(io.open(F, encoding="utf-8"))
    if NOTE_ADD.strip() not in d["_note"]:
        d["_note"] += NOTE_ADD
    d["rows"] = [r for r in d["rows"] if r["row_id"] != ATRA_ID]
    for r in d["rows"]:
        if r["row_id"] in QUOTES:
            r["quotes"] = list(QUOTES[r["row_id"]])
        if r["row_id"] in TABLE_NOTES:
            r["table_note"] = TABLE_NOTES[r["row_id"]]
    sk = {s["row_id"]: s for s in d["skipped"]}
    sk[ATRA_ID] = {"row_id": ATRA_ID, "why": ATRA_WHY}
    for rid, why in NEW_SKIPS:
        sk[rid] = {"row_id": rid, "why": why}
    order = [s["row_id"] for s in d["skipped"]]
    for rid in [ATRA_ID] + [x for x, _ in NEW_SKIPS]:
        if rid not in order:
            order.append(rid)
    d["skipped"] = [sk[k] for k in order]
    io.open(F, "w", encoding="utf-8", newline="\n").write(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
    print(f"_pivotal_results.json: {len(d['rows'])} rows, {len(d['skipped'])} skipped")


if __name__ == "__main__":
    main()
