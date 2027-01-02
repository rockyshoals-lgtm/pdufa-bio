# -*- coding: utf-8 -*-
"""apply_0102i_windows.py -- company-stated Phase 2/3 data windows in 2027 and 2028 that pdufa.bio did not list,
found by an OMW window pass on the Eastern day Jan 2, 2027.

Every source was read with WebFetch on the Eastern day Jan 2, 2027 (the fetch tool served stored copies of the SEC
exhibits); EDGAR full-text search (efts.sec.gov) was used to find the leads and any newer statement. Quotes are the
companies' own words. RULE 1: dates are the companies' calendar words; read ~09:00-10:00 UTC Jan 2, 2027 = 4:00-5:00
AM ET Jan 2 = 1:00-2:00 AM PT Jan 2. Both companies still trade (Sanofi ADSs on Nasdaq as SNY, EDGAR ticker SNY;
Kiniksa on Nasdaq as KNSA); neither is a target in acquisitions.json, and no Form 25 or 15 turned up in the
full-text searches below.

Sanofi (Nasdaq: SNY), Q3 2026 results release, 6-K filed 2026-10-30 (dateline "October 30, 2026"):
https://www.sec.gov/Archives/edgar/data/1121404/000112140426000009/pressreleaseq32026english.htm
Table "Anticipated major upcoming pipeline milestones" (page 6 onward). Read twice, the second time cell by cell in
source order: the year sits in the first column of the first row of its block and the medicine in the second column
of the first row of its sub-block; empty cells below repeat them. Each row below is one table row whose event cell
reads "phase 3 data" or "phase 2 data". The table names no trial, so the rows name none (precedent: Novo's
efruxifermin "Phase 3 (F2-F3)" row). Quotes follow the site's table convention (heading ... year ... cells).
 1. readout_sny_2027-12-31-riliprubart    2027 | riliprubart | chronic inflammatory demyelinating polyneuropathy | phase 3 data
 2. readout_sny_2027-12-31-fitusiran      2027 | fitusiran | hemophilia A/B | phase 3 data (12 years+)
 3. readout_sny_2027-12-31-brivekimig     2027 | brivekimig | hidradenitis suppurativa | phase 2 data
 4. readout_sny_2027-12-31-lunsekimig     2027 | lunsekimig | asthma, high risk | phase 2 data
 5. readout_sny_2027-12-31-sp0202         2027 | SP0202 | pneumococcal disease | phase 3 data
 6. readout_sny_2027-12-31-sp0218         2027 | SP0218 | yellow fever | phase 3 data
 7. readout_sny_2028-12-31-duvakitug      2028 | duvakitug | ulcerative colitis | phase 3 data
 8. readout_sny_2028-12-31-wayrilz-igg4   2028 | Wayrilz | IgG4-related disease | phase 3 data
 9. readout_sny_2028-12-31-wayrilz-waiha  2028 | Wayrilz | warm autoimmune hemolytic anemia | phase 3 data
10. readout_sny_2028-12-31-sarclisa-smm   2028 | Sarclisa | smouldering MM | phase 3 data
11. readout_sny_2028-12-31-frexalimab-rms 2028 | frexalimab | relapsing multiple sclerosis (MS) | phase 3 data
12. readout_sny_2028-12-31-frexalimab-spms 2028 | frexalimab | secondary progressive MS | phase 3 data
Held: "Anxu | graft-versus-host disease, third line | phase 3 data" (2027): the release never gives Anxu's generic
name (it says only that Anxu launched in China in Q2 for myelofibrosis), so the medicine can't be named for readers.
Newer statements: EDGAR full-text search Oct 31, 2026 to Jan 4, 2027 for frexalimab, duvakitug, riliprubart,
fitusiran, Wayrilz (15 hits, none from Sanofi; Teva's Nov 3 release names duvakitug only for a 2025 milestone
payment) and for brivekimig, lunsekimig, SP0202, SP0218, Sarclisa (1 hit, ALX Oncology 10-Q). No Sanofi filing
changes the table. Site check: Sanofi's only open readout row is the FSGS/MCD Phase 2a umbrella estimate
(readout_sny_2026-12-15, NCT06500702, frexalimab/brivekimig/rilzabrutinib), a different trial and indication.

Kiniksa Pharmaceuticals International, plc (Nasdaq: KNSA), Q3 2026 results release, 8-K exhibit 99.1
("London - October 27, 2026"): https://www.sec.gov/Archives/edgar/data/1730430/000173043026000037/knsa-ex99d1.htm
13. readout_knsa_2027-12-31-pastorale: KPL-387 Phase 3 pivotal PASTORALE (recurrent pericarditis). Subheadline:
    "KPL-387 pivotal Phase 3 data expected in 2H 2027". Body: "Kiniksa is enrolling and dosing patients in the Phase 3
    pivotal trial of KPL-387 in recurrent pericarditis, PASTORALE"; forward-looking statements: "our expectation to
    have data from our pivotal Phase 3 trial of KPL-387 in recurrent pericarditis in the second half of 2027".
    2027-H2. EDGAR full-text search for KPL-387, Oct 28, 2026 to Jan 4, 2027: no hits. EDGAR full text "KNSA" over the
    same dates: insider Form 4s for Kiniksa through Dec 10, 2026, no Form 25, 15, 425, S-4 or tender filing. The
    site had no KNSA rows (PR 1097's branch has none either).

No /corrections entry: nothing published was wrong (all rows are new). Rejected leads are in the notes file
(r0102i/win2028.md).

Idempotent. Facts only, not investment advice.

    python apply_0102i_windows.py [--dry-run]
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
DRY = "--dry-run" in sys.argv
DAY = "2027-01-02"          # Eastern day read (fixed so a rerun writes the same)
UA = "2027-01-02T10:00:00Z"
SWEEP = (f"{DAY}: found by an OMW window pass (EDGAR full-text search, 8-K and 6-K, Sep 1, 2026 to Jan 4, 2027); "
         "quote, program, timing and date copied from the company's own statement, re-read by a red-team pass; the "
         "ticker still trades (no Form 25 or 15, not a target in acquisitions.json). ")

PRECISION = {"quarter": ("quarter", "quarter"), "half": ("year", "half"), "year": ("year", "year")}


def row(rid, t, company, d, prec, window, label, name, ta, url, form, filed, quote, described, indication,
        program, trial, red, listing, dupkey, source="company guidance (SEC filing)"):
    dp, gp = PRECISION[prec]
    dd = {
        "nct_id": None,
        "indication": indication,
        "market_cap_usd": None,
        "program": program,
        "trial": trial,
        "guided_precision": gp,
        "guided_window": window,
        "guided_label": label,
        "guided_form": form,
        "guided_filed": filed,
        "guidance_text": quote,
        "source_url": url,
        "source": source,
        "readout_described": described,
        "date_quote": quote,
        "red_team": SWEEP + red,
        "date_history": [{"date": d, "note": f"created {DAY} from the company's own statement ({form} {filed})"}],
        "ta_basis": f"indication named in company source: {indication}",
        "listing": listing,
    }
    return dupkey, {"id": rid, "t": t, "company": company, "d": d, "dp": dp, "name": name, "type": "Readout",
                    "ta": ta, "cap": "", "st": "Guided", "url": url, "ua": UA, "_d": dd}


SNY_URL = "https://www.sec.gov/Archives/edgar/data/1121404/000112140426000009/pressreleaseq32026english.htm"
SNY_FORM = "6-K (third quarter 2026 results release)"
SNY_HEAD = "Anticipated major upcoming pipeline milestones"
SNY_LIST = "Nasdaq: SNY (ADS; EDGAR company record ticker SNY, CIK 1121404)"
SNY_RED = ("Table \u201cAnticipated major upcoming pipeline milestones\u201d in the release dated \u201cOctober 30, "
           "2026\u201d, read twice (the second time cell by cell in source order): the year is printed once at the top "
           "of its block and the medicine once at the top of its rows, with empty cells below. The row states the "
           "medicine, indication, phase and year only; the table names no trial. EDGAR full-text search Oct 31, 2026 "
           "to Jan 4, 2027 for the medicine names found no newer Sanofi filing. ")


def sny(slug, year, med, indication_cell, event, name, ta, indication, program, trial, dupkey, extra=""):
    quote = f"{SNY_HEAD} ... {year} ... {med} ... {indication_cell} ... {event}"
    return row(f"readout_sny_{year}-12-31-{slug}", "SNY", "Sanofi", f"{year}-12-31", "year", str(year),
               f"in {year}", name, ta, SNY_URL, SNY_FORM, "2026-10-30", quote, event, indication, program, trial,
               SNY_RED + extra, SNY_LIST, dupkey)


KNSA_URL = "https://www.sec.gov/Archives/edgar/data/1730430/000173043026000037/knsa-ex99d1.htm"

ROWS = [
    sny("riliprubart", 2027, "riliprubart", "chronic inflammatory demyelinating polyneuropathy", "phase 3 data",
        "riliprubart Phase 3 data (CIDP)", "CNS", "chronic inflammatory demyelinating polyneuropathy (CIDP)",
        "riliprubart", "Phase 3 (trial not named in the table)", "chronic inflammatory demyelinating",
        "The next row of the block is a US and EU regulatory submission for riliprubart, also 2027."),
    sny("fitusiran", 2027, "fitusiran", "hemophilia A/B", "phase 3 data (12 years+)",
        "fitusiran Phase 3 data, 12 years and older (hemophilia A/B)", "Hematology",
        "hemophilia A or B (12 years and older)", "fitusiran", "Phase 3, 12 years+ (trial not named in the table)",
        "fitusiran", "The next row is an EU and Japan regulatory submission for fitusiran, also 2027."),
    sny("brivekimig", 2027, "brivekimig", "hidradenitis suppurativa", "phase 2 data",
        "brivekimig Phase 2 data (hidradenitis suppurativa)", "Dermatology", "hidradenitis suppurativa",
        "brivekimig", "Phase 2 (trial not named in the table)", "hidradenitis"),
    sny("lunsekimig", 2027, "lunsekimig", "asthma, high risk", "phase 2 data",
        "lunsekimig Phase 2 data (high-risk asthma)", "Respiratory", "asthma, high risk", "lunsekimig",
        "Phase 2 (trial not named in the table)", "lunsekimig"),
    sny("sp0202", 2027, "SP0202", "pneumococcal disease", "phase 3 data",
        "SP0202 pneumococcal vaccine Phase 3 data", "Infectious", "pneumococcal disease", "SP0202 (vaccine)",
        "Phase 3 (trial not named in the table)", "sp0202",
        "The 2028 block lists a US and EU regulatory submission for SP0202."),
    sny("sp0218", 2027, "SP0218", "yellow fever", "phase 3 data",
        "SP0218 yellow fever vaccine Phase 3 data", "Infectious", "yellow fever", "SP0218 (vaccine)",
        "Phase 3 (trial not named in the table)", "sp0218",
        "The next row is an EU regulatory submission for SP0218 (2027); the 2028 block lists a US submission."),
    sny("duvakitug", 2028, "duvakitug", "ulcerative colitis", "phase 3 data",
        "duvakitug Phase 3 data (ulcerative colitis)", "Gastroenterology", "ulcerative colitis", "duvakitug",
        "Phase 3 (trial not named in the table)", "duvakitug",
        "Partner Teva (NYSE: TEVA) has no duvakitug row on the site; its Nov 3, 2026 release names duvakitug only "
        "for a 2025 milestone payment, with no timing."),
    sny("wayrilz-igg4", 2028, "Wayrilz", "IgG4-related disease", "phase 3 data",
        "Wayrilz (rilzabrutinib) Phase 3 data (IgG4-related disease)", "Immunology", "IgG4-related disease",
        "Wayrilz (rilzabrutinib)", "Phase 3 (trial not named in the table)", "igg4",
        "The next row is a US and EU regulatory submission (2028)."),
    sny("wayrilz-waiha", 2028, "Wayrilz", "warm autoimmune hemolytic anemia", "phase 3 data",
        "Wayrilz (rilzabrutinib) Phase 3 data (warm autoimmune hemolytic anemia)", "Hematology",
        "warm autoimmune hemolytic anemia (wAIHA)", "Wayrilz (rilzabrutinib)",
        "Phase 3 (trial not named in the table)", "warm autoimmune",
        "The medicine cell is empty on this row; it sits under the Wayrilz IgG4-related disease rows of the 2028 "
        "block. The next row is a US and EU regulatory submission (2028)."),
    sny("sarclisa-smm", 2028, "Sarclisa", "smouldering MM", "phase 3 data",
        "Sarclisa (isatuximab) Phase 3 data (smouldering multiple myeloma)", "Oncology",
        "smouldering multiple myeloma", "Sarclisa (isatuximab)", "Phase 3 (trial not named in the table)", "smould"),
    sny("frexalimab-rms", 2028, "frexalimab", "relapsing multiple sclerosis (MS)", "phase 3 data",
        "frexalimab Phase 3 data (relapsing multiple sclerosis)", "CNS", "relapsing multiple sclerosis",
        "frexalimab", "Phase 3 (trial not named in the table)", "relapsing multiple sclerosis"),
    sny("frexalimab-spms", 2028, "frexalimab", "secondary progressive MS", "phase 3 data",
        "frexalimab Phase 3 data (secondary progressive multiple sclerosis)", "CNS",
        "secondary progressive multiple sclerosis", "frexalimab", "Phase 3 (trial not named in the table)",
        "secondary progressive",
        "The medicine cell is empty on this row; it sits under the frexalimab relapsing MS rows of the 2028 block."),
    row("readout_knsa_2027-12-31-pastorale", "KNSA", "Kiniksa Pharmaceuticals International, plc", "2027-12-31",
        "half", "2027-H2", "2H 2027", "KPL-387 Phase 3 PASTORALE data (recurrent pericarditis)", "Cardiovascular",
        KNSA_URL, "8-K exhibit 99.1 (third quarter 2026 results)", "2026-10-27",
        "KPL-387 pivotal Phase 3 data expected in 2H 2027",
        "pivotal Phase 3 data", "recurrent pericarditis", "KPL-387 (monthly subcutaneous anti-IL-1R1 antibody)",
        "PASTORALE (pivotal Phase 3, randomized withdrawal)",
        "The quote is a subheadline of the release dated October 27, 2026 (London). The body says "
        "\u201cKiniksa is enrolling and dosing patients in the Phase 3 pivotal trial of KPL-387 in recurrent "
        "pericarditis, PASTORALE\u201d, and the forward-looking statements list \u201cour expectation to have data "
        "from our pivotal Phase 3 trial of KPL-387 in recurrent pericarditis in the second half of 2027\u201d. EDGAR "
        "full-text search for KPL-387, Oct 28, 2026 to Jan 4, 2027: no hits, so no newer timing.",
        "Nasdaq: KNSA (Kiniksa 8-K exhibit 99.1, October 27, 2026: \u201cKiniksa Pharmaceuticals International, plc "
        "(Nasdaq: KNSA)\u201d)", "kpl-387"),
]


def main():
    src = io.open(DATASET, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    asc = src[i:j].isascii()
    ids = {r["id"] for r in rows}
    ch = []
    for key, r in ROWS:
        if r["id"] in ids:
            continue
        assert not any(x.get("t") == r["t"] and x.get("type") == "Readout" and key in json.dumps(x).lower()
                       for x in rows), r["id"]
        blob = json.dumps(r, ensure_ascii=False)
        assert "\u2014" not in blob and "\u2013" not in blob and "\x08" not in blob, r["id"]
        assert r["d"][:4] in r["_d"]["guidance_text"], r["id"]
        rows.append(json.loads(json.dumps(r)))
        ch.append(f"+ {r['id']}")
    if ch and not DRY:
        out = src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:]
        json.loads(out[out.index("["):out.rindex("]") + 1])
        io.open(DATASET, "w", encoding="utf-8", newline="").write(out)
    for x in ch:
        print("  " + x)
    print(f"{len(ch)} change(s){' (dry run)' if DRY else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
