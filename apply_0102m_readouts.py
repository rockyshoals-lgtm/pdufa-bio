# -*- coding: utf-8 -*-
"""apply_0102m_readouts.py -- 35 company-stated 2027 readouts from seven larger companies (Jan 2, 2027 ET).

AbbVie (pipeline deck as of Oct 30, 2026, 2027 column of 'Anticipated Key Pipeline Events'), AstraZeneca (Q3 2026
clinical trials appendix, the trial's own 'Data anticipated' line), Novartis, Roche, Sarepta and Telix decks.
Left out: every volrustomig trial (AstraZeneca stopped the program on Dec 22, 2026, after the appendix was
published), trials already listed under a partner, and early trials whose first results are already public.

How each row was checked: one reader found the company's newest statement and wrote the row; a second reader, given
only the ticker, drug, trial and source link (not the timing), opened the source and wrote down the timing it states.
Only rows where both readings agree are here. The second reader also looked for a later statement (stop, hold, delay,
results already out, company bought or delisted) and read the ClinicalTrials.gov record where one is given; the
registry is context only, the window is always the company's own.

Rows live in apply_0102m_rows.json. Idempotent. Facts only, not investment advice.

    python apply_0102m_readouts.py [--dry-run]
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
ROWS = os.path.join(HERE, "apply_0102m_rows.json")
CORR = os.path.join(HERE, "_corrections.json")
DRY = "--dry-run" in sys.argv
DAY = "2027-01-02"   # Eastern day the sources were read (fixed, so a rerun writes the same)
UA = "2027-01-02T10:00:00Z"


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
    if ch and not DRY:
        out = src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:]
        json.loads(out[out.index("["):out.rindex("]") + 1])
        io.open(DATASET, "w", encoding="utf-8", newline="").write(out)
    for x in ch:
        print("  " + x)
    print("%d change(s)%s" % (len(ch), " (dry run)" if DRY else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
