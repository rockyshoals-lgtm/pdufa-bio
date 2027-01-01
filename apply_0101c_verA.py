# -*- coding: utf-8 -*-
"""apply_0101c_verA.py -- re-verification of five upcoming FDA goal dates a red team said had no source (Jan 1, 2027).

A red-team pass listed five upcoming PDUFA rows as unsourced. Each row's cited page was re-read on its primary
record (WebFetch, Eastern day Jan 1, 2027) and EDGAR full-text search (efts.sec.gov) was run for any later filing
that moves the date. Every date is the sponsor's own statement, word for word, on an SEC filing or the sponsor's
own release, and no later filing changes it. Nothing published changes, so no /corrections entry. Each row gets a
red_team note saying what was re-read; the argenx row also gets evidence_source_url -> argenx's own 6-K copy of
the release on sec.gov (the row cited the GlobeNewswire copy), so pdufa_evidence.py --verify reads an SEC record.

  1. pdufa_argx_2027-02-28 (efgartigimod, pediatric gMG, month only): HELD.
     argenx 6-K exhibit 99.1 filed 2026-10-22 (Q3 2026 results, "October 22, 2026 7:00 AM CET"),
     https://www.sec.gov/Archives/edgar/data/1697862/000169786226000034/a02earningspressreleaseq3.htm :
     "sBLA for VYVGART and VYVGART Hytrulo in pediatric gMG accepted for priority review by the FDA, with a PDUFA
     target action date in February 2027". The row already shows February 2027 as a month (dp "month"), no day.
     EDGAR full text: no argenx filing with "PDUFA" from 2026-10-23 to 2026-12-31.
  2. BioMarin VOXZOGO: HELD, both rows. The red team's "hypochondroplasia, Feb 28, 2027" mixes two rows:
     pdufa_bmrn_2027-02-28 is achondroplasia full approval; pdufa_bmrn_2027-05-30 is hypochondroplasia.
     BioMarin 8-K exhibit 99.1, November 2, 2026,
     https://www.sec.gov/Archives/edgar/data/1048477/000104847726000021/earningsrelease-2nov26ex991.htm :
     "BioMarin's application for full approval of VOXZOGO in children with achondroplasia is under review by the
     FDA, with a PDUFA target action date of February 28, 2027." and "the U.S. Food and Drug Administration (FDA)
     has set a PDUFA target action date of May 30, 2027 for its supplemental NDA to expand the use of VOXZOGO for
     the treatment of HCH". EDGAR full text ("VOXZOGO" "PDUFA", after 2026-11-02): only the Q3 10-Q.
  3. pdufa_mrk_2027-04-22 (IDVYNSO sNDAs): HELD. Merck 8-K exhibit 99.1, Oct. 29, 2026,
     https://www.sec.gov/Archives/edgar/data/310158/000110465926119825/tm2628203d1_ex99-1.htm :
     "U.S. FDA set a PDUFA date for both sNDAs of April 22, 2027." EDGAR full text ("IDVYNSO", after 2026-10-29):
     only the Q3 10-Q.
  4. pdufa_bfri_2027-08-05 (Ameluz AK extremities sNDA): HELD. Biofrontera 8-K exhibit 99.1, December 30, 2026,
     https://www.sec.gov/Archives/edgar/data/1858685/000149315226058715/ex99-1.htm :
     "The Company's supplemental New Drug Application (sNDA) for mild-to-moderate actinic keratoses (AK) on the
     extremities, neck and trunk has a PDUFA target action date of August 5, 2027."
  5. pdufa_bmy_2027-03-11 (Reblozyl with a JAK inhibitor, myelofibrosis): HELD. Bristol Myers Squibb 8-K exhibit
     99.1, July 30, 2026, https://www.sec.gov/Archives/edgar/data/14272/000001427226000018/a2026q2ex991-filing.htm :
     "The FDA granted a Prescription Drug User Fee Act (PDUFA) date of March 11, 2027." EDGAR full text
     ("Reblozyl" "PDUFA", after 2026-07-30): the BMS Q3 10-Q and Q3 slides carry no other Reblozyl date.

Idempotent. Facts only, not investment advice.
"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")

PRE = "2027-01-01: source re-opened by an independent red-team pass (a prior pass had listed this date as unsourced). "
NOTES = {
    "pdufa_argx_2027-02-28": PRE + "argenx 6-K exhibit 99.1 filed 2026-10-22 (Q3 2026 results) reads: \u201csBLA for "
        "VYVGART and VYVGART Hytrulo in pediatric gMG accepted for priority review by the FDA, with a PDUFA target "
        "action date in February 2027\u201d. Month only, as shown. No later argenx SEC filing mentions PDUFA "
        "(EDGAR full text, Oct 23 to Dec 31, 2026).",
    "pdufa_bmrn_2027-02-28": PRE + "BioMarin 8-K exhibit 99.1, November 2, 2026: \u201cBioMarin's application for full "
        "approval of VOXZOGO in children with achondroplasia is under review by the FDA, with a PDUFA target action "
        "date of February 28, 2027.\u201d No later filing changes it (EDGAR full text).",
    "pdufa_bmrn_2027-05-30": PRE + "BioMarin 8-K exhibit 99.1, November 2, 2026: \u201cthe U.S. Food and Drug "
        "Administration (FDA) has set a PDUFA target action date of May 30, 2027 for its supplemental NDA to expand "
        "the use of VOXZOGO for the treatment of HCH\u201d. No later filing changes it (EDGAR full text).",
    "pdufa_mrk_2027-04-22": PRE + "Merck 8-K exhibit 99.1, Oct. 29, 2026: \u201cU.S. FDA set a PDUFA date for both "
        "sNDAs of April 22, 2027.\u201d No later filing changes it (EDGAR full text).",
    "pdufa_bfri_2027-08-05": PRE + "Biofrontera 8-K exhibit 99.1, December 30, 2026: \u201cThe Company\u2019s "
        "supplemental New Drug Application (sNDA) for mild-to-moderate actinic keratoses (AK) on the extremities, "
        "neck and trunk has a PDUFA target action date of August 5, 2027.\u201d",
    "pdufa_bmy_2027-03-11": PRE + "Bristol Myers Squibb 8-K exhibit 99.1, July 30, 2026: \u201cThe FDA granted a "
        "Prescription Drug User Fee Act (PDUFA) date of March 11, 2027.\u201d No later filing changes it (EDGAR full "
        "text).",
}
EXTRA = {
    "pdufa_argx_2027-02-28": {
        "evidence_source_url": "https://www.sec.gov/Archives/edgar/data/1697862/000169786226000034/"
                               "a02earningspressreleaseq3.htm",
    },
}
EXPECT_D = {
    "pdufa_argx_2027-02-28": "2027-02-28", "pdufa_bmrn_2027-02-28": "2027-02-28",
    "pdufa_bmrn_2027-05-30": "2027-05-30", "pdufa_mrk_2027-04-22": "2027-04-22",
    "pdufa_bfri_2027-08-05": "2027-08-05", "pdufa_bmy_2027-03-11": "2027-03-11",
}


def main():
    src = io.open(DATASET, encoding="utf-8").read()
    a, b = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[a:b])
    by_id = {r["id"]: r for r in rows}
    n = 0
    for rid, note in NOTES.items():
        r = by_id.get(rid)
        if r is None:
            print(f"  missing row {rid}; skipped")
            continue
        if r.get("d") != EXPECT_D[rid]:
            print(f"  {rid}: date is {r.get('d')}, not {EXPECT_D[rid]}; left alone")
            continue
        d = r.setdefault("_d", {})
        old = d.get("red_team") or ""
        if not old.startswith(PRE):
            d["red_team"] = note + ((" " + old) if old else "")
            n += 1
        for k, v in EXTRA.get(rid, {}).items():
            if d.get(k) != v:
                d[k] = v
                n += 1
    if n:
        out = src[:a] + json.dumps(rows, indent=1) + src[b:]
        io.open(DATASET, "w", encoding="utf-8", newline="").write(out)
    print(f"apply_0101c_verA: {n} field change(s)")


if __name__ == "__main__":
    main()
