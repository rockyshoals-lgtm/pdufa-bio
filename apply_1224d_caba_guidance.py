# -*- coding: utf-8 -*-
"""apply_1224d_caba_guidance.py -- Cabaletta withdrew its rese-cel guidance; the 2H 2027 readout row leaves the forward list.

OMW 2026-12-24 (ET). readout_caba_2027-12-31 showed the RESET-Myositis registrational cohort's topline "in the second
half of 2027" (Cabaletta 8-K Ex 99.1, November 5, 2026). Read at the SEC on 2026-12-23 (ET):
  * 8-K, date of report December 14, 2026: after "a Grade 5 serious adverse event (SAE) reported in the RESET-Myositis
    clinical trial" (the patient died), Cabaletta "announced a voluntary pause across the RESET clinical trial program",
    no patients will be infused with rese-cel, and the company "is withdrawing its existing guidance for the product
    candidate".
  * 8-K, date of report December 22, 2026: the FDA "verbally informed" Cabaletta that it "has placed a clinical hold on
    the Company's Investigational New Drug", "including all ongoing clinical trials in the RESET clinical trial program",
    "pending further investigation of the fatal event" and finalization of a risk mitigation plan; a formal hold letter
    is due within 30 days.
The guidance the row showed no longer exists, so the row is removed from the upcoming readouts, as
apply_1223h_week_readouts.py did for MacroGenics' lorigerlimab, with a /corrections entry. It was the only row naming
rese-cel, so /drug/rese-cel goes to /ticker/CABA through _drug_pages_retired.json (build_drug_pages.py rewrites every
/drug/ redirect), and the CABA hub keeps its page. Idempotent. Facts only, not investment advice.

    python apply_1224d_caba_guidance.py [--dry-run]
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402  (RULE 1)

DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
CORR = os.path.join(HERE, "_corrections.json")
RETIRED = os.path.join(HERE, "_drug_pages_retired.json")
DAY = eastern_today().isoformat()
ROW = "readout_caba_2027-12-31"
PAUSE = "https://www.sec.gov/Archives/edgar/data/1759138/000119312526495254/d179503d8k.htm"
HOLD = "https://www.sec.gov/Archives/edgar/data/1759138/000119312526507402/d140504d8k.htm"
CORRS = [{
    "page": "/ticker/CABA",
    "was": ("The Cabaletta rese-cel RESET-Myositis registrational cohort row still expected topline results in the "
            "second half of 2027 after Cabaletta withdrew its rese-cel guidance on December 14, 2026, when it paused the "
            "RESET program following a patient death, and after the FDA placed the program on clinical hold on "
            "December 22, 2026."),
    "now": ("Removed from the upcoming readouts. Cabaletta's 8-K of December 14, 2026 says it is withdrawing its existing "
            "guidance for rese-cel; its 8-K of December 22, 2026 says the FDA verbally placed its IND, including all "
            "ongoing RESET trials, on clinical hold pending investigation of the fatal event."),
    "source": HOLD,
}]


def main():
    dry = "--dry-run" in sys.argv
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    n = 0
    if any(r["id"] == ROW for r in rows):
        r = next(r for r in rows if r["id"] == ROW)
        assert r["t"] == "CABA" and r["type"] == "Readout" and r["st"] == "Guided", r
        rows = [r for r in rows if r["id"] != ROW]
        n += 1
        print(f"  {ROW}: removed (Cabaletta withdrew its rese-cel guidance Dec 14; FDA clinical hold Dec 22)")
    rj = json.load(io.open(RETIRED, encoding="utf-8"))
    nr = 0
    if rj["pages"].get("rese-cel") != "/ticker/CABA":
        rj["pages"]["rese-cel"] = "/ticker/CABA"
        nr = 1
    corr = json.load(io.open(CORR, encoding="utf-8"))
    have = {(e.get("page"), e.get("was")) for e in corr["entries"]}
    nc = 0
    for c in CORRS:
        if (c["page"], c["was"]) not in have:
            corr["entries"].append(dict(c, date=DAY))
            nc += 1
    if dry:
        print(f"--dry-run: {n} row(s), {nr} retired drug page(s), {nc} correction(s)")
        return 0
    if n:
        io.open(DATASET, "w", encoding="utf-8", newline="").write(
            src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    if nr:
        io.open(RETIRED, "w", encoding="utf-8").write(json.dumps(rj, indent=1, ensure_ascii=False) + "\n")
    if nc:
        io.open(CORR, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
    print(f"done: {n} row(s), {nr} retired drug page(s), {nc} correction(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
