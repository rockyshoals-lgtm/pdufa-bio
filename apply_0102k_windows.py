# -*- coding: utf-8 -*-
"""apply_0102k_windows.py -- OMW window pass 0102k (Eastern day Jan 2, 2027): one accuracy fix from the r0102j
stale-row leads. No new 2027-2029 windows were found in the Q3 2026 releases of the 23 companies searched (see the
notes file r0102k/win3.md for every company read and why nothing was added).

RULE 1: reads with WebFetch ~10:00-13:00 UTC Jan 2, 2027 = 5:00-8:00 AM ET = 2:00-5:00 AM PT Jan 2. Session times
below are as the organiser and the company print them (New Orleans, Central time); Eastern is one hour later, same
calendar day.

1. readout_sln_2026-12-15 (Silence Therapeutics, divesiran, Phase 2 SANRECO, ASH 2026 oral, Publication Number 928,
   scheduled Dec 14, 2026). The row read "Scheduled date passed; no company results release found as of 2027-01-02".
   The talk was given and the company posted the slides:
   - Organiser: ASH Annual Meeting online program, https://onlineprogram.hematology.org/paper-details.aspx?pid=693466
     (read from a stored copy retrieved 2027-01-01 14:06 UTC): title "Sanreco phase 2 randomized, double-blind trial
     of divesiran in patients with polycythemia vera", abstract 928, session "634. Myeloproliferative Syndromes:
     Clinical and Epidemiological: Molecular Insights and New Approaches in MPNs" (Oral Abstract Session), Monday,
     December 14, 2026, 2:45 p.m. to 4:15 p.m., MCCNO Hall B, New Orleans. The company's Nov 4, 2026 release gives the
     talk itself as 3:30 PM-3:45 PM CT (= 4:30-4:45 PM ET).
   - Company posting: the oral presentation PDF on Silence's own investor-relations file host (q4cdn account
     622061554, the same host that serves Silence's press-release PDFs and the SANRECO topline webcast deck linked
     from silence-therapeutics.com), filed under doc_news/2026/12:
     https://s27.q4cdn.com/622061554/files/doc_news/2026/12/Oral_Presentation-ASH-Sanreco_2026-2-Dec07.pdf
     Title slide "SANRECO Phase 2 randomized, double-blind trial of divesiran in patients with Polycythemia Vera" (the
     ASH abstract title); primary endpoint "Proportion of patients who achieve a response receiving divesiran compared
     to placebo between 18 and 36 weeks."; result line "88% patients maintained Hct<45% and did not have phlebotomies
     during weeks 18-36 (p<0.0001)". The deck prints no meeting name or date; the date comes from the organiser page.
   - Silence issued no press release on the talk: EDGAR full text "SANRECO" for Silence (CIK 1479615) Dec 10, 2026
     to Jan 4, 2027: 0 hits; "American Society of Hematology" Nov 1, 2026 to Jan 4, 2027: only the Nov 12 Q3 8-K and
     DEFA14A. So the resolution is kind "presentation" (the site says "Company-posted presentation 2026-12-14"), as
     for SELLAS readout_sls_2026-12-14 and Caribou readout_crbu_2026-12-14. Silence presented the topline results in
     its "SANRECO Phase 2 Topline Results Webcast" of Aug 10, 2026, 8:00 AM ET (event page on silence-therapeutics.com);
     this row is the ASH presentation only.
   The watch ack for this row is updated to say so. One /corrections entry (dated 2027-01-02).

Idempotent. Facts only, not investment advice.

    python apply_0102k_windows.py [--dry-run]
"""
import argparse
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
ACK = os.path.join(HERE, "_readout_watch_ack.json")
CORR = os.path.join(HERE, "_corrections.json")
DAY = "2027-01-02"  # Eastern day of the check and the red team

SLN_ID = "readout_sln_2026-12-15"
SLN_DECK = "https://s27.q4cdn.com/622061554/files/doc_news/2026/12/Oral_Presentation-ASH-Sanreco_2026-2-Dec07.pdf"
SLN_ASH = "https://onlineprogram.hematology.org/paper-details.aspx?pid=693466"
SLN_RES = {
    "state": "sponsor_release",
    "date": "2026-12-14",
    "headline": "SANRECO Phase 2 randomized, double-blind trial of divesiran in patients with Polycythemia Vera "
                "(ASH 2026 oral presentation)",
    "url": SLN_DECK,
    "checked": DAY,
    "reviewed": DAY,
    "basis": "company's own posting of the presentation, read by hand and re-read by an independent red team; the "
             "date is the ASH program's (the deck prints no meeting or date)",
    "kind": "presentation",
    "quote": "88% patients maintained Hct<45% and did not have phlebotomies during weeks 18-36 (p<0.0001)",
    "session": "Oral, Publication 928, session 634, Monday, December 14, 2026, 2:45-4:15 p.m., MCCNO Hall B, New "
               "Orleans (ASH online program: " + SLN_ASH + "); talk 3:30 PM-3:45 PM CT per Silence's Nov 4, 2026 "
               "release; no company press release on the talk (EDGAR full text through Jan 4, 2027)",
}
SLN_ACK = ("2027-01-02: presentation given and posted by the company (Oral, Publication 928, Monday, December 14, "
           "2026, session 2:45-4:15 p.m. per the ASH online program; talk 3:30 PM-3:45 PM CT per Silence's Nov 4 "
           "release); served as 'Company-posted presentation 2026-12-14' (resolution reviewed by hand and by an "
           "independent red team 2027-01-02).")

CORRECTIONS = [
    {
        "date": DAY,
        "page": "/ticker/SLN",
        "was": "Silence Therapeutics' oral presentation of the Phase 2 SANRECO trial of divesiran at ASH 2026 "
               "(Publication 928, December 14, 2026) was listed as \u201cScheduled date passed; no company results "
               "release found\u201d.",
        "now": "The presentation was given on December 14, 2026 (ASH online program, abstract 928, oral session 634) "
               "and Silence posted the slides: \u201c88% patients maintained Hct<45% and did not have phlebotomies "
               "during weeks 18-36 (p<0.0001)\u201d. The row now shows \u201cCompany-posted presentation "
               "2026-12-14\u201d. Silence issued no press release on the talk; it presented the SANRECO topline "
               "results in a webcast on August 10, 2026.",
        "source": "Silence Therapeutics ASH 2026 oral presentation (company-posted PDF): " + SLN_DECK
                  + " ; ASH 2026 online program, abstract 928: " + SLN_ASH,
    },
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    src = io.open(DATASET, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    by = {r["id"]: r for r in rows}
    n = 0
    r = by.get(SLN_ID)
    assert r is not None and r["t"] == "SLN" and r["type"] == "Readout" and r["d"] == "2026-12-14", SLN_ID
    if (r.get("_d") or {}).get("resolution") != SLN_RES:
        r.setdefault("_d", {})["resolution"] = json.loads(json.dumps(SLN_RES))
        n += 1
        print(f"  {SLN_ID}: resolution -> sponsor_release (presentation) 2026-12-14")
    blob = json.dumps([SLN_RES, SLN_ACK, CORRECTIONS], ensure_ascii=False)
    assert "\u2014" not in blob and "\u2013" not in blob and "\x08" not in blob

    ack = json.load(io.open(ACK, encoding="utf-8"))
    na = 0
    for e in ack.get("acks", []):
        if e.get("id") == SLN_ID and e.get("reason") != SLN_ACK:
            e["reason"] = SLN_ACK
            na += 1

    corr = json.load(io.open(CORR, encoding="utf-8"))
    have = {(e.get("date"), e.get("page"), e.get("was")) for e in corr["entries"]}
    add = [e for e in CORRECTIONS if (e["date"], e["page"], e["was"]) not in have]
    print(f"{n} row change(s), {na} ack(s), {len(add)} correction(s)")
    if a.dry_run:
        print("--dry-run: nothing written")
        return 0
    if n:
        out = src[:i] + json.dumps(rows, indent=1, ensure_ascii=src[i:j].isascii()) + src[j:]
        json.loads(out[out.index("["):out.rindex("]") + 1])
        io.open(DATASET, "w", encoding="utf-8", newline="").write(out)
    if na:
        io.open(ACK, "w", encoding="utf-8").write(json.dumps(ack, indent=1, ensure_ascii=False) + "\n")
    if add:
        corr["entries"].extend(add)
        io.open(CORR, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
