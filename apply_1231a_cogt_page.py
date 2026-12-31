# -*- coding: utf-8 -*-
"""apply_1231a_cogt_page.py -- the Cogent SUMMIT page states which filing set which date (Dec 31, 2026).

Found on the live page Dec 31 (outside audit check): after the goal date moved from 2026-12-30 to 2027-03-30
(Cogent 8-K, Dec 30, 2026; PR 1023), refresh_moved_pdufa_pages.py replaced every "December 30, 2026" on
/pdufa/COGT-bezuclastinib-summit with "March 30, 2027", including text that names a document by its own date:
  * the source link read "Cogent Biosciences 8-K, March 30, 2027" (the 8-K is dated December 30, 2026);
  * the trial sentence read "Per Cogent's August 10, 2026 8-K, the PDUFA date ... is March 30, 2027" (that 8-K
    said December 30, 2026);
  * the meta description credited March 30, 2027 to the August 10 8-K.
This rewrites the two _event_trial_facts.json entries that name the SUMMIT date (SUMMIT and PEAK) so each date is
credited to the filing that stated it, and adds one /corrections entry. refresh_moved_pdufa_pages.py now leaves the
sourced blocks (SRC, TRIAL, CAVEAT) alone; their own builders write them from the row. Idempotent.
Facts only, not investment advice.
"""
import io, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
AUG = "https://www.sec.gov/Archives/edgar/data/1622229/000119312526341315/cogt-ex99_1.htm"
DEC = "https://www.sec.gov/Archives/edgar/data/1622229/000119312526514026/d159866d8k.htm"
SRCS = [{"label": "Cogent Biosciences 8-K, August 10, 2026", "url": AUG},
        {"label": "Cogent Biosciences 8-K, December 30, 2026", "url": DEC}]
NEW = {
    "pdufa_cogt_2026-12-30": {
        # <= 158 characters (enrich_event_pages.py)
        "description": ("Cogent's bezuclastinib NDA for nonadvanced systemic mastocytosis (SUMMIT) has an FDA goal date "
                        "of March 30, 2027, per Cogent's December 30, 2026 8-K."),
        "sentence": ("Per Cogent's August 10, 2026 8-K, the PDUFA date for bezuclastinib in nonadvanced systemic "
                     "mastocytosis (the SUMMIT application) was December 30, 2026; per Cogent's December 30, 2026 8-K, "
                     "the FDA extended it by three months, to March 30, 2027. The PDUFA date for bezuclastinib in GIST "
                     "(PEAK) was November 30, 2026; the FDA approved the GIST application, as Ekitna, on November 24, 2026."),
    },
    "pdufa_cogt_2026-11-30": {
        "sentence": ("Per Cogent's August 10, 2026 8-K, the PDUFA date for bezuclastinib in GIST (the PEAK application) "
                     "was November 30, 2026, and the PDUFA date for bezuclastinib in nonadvanced systemic mastocytosis "
                     "(SUMMIT) was December 30, 2026; per Cogent's December 30, 2026 8-K, the FDA extended the SUMMIT "
                     "date to March 30, 2027."),
    },
}
CORR = {
    "date": "2026-12-31",
    "page": "/pdufa/COGT-bezuclastinib-summit",
    "was": ("After the goal date moved to March 30, 2027, the page credited that date to Cogent's August 10, 2026 8-K "
            "(\"Per Cogent's August 10, 2026 8-K, the PDUFA date ... is March 30, 2027\"), and its source link was "
            "labelled \"Cogent Biosciences 8-K, March 30, 2027\"."),
    "now": ("The August 10, 2026 8-K is credited with the December 30, 2026 date it stated, and the December 30, 2026 "
            "8-K with the move to March 30, 2027; the source link is labelled with the 8-K's own date, December 30, 2026."),
    "source": DEC,
}


def main():
    p = os.path.join(HERE, "_event_trial_facts.json")
    f = json.load(io.open(p, encoding="utf-8"))
    n = 0
    for k, v in NEW.items():
        e = f[k]
        for kk, vv in v.items():
            if e.get(kk) != vv:
                e[kk] = vv; n += 1
        if e.get("sources") != SRCS:
            e["sources"] = SRCS; n += 1
        if e.get("checked") != "2026-12-31":
            e["checked"] = "2026-12-31"; n += 1
    io.open(p, "w", encoding="utf-8").write(json.dumps(f, indent=1, ensure_ascii=False))
    cp = os.path.join(HERE, "_corrections.json")
    c = json.load(io.open(cp, encoding="utf-8"))
    ents = c["entries"]
    if not any(x.get("page") == CORR["page"] and x.get("date") == CORR["date"] for x in ents):
        ents.append(CORR); n += 1
        io.open(cp, "w", encoding="utf-8").write(json.dumps(c, indent=1, ensure_ascii=False) + "\n")
    print(f"{n} change(s)")


if __name__ == "__main__":
    main()
