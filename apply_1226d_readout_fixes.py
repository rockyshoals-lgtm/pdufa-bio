# -*- coding: utf-8 -*-
"""apply_1226d_readout_fixes.py -- two 2027 readout rows brought to the company's newest statement, one noted.

OMW 2026-12-26 (UTC), red team of the 413 company-guided readouts due April to December 2027, nearest first. The first
180 rows were re-read at their cited sources by independent readers and searched for newer company statements: 177
hold. These three did not, and each was then read again here at the newer source:

  ZBIO  readout_zbio_2027-12-31  ZB021 proof-of-concept data "anticipated in 2027" (Zenas Q3 release, Nov 5, 2026). Zenas's
        newer release of Nov 30, 2026 (8-K EX-99.1) plans to *initiate* the Phase 2a proof-of-concept trial in psoriatic
        arthritis "in mid-2027" and says nothing about data timing; it does not withdraw the Nov 5 statement. Red team
        (upkeep, PR 984): kept, as PR 985 keeps Sana's SC451. The row now carries a note naming the newer release.
  ALGS  readout_algs_2027-09-30  B-SUPREME topline: the row said "late Q3 2027" (Nov 6, 2026 8-K). Aligos's newer release
        of Dec 9, 2026 (GlobeNewswire, 16:05 ET) says "topline data, which are expected in Q3 2027". Same quarter; the
        label and source now follow the newer release.
  HRMY  readout_hrmy_2027-12-31-epx100  EPX-100 Phase 3 topline: the row said "Mid-2027" (Nov 4, 2026 deck). Harmony's
        newer release of Dec 7, 2026 says "by mid-2027" and names both trials. Same year window; label and source updated.

Idempotent. Facts only, not investment advice.

    python apply_1226d_readout_fixes.py [--dry-run]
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
DAY = eastern_today().isoformat()

ZBIO_URL = "https://www.sec.gov/Archives/edgar/data/1953926/000110465926132850/tm2630913d1_ex99-1.htm"
ALGS_URL = ("https://www.globenewswire.com/news-release/2026/12/09/3418712/0/en/aligos-therapeutics-announces-strategic-"
            "prioritization-of-its-clinical-hbv-portfolio-including-pevifoscorvir-sodium-and-alg-170675.html")
HRMY_URL = ("https://ir.harmonybiosciences.com/news-releases/news-release-details/harmony-biosciences-announces-"
            "clinically-meaningful-durable-18")

RETIRE = {}
NOTES = {
    "readout_zbio_2027-12-31": (
        "Zenas's newer release of November 30, 2026 (8-K EX-99.1) says it plans to initiate the Phase 2a "
        "proof-of-concept trial in psoriatic arthritis \u201cin mid-2027\u201d and gives no timing for its data. "
        "The November 5, 2026 statement that data are \u201canticipated in 2027\u201d is the company's latest word "
        "on data timing and has not been withdrawn."),
}
NOTE_URL = {"readout_zbio_2027-12-31": ZBIO_URL}
EDITS = {
    "readout_algs_2027-09-30": {
        "fields": {"guided_label": "Q3 2027", "guided_form": "press release", "guided_filed": "2026-12-09",
                   "guidance_text": "as it advances B-SUPREME toward topline data, which are expected in Q3 2027.",
                   "date_quote": "as it advances B-SUPREME toward topline data, which are expected in Q3 2027.",
                   "source_url": ALGS_URL, "source": "company guidance (company release)"},
        "url": ALGS_URL,
        "corr": {"page": "/ticker/ALGS",
                 "was": ("Aligos's B-SUPREME topline was listed as expected in \u201clate Q3 2027\u201d, from its "
                         "November 6, 2026 results release."),
                 "now": ("Aligos's newer release of December 9, 2026 says the topline data \u201care expected in Q3 "
                         "2027\u201d, without \u201clate\u201d. The row now quotes it; the quarter is unchanged."),
                 "src": ALGS_URL}},
    "readout_hrmy_2027-12-31-epx100": {
        "fields": {"guided_label": "by mid-2027", "guided_form": "press release", "guided_filed": "2026-12-07",
                   "guidance_text": ("We remain on track to report topline data from both the Phase 3 Argus and "
                                     "Lighthouse trials by mid-2027."),
                   "date_quote": ("We remain on track to report topline data from both the Phase 3 Argus and "
                                  "Lighthouse trials by mid-2027."),
                   "trial": "Phase 3 Argus and Lighthouse",
                   "source_url": HRMY_URL, "source": "company guidance (company release)"},
        "url": HRMY_URL,
        "corr": {"page": "/ticker/HRMY",
                 "was": ("Harmony's EPX-100 Phase 3 topline was listed as expected \u201cMid-2027\u201d, from its "
                         "November 4, 2026 investor deck."),
                 "now": ("Harmony's newer release of December 7, 2026 says topline data from both Phase 3 trials, "
                         "Argus and Lighthouse, are expected \u201cby mid-2027\u201d. The row now quotes it; the year "
                         "window is unchanged."),
                 "src": HRMY_URL}},
}


def main():
    dry = "--dry-run" in sys.argv
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    by = {r["id"]: r for r in rows}
    n = 0
    corrs = [dict(f) for f in RETIRE.values()]
    for rid, e in EDITS.items():
        r = by[rid]
        d = r["_d"]
        if d.get("guided_label") != e["fields"]["guided_label"]:
            d.setdefault("date_history", []).append(
                {"date": r["d"], "changed": DAY,
                 "why": f"Re-sourced to the company's newer statement ({e['fields']['guided_form']} "
                        f"{e['fields']['guided_filed']}): \u201c{e['fields']['date_quote']}\u201d. Was "
                        f"\u201c{d.get('guided_label')}\u201d ({d.get('guided_filed')}); window unchanged."})
            d.update(e["fields"])
            r["url"] = e["url"]
            n += 1
            print(f"  ~ {rid}: {e['fields']['guided_label']}")
        corrs.append(e["corr"])
    for rid, note in NOTES.items():
        d = by[rid]["_d"]
        if d.get("source_note") != note:
            d["source_note"] = note
            d["newer_source_url"] = NOTE_URL[rid]
            n += 1
            print(f"  ~ {rid}: note on the newer release")
    gone = [rid for rid in RETIRE if rid in by]
    for rid in gone:
        print(f"  - {rid}: removed")
    rows = [x for x in rows if x["id"] not in RETIRE]
    n += len(gone)
    corr = json.load(io.open(CORR, encoding="utf-8"))
    have = {(c.get("page"), c.get("was")) for c in corr["entries"]}
    nc = 0
    for f in corrs:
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
