# -*- coding: utf-8 -*-
"""apply_0102k_readouts.py -- 40 company-stated 2027 readouts pdufa.bio did not list, and one duplicate removed (Jan 2, 2027 ET).

Companies whose 2027 readouts were missing: most had no row on the site at all. Found by checking company releases,
SEC filings and decks name by name on Jan 2, 2027.

How each row was checked: one reader found the company's newest statement and wrote the row; a second reader, given
only the ticker, drug, trial and source link (not the timing), opened the source and wrote down the timing it states.
Only rows where both readings agree are here. The second reader also looked for a later statement (stop, hold, delay,
results already out, company bought or delisted) and read the ClinicalTrials.gov record where one is given; the
registry is context only, the window is always the company's own.

Rows live in apply_0102k_rows.json. Idempotent. Facts only, not investment advice.

    python apply_0102k_readouts.py [--dry-run]
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
ROWS = os.path.join(HERE, "apply_0102k_rows.json")
CORR = os.path.join(HERE, "_corrections.json")
DRY = "--dry-run" in sys.argv
DAY = "2027-01-02"   # Eastern day the sources were read (fixed, so a rerun writes the same)
UA = "2027-01-02T10:00:00Z"

# Vaxart's oral COVID-19 Phase 2b readout was listed twice from the same Nov 5, 2026 release ("by mid-year 2027").
# The row whose window ends June 30, 2027 is right; this one ran to Dec 31, 2027.
DROP = "readout_vxrt_2027-12-31-oral"
ENTRY = {
    "date": DAY,
    "page": "/ticker/VXRT",
    "was": ("Vaxart's oral COVID-19 vaccine Phase 2b topline was listed twice, once in a window ending June 30, 2027 "
            "and once in a window ending December 31, 2027."),
    "now": ("Listed once, in the first half of 2027. Vaxart's third quarter release of November 5, 2026 says \u201cby "
            "mid-year 2027\u201d."),
    "source": "https://www.sec.gov/Archives/edgar/data/72444/000143774926035275/ex_1039446.htm",
}


def build(o):
    sec = "sec.gov" in o["url"]
    dd = {
        "nct_id": None, "indication": o["indication"], "market_cap_usd": None,
        "program": o["program"], "trial": o["trial"],
        "guided_precision": o["gp"], "guided_window": o["gw"], "guided_label": o["label"],
        "guided_form": o["form"], "guided_filed": o["filed"], "guidance_text": o["quote"],
        "source_url": o["url"], "source": "company guidance (%s)" % ("SEC filing" if sec else "company release"),
        "readout_described": o["what"], "date_quote": o["quote"],
        "red_team": (DAY + ": timing copied from the company's own document, then read again at the source by a "
                     "second reader who was not shown the first reading; both readings agree."),
        "date_history": [{"date": o["d"], "note": "created %s from the company's own statement (%s, %s)"
                          % (DAY, o["form"], o["filed"])}],
        "ta_basis": "indication named in company source: " + o["indication"], "listing": o["listing"],
    }
    if o["nct"]:
        dd["registry_context"] = {"nct": o["nct"], "status": o["nct_status"], "pcd": o["pcd"], "checked": DAY,
                                  "note": "context only; the row's window is the company's statement"}
    return {"id": o["id"], "t": o["t"], "company": o["company"], "d": o["d"], "dp": o["dp"], "name": o["name"],
            "type": "Readout", "ta": o["ta"], "cap": "", "st": "Guided", "url": o["url"], "ua": UA, "_d": dd}


def main():
    src = io.open(DATASET, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    asc = src[i:j].isascii()
    ids = {r["id"] for r in rows}
    ch = []
    for o in json.load(io.open(ROWS, encoding="utf-8")):
        if o["id"] in ids:
            continue
        rows.append(build(o))
        ch.append("+ " + o["id"])
    for r in rows:   # one spelling per company: the one Lisata's own releases use
        if r["t"] == "LSTA" and r["company"] != "Lisata Therapeutics, Inc.":
            r["company"] = "Lisata Therapeutics, Inc."
            ch.append("~ company name " + r["id"])
    if any(r["id"] == DROP for r in rows):
        rows = [r for r in rows if r["id"] != DROP]
        ch.append("- " + DROP)
    if ch and not DRY:
        out = src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:]
        json.loads(out[out.index("["):out.rindex("]") + 1])
        io.open(DATASET, "w", encoding="utf-8", newline="").write(out)
    raw = io.open(CORR, encoding="utf-8").read()
    c = json.loads(raw)
    if not any(e.get("page") == ENTRY["page"] and e.get("was") == ENTRY["was"] for e in c["entries"]):
        c["entries"].append(ENTRY)
        ch.append("+ correction " + ENTRY["page"])
        if not DRY:
            io.open(CORR, "w", encoding="utf-8").write(json.dumps(c, indent=1, ensure_ascii=False) +
                                                      ("\n" if raw.endswith("\n") else ""))
    for x in ch:
        print("  " + x)
    print("%d change(s)%s" % (len(ch), " (dry run)" if DRY else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
