# -*- coding: utf-8 -*-
"""apply_0101a_day26.py -- OMW 2027-01-01 (ET): two /calendar wording fixes from the Day 26 outside audit (Dec 31,
2026), each checked against the page's own rows. The builder changes are in build_hub_lede.py and link_drug_pages.py;
this script adds their /corrections entries. Idempotent.

1. /calendar "About this calendar": "2 have passed their target date without a published decision." The two rows were
   Savara's MOLBREEVI (goal date Nov 22, 2026, still awaiting the FDA) and Merck's ifinatamab deruxtecan BLA (row dated
   Oct 10, 2026, "Withdrawn Sep 25, 2026 ... no FDA decision"). A withdrawn application is not waiting on a decision, so
   the sentence now reads "1 passed its target date without a published decision. 1 was withdrawn by its sponsor
   before a decision."
2. /calendar and other pages' "Drug pages for the N drugs listed here" footer counted four drugs twice, each a code-name
   page and its brand page for one FDA approval listing the same decision page: Anito-cel / ZENDDMYA (anitocabtagene
   autoleucel, /fda-decision/GILD-2026-12-21), MR-107A-02 / KLADGLO (meloxicam, /fda-decision/VTRS-2026-12-22),
   BBP-418 / Welgemda (ribitol, /fda-decision/BBIO-2026-11-23) and DTX401 / GENGLYCOS (pariglasgene brecaparvovec,
   /fda-decision/RARE-2026-08-19). /calendar's footer read 128 drugs; it now links each once (124). CagriSema / Glemway
   and RINVOQ / Upadacitinib are left: their names do not show they are one drug to the footer's rule (Glemway's brand
   name shares no word with "CagriSema"; the upadacitinib page lists one more decision than the RINVOQ page), and they
   belong to the duplicate drug-page merge the search plan holds until after the Jan 21 read.

    python apply_0101a_day26.py [--dry-run]
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CORR = os.path.join(HERE, "_corrections.json")
DRY = "--dry-run" in sys.argv

ENTRIES = [
    {"date": "2027-01-01", "page": "/calendar",
     "was": "The calendar's summary said \"2 have passed their target date without a published decision\". One of the two was Merck's ifinatamab deruxtecan application, which Merck withdrew on September 25, 2026.",
     "now": "It says 1 passed its target date without a published decision (Savara's MOLBREEVI, goal date November 22, 2026) and 1 was withdrawn by its sponsor before a decision.",
     "source": "https://www.pdufa.bio/pdufa/MRK-ifinatamab-deruxtecan"},
    {"date": "2027-01-01", "page": "/calendar",
     "was": "The calendar's \"Drug pages for the 128 drugs listed here\" list linked four drugs twice, once by code name and once by brand name: Anito-cel and ZENDDMYA, MR-107A-02 and KLADGLO, BBP-418 and Welgemda, DTX401 and GENGLYCOS.",
     "now": "Each of the four is linked once, by the page that lists the same FDA decision, and the count reads 124 drugs.",
     "source": "https://www.pdufa.bio/fda-decision/GILD-2026-12-21"},
]


def main():
    raw = io.open(CORR, encoding="utf-8").read()
    cor = json.loads(raw)
    n = 0
    for e in ENTRIES:
        if not any(x.get("page") == e["page"] and x.get("was") == e["was"] for x in cor["entries"]):
            cor["entries"].append(dict(e))
            n += 1
    if n and not DRY:
        io.open(CORR, "w", encoding="utf-8", newline="").write(
            json.dumps(cor, indent=1, ensure_ascii=raw.isascii()) + ("\n" if raw.endswith("\n") else ""))
    print(f"{n} correction(s) {'would be ' if DRY else ''}added")
    return 0


if __name__ == "__main__":
    sys.exit(main())
