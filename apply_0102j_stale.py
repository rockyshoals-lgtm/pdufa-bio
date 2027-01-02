# -*- coding: utf-8 -*-
"""apply_0102j_stale.py -- OMW 2027-01-02 (Eastern day): open or resolved readout rows whose published facts went stale
because the company's own record moved on (an earlier results release, a completed acquisition, a new company name).

Scope read (notes: .task-notes/.../r0102j/stale.md): every open readout and PDUFA row whose date or window ended on or
before 2027-01-01 (124 rows), and every open row at a company that was acquired, delisted or renamed per
acquisitions.json and ticker_listing.json (OGN, SUPN, HOWL/AMBX, RNA, KPTI, INSM, RYTM, SLN, OPK, LSTA). Three changes:

1. readout_avir_2026-09-15 (Atea, C-BEYOND, NCT06868264). The row was resolved on 2026-12-11 from Atea's Nov 9, 2026
   third-quarter release ("Sponsor release 2026-11-09"), with the note that an earlier release may exist. It does:
   Atea's own release "Atea Pharmaceuticals Meets Both Its Primary and Secondary Endpoints in the Phase 3 C-BEYOND
   North America Trial Evaluating Bemnifosbuvir/Ruzasvir for Hepatitis C Virus", dateline "BOSTON, July 28, 2026
   (GLOBE NEWSWIRE)", names C-BEYOND and NCT06868264 and says "These results achieved the primary endpoint of
   statistical non-inferiority". Source: Atea IR copy https://ir.ateapharma.com/node/10461/pdf (GlobeNewswire text at
   https://www.biospace.com/press-releases/atea-pharmaceuticals-meets-both-its-primary-and-secondary-endpoints-in-the-phase-3-c-beyond-north-america-trial-evaluating-bemnifosbuvir-ruzasvir-for-hepatitis-c-virus).
   The resolution now shows that release and date. No time of day is printed, so no readout_reported_manual.json
   entry (that file drives a release-day price reaction).

2. readout_ogn_2026-10-15 (Organon, tapinarof pediatric plaque psoriasis, registry estimate NCT05172726) is retired.
   Organon is no longer a public company: its Form 8-K of December 11, 2026 states that Sun Pharmaceutical Holdings
   USA, Inc. "completed the previously announced acquisition of Organon & Co." and that "The Company Common Stock
   ceased trading prior to the opening of the market on December 11, 2026"
   (https://www.sec.gov/Archives/edgar/data/1821825/000119312526493929/d269449d8k.htm). pdufa.bio lists catalysts of
   US-listed companies only (David, Dec 25, 2026: "public only"), the same rule the MIUDELLA row left under (#1093).
   Organon's past FDA decisions stay as history. /drug/tapinarof (built from this row alone) and its old alias /drug/pediatric-plaque-psoriasis 301 to
   /ticker/OGN (_drug_pages_retired.json); the deal page for Sun Pharma / Organon is the deals tracker's and is not touched here.

3. readout_supn_2026-12-15 (BIS-001ER, NCT03474770): company name "Supernus Pharmaceuticals, Inc." -> "Supernus, Inc.".
   Supernus, Inc. release, "ROCKVILLE, Md., Nov. 02, 2026": "Supernus, Inc. (Nasdaq: SUPN)"; "Combined entity will
   operate as Supernus, Inc."; "begin trading on the Nasdaq Global Market under the ticker symbol "SUPN" on November 3,
   2026"; "Supernus Pharmaceuticals, Inc. will be delisted from Nasdaq"
   (https://biospace.com/press-releases/supernus-and-indivior-complete-merger-creating-a-diversified-cns-biopharmaceutical-leader).
   Ticker SUPN is unchanged, so the hub address and tests are unchanged.

Each change to a published fact gets one _corrections.json entry dated 2027-01-02. Idempotent. Facts only, not
investment advice. RULE 1: all dates are Eastern calendar days as the companies print them.

    python apply_0102j_stale.py [--dry-run]
"""
import argparse
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
CORR = os.path.join(HERE, "_corrections.json")
RETIRED_FILE = os.path.join(HERE, "_drug_pages_retired.json")
DAY = "2027-01-02"

AVIR_ID = "readout_avir_2026-09-15"
AVIR_RES = {
    "state": "sponsor_release",
    "date": "2026-07-28",
    "headline": "Atea Pharmaceuticals Meets Both Its Primary and Secondary Endpoints in the Phase 3 C-BEYOND North "
                "America Trial Evaluating Bemnifosbuvir/Ruzasvir for Hepatitis C Virus",
    "url": "https://ir.ateapharma.com/node/10461/pdf",
    "checked": DAY,
    "reviewed": DAY,
    "basis": "read by hand 2027-01-02: Atea's release dated \u201cBOSTON, July 28, 2026 (GLOBE NEWSWIRE)\u201d names "
             "C-BEYOND and NCT06868264, this row's trial, and says \u201cThese results achieved the primary endpoint of "
             "statistical non-inferiority\u201d; it replaces the Nov 9, 2026 third-quarter release the row showed "
             "since 2026-12-11, which says the topline was announced in July 2026; no time of day is printed",
}

OGN_ID = "readout_ogn_2026-10-15"
OGN_PAGES = {"tapinarof": "/ticker/OGN", "pediatric-plaque-psoriasis": "/ticker/OGN"}

SUPN_ID = "readout_supn_2026-12-15"
SUPN_OLD, SUPN_NEW = "Supernus Pharmaceuticals, Inc.", "Supernus, Inc."
SUPN_LISTING = ("Nasdaq: SUPN (Supernus, Inc., the combined company of Supernus Pharmaceuticals, Inc. and Indivior "
                "Pharmaceuticals, Inc., trading as SUPN from November 3, 2026; Supernus, Inc. release, Nov. 2, 2026)")

CORRECTIONS = [
    {"date": DAY, "page": "/ticker/AVIR",
     "was": "Atea's Phase 3 C-BEYOND trial of bemnifosbuvir/ruzasvir (NCT06868264) was listed as reported in a sponsor "
            "release of November 9, 2026 (Atea's third-quarter 2026 results release).",
     "now": "Atea first reported the C-BEYOND topline on July 28, 2026: \u201cThese results achieved the primary "
            "endpoint of statistical non-inferiority\u201d. The row now shows that release and date.",
     "source": "Atea Pharmaceuticals press release, July 28, 2026 (GlobeNewswire): https://ir.ateapharma.com/node/10461/pdf"},
    {"date": DAY, "page": "/ticker/OGN",
     "was": "Organon's Phase 3 study of tapinarof in pediatric plaque psoriasis (NCT05172726) was listed as an open "
            "readout, with an estimated October 2026 window and no topline found.",
     "now": "Removed: Organon is no longer a public company. Sun Pharma completed its acquisition of Organon on "
            "December 11, 2026 and Organon's common stock ceased trading before the market opened that day. pdufa.bio "
            "lists catalysts of US-listed companies only; Organon's past FDA decisions stay on the site as history.",
     "source": "Organon Form 8-K, December 11, 2026: https://www.sec.gov/Archives/edgar/data/1821825/000119312526493929/d269449d8k.htm"},
    {"date": DAY, "page": "/ticker/SUPN",
     "was": "The BIS-001ER (huperzine A) readout row (NCT03474770) named the company Supernus Pharmaceuticals, Inc.",
     "now": "The row names the company Supernus, Inc., the name the combined company of Supernus Pharmaceuticals and "
            "Indivior Pharmaceuticals has used since the merger closed on November 2, 2026. The ticker is still SUPN.",
     "source": "Supernus, Inc. press release, November 2, 2026 (GlobeNewswire, BioSpace copy): "
               "https://biospace.com/press-releases/supernus-and-indivior-complete-merger-creating-a-diversified-cns-biopharmaceutical-leader"},
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    by = {r["id"]: r for r in rows}
    n = 0

    r = by.get(AVIR_ID)
    if r is not None:
        assert r["t"] == "AVIR" and (r["_d"].get("nct_id") or {}).get("nct") == "NCT06868264", AVIR_ID
        old = r["_d"].get("resolution") or {}
        if old.get("date") != AVIR_RES["date"]:
            r["_d"]["resolution"] = dict(AVIR_RES)
            n += 1
            print(f"{AVIR_ID}: sponsor release {old.get('date')} -> {AVIR_RES['date']}")

    if OGN_ID in by:
        r = by[OGN_ID]
        assert r["t"] == "OGN" and r["st"] == "Estimated", OGN_ID
        rows = [x for x in rows if x.get("id") != OGN_ID]
        n += 1
        print(f"{OGN_ID}: retired (Organon acquired by Sun Pharma, closed 2026-12-11)")

    r = next((x for x in rows if x.get("id") == SUPN_ID), None)
    if r is not None:
        assert r["t"] == "SUPN", SUPN_ID
        if r["company"] != SUPN_NEW:
            assert r["company"] == SUPN_OLD, r["company"]
            r["company"] = SUPN_NEW
            r["_d"]["listing"] = SUPN_LISTING
            n += 1
            print(f"{SUPN_ID}: company -> {SUPN_NEW}")

    corr = json.load(io.open(CORR, encoding="utf-8"))
    have = {(e.get("date"), e.get("page"), e.get("was")) for e in corr["entries"]}
    add = [e for e in CORRECTIONS if (e["date"], e["page"], e["was"]) not in have]
    ret = json.load(io.open(RETIRED_FILE, encoding="utf-8"))
    ret_new = {k: v for k, v in OGN_PAGES.items() if ret.get("pages", {}).get(k) != v}
    print(f"{n} row change(s), {len(add)} correction(s), {len(ret_new)} retired page(s)")
    if a.dry_run:
        print("--dry-run: nothing written")
        return 0
    if n:
        io.open(DATASET, "w", encoding="utf-8", newline="").write(
            src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    if add:
        corr["entries"].extend(add)
        io.open(CORR, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
    if ret_new:
        ret.setdefault("pages", {}).update(ret_new)
        io.open(RETIRED_FILE, "w", encoding="utf-8").write(json.dumps(ret, indent=1, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
