# -*- coding: utf-8 -*-
"""apply_0102a_howland.py -- record two calendar-label fixes that went live on November 21, 2026 with no
_corrections.json entry (OMW, Jan 1, 2027 Eastern).

Why now: Tim Howland's daily briefing (timhowland.com/daily, the "-news" editions) quotes pdufa.bio. Its editions of
November 12, 16 and 19, 2026 said pdufa.bio listed Vertex's povetacicept for lupus nephritis as well as IgA nephropathy,
and that the FDA application covers IgA nephropathy only. He was right. fix_calendar_row_labels.py (round-4 currency
audit, November 21, 2026) replaced that label and a wrong Cogent label, but the fixes never reached /corrections.
The site rule is one /corrections entry for every fix to a published fact, so both are recorded here. Nothing on the
site changes except /corrections; both labels have read correctly since November 21, 2026.

Evidence that the labels were published: fix_calendar_row_labels.py's own docstring (the /calendar hub said
"Lupus nephritis, IgA nephropathy" for /pdufa/VRTX-povetacicept; /calendar/2026/december said "CGT9486: Advanced
Gastrointestinal Stromal Tumors" for the December 30 Cogent row) and _calendar_row_labels.json ("Not lupus nephritis.";
"GIST is the separate November 30 application."). Pages read Jan 1, 2027 (WebFetch, fetch-tool stored copies noted):

1. /calendar, Vertex povetacicept row. Vertex Q2 2026 results, 8-K exhibit 99.1
   (https://www.sec.gov/Archives/edgar/data/875320/000087532026000256/ex-991_q22026.htm, stored copy Aug 3, 2026):
   "The U.S. FDA accepted the BLA submission for accelerated approval of povetacicept for adults with IgAN" and
   "assigned a PDUFA target action date of November 30, 2026." No lupus nephritis in the application. The goal date has
   since moved to no later than February 28, 2027 (Vertex release, Nov 25, 2026); the row already says so.

2. /calendar/2026/december, Cogent December 30, 2026 row. Cogent 8-K exhibit 99.1, August 10, 2026
   (https://www.sec.gov/Archives/edgar/data/1622229/000119312526341315/cogt-ex99_1.htm, stored copy Aug 12, 2026):
   "Potential FDA approval of bezuclastinib in GIST - PDUFA date of November 30, 2026" and "Potential FDA approval of
   bezuclastinib in NonAdvSM - PDUFA date of December 30, 2026". The December 30 application is nonadvanced systemic
   mastocytosis, not GIST. (That goal date has since moved to March 30, 2027: Cogent 8-K, Dec 30, 2026; the row already
   says so.)

Entries are dated 2027-01-01, the Eastern day they were recorded; each names November 21, 2026 as the day the fix
went live. Idempotent. Facts only; not investment advice.

    python apply_0102a_howland.py [--dry-run]
"""
import io
import json
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # noqa: BLE001
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
CORR = os.path.join(HERE, "_corrections.json")
DAY = "2026-11-21"   # _corrections.json: "date" is when the fix went live (red team, Jan 1, 2027)

VRTX_URL = "https://www.sec.gov/Archives/edgar/data/875320/000087532026000256/ex-991_q22026.htm"
COGT_URL = "https://www.sec.gov/Archives/edgar/data/1622229/000119312526341315/cogt-ex99_1.htm"

ENTRIES = [
    {"date": DAY, "page": "/calendar",
     "was": ("The Vertex povetacicept row on /calendar gave the application as \"Lupus nephritis, IgA nephropathy\", "
             "until November 21, 2026. The FDA application covers IgA nephropathy, not lupus nephritis."),
     "now": ("The row reads \"Povetacicept (ALPN-303): IgA nephropathy\"; since the goal date moved to no later "
             "than February 28, 2027 (Vertex release, November 25, 2026), it sits on /calendar/2027/february. The fix went live on November 21, 2026; this "
             "entry was added on January 1, 2027, when a later check found the fix had no entry."),
     "source": ("Vertex second quarter 2026 results (SEC Form 8-K, Exhibit 99.1): \"The U.S. FDA accepted the BLA "
                "submission for accelerated approval of povetacicept for adults with IgAN\": " + VRTX_URL)},
    {"date": DAY, "page": "/calendar/2026/december",
     "was": ("The Cogent December 30, 2026 row on /calendar/2026/december was labelled \"CGT9486: Advanced "
             "Gastrointestinal Stromal Tumors\", until November 21, 2026. The December 30 goal date belonged to the "
             "bezuclastinib application in nonadvanced systemic mastocytosis; GIST was the separate November 30, 2026 "
             "application."),
     "now": ("The row reads \"Bezuclastinib: Nonadvanced systemic mastocytosis (SUMMIT)\". The fix went live on "
             "November 21, 2026; this entry was added on January 1, 2027, when a later check found the fix had no "
             "entry. The goal date has since moved to March 30, "
             "2027 (Cogent 8-K, December 30, 2026), so the row now sits on /calendar/2027/march."),
     "source": ("Cogent Biosciences release of August 10, 2026 (SEC Form 8-K, Exhibit 99.1): \"PDUFA date of November "
                "30, 2026\" for GIST and \"PDUFA date of December 30, 2026\" for NonAdvSM: " + COGT_URL)},
]


def main():
    dry = "--dry-run" in sys.argv
    raw = io.open(CORR, encoding="utf-8").read()
    c = json.loads(raw)
    have = {(e.get("date"), e.get("page"), e.get("was")) for e in c["entries"]}
    add = [e for e in ENTRIES if (e["date"], e["page"], e["was"]) not in have]
    if add and not dry:
        c["entries"].extend(add)
        io.open(CORR, "w", encoding="utf-8").write(json.dumps(c, indent=1, ensure_ascii=False)
                                                   + ("\n" if raw.endswith("\n") else ""))
    print(f"_corrections.json: {len(add)} entr{'y' if len(add) == 1 else 'ies'} {'to add' if dry else 'added'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
