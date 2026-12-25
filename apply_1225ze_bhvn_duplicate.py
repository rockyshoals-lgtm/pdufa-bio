# -*- coding: utf-8 -*-
"""apply_1225ze_bhvn_duplicate.py -- Biohaven's taldefgrobep alfa obesity readout was listed twice: once from the
registry (readout_bhvn_2026-09-15, NCT07281495, primary completion "2026-09", estimated) and once with the company's
own timing (readout_bhvn_2027-12-31, 2H 2027). Read at source on 2026-12-25 (UTC):

  - ClinicalTrials.gov NCT07281495: Phase 2b, taldefgrobep alfa once weekly and once every 4 weeks in adults with
    overweight and obesity, Biohaven, active not recruiting, primary completion 2026-09 (record verified 2026-03).
  - Biohaven, Oct 29, 2026, 4:02 PM ET (PR Newswire), Q3 results: "The ongoing Phase 2 study, being conducted in
    overweight adults and adults living with obesity ... is exploring subcutaneous administration of taldefgrobep
    alfa once-weekly and once-monthly." "The study is being amended to include an assessment of taldefgrobep alfa in
    combination with a GLP-1-based therapy." "we now anticipate topline data from the monotherapy and combination
    therapy portions of the trial in 2H 2027."

Same trial, same arms. The registry row went past its window as "Window passed, no topline announced" while the
company had moved the readout to 2H 2027. It goes, like the second listings in apply_1128_omw_readouts.py; the
company row records the NCT and supersedes_estimate. One /corrections entry. Idempotent.
Guard: tests/test_readout_1225ze_retired.py.
"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
CORR = os.path.join(HERE, "_corrections.json")
OLD, KEEP = "readout_bhvn_2026-09-15", "readout_bhvn_2027-12-31"
ENTRY = {
    "date": "2026-12-25", "page": "/ticker/BHVN",
    "was": ("Biohaven's Phase 2 trial of taldefgrobep alfa in overweight and obesity (NCT07281495) was listed twice: "
            "once as a registry estimate for September 2026, shown after that month as \u201cWindow passed, no "
            "topline announced\u201d, and once with Biohaven's own timing."),
    "now": ("One listing, with Biohaven's timing: topline data from the monotherapy and combination therapy portions "
            "of the trial in 2H 2027. Biohaven says \u201cThe study is being amended to include an assessment of "
            "taldefgrobep alfa in combination with a GLP-1-based therapy.\u201d"),
    "source": ("Biohaven press release, Oct 29, 2026 (PR Newswire): https://www.prnewswire.com/news-releases/"
               "biohaven-reports-recent-business-developments-and-third-quarter-2026-financial-results-302924206.html; "
               "ClinicalTrials.gov NCT07281495")}


def main():
    src = io.open(DATASET, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    by = {r["id"]: r for r in rows}
    n = 0
    old = by.get(OLD)
    if old is not None:
        assert old.get("st") == "Estimated", old.get("st")
        assert str(((old.get("_d") or {}).get("nct_id") or {}).get("nct") or old.get("url") or "").upper().endswith("NCT07281495")
        rows = [r for r in rows if r["id"] != OLD]
        n += 1
    keep = by[KEEP]["_d"]
    if keep.get("supersedes_estimate") != OLD:
        keep["supersedes_estimate"] = OLD
        keep["nct_stated"] = "NCT07281495"
        n += 1
    if n:
        io.open(DATASET, "w", encoding="utf-8", newline="").write(
            src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    craw = io.open(CORR, encoding="utf-8").read()
    cor = json.loads(craw)
    if not any(e.get("page") == ENTRY["page"] and "NCT07281495" in e.get("was", "") for e in cor["entries"]):
        cor["entries"].append(ENTRY)
        io.open(CORR, "w", encoding="utf-8").write(
            json.dumps(cor, indent=1, ensure_ascii=craw.isascii()) + ("\n" if craw.endswith("\n") else ""))
        n += 1
    print(f"{n} change(s)")


if __name__ == "__main__":
    main()
