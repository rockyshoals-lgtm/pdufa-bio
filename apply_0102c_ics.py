# -*- coding: utf-8 -*-
"""apply_0102c_ics.py -- one /corrections entry for the calendar feeds' decision days (2027-01-01, OMW round 0102c).

No dataset change. The fix itself is in build_pdufa_ics.py (decision_day) and build_calendar_feed.py (row_event):
a decided PDUFA entry in /calendar/pdufa.ics and the per-ticker feeds /calendar/ticker/{T}.ics now sits on the FDA's own
action day wherever an FDA letter or record gives one (_d.fda_action_date), with the sponsor's announcement day named in
its notes; a decision known only from the sponsor's announcement stays on that day and its title says "announced".
/calendar.ics moves the one decided row dated by its announcement alone (NVS Khondaya) the same way. UIDs unchanged.

Change (one entry in _corrections.json, page /calendar/pdufa.ics), sources read 2027-01-01 (Eastern):
  * PRAX relutrigine CRL: entry was on Dec 15, 2026 (Praxis's release); the FDA's complete response letter for
    NDA 221226 is signed 12/14/2026: https://download.open.fda.gov/crl/CRL_NDA221226_20261214.pdf
  * TAK Entyvio pediatric UC/CD approval: entry was on Dec 21, 2026 (Takeda's release); the FDA approval letter for
    BLA 125476/S-067 and 761133/S-015 is signed 12/18/2026:
    https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/125476Orig1s067;761133Orig1s015ltr.pdf
  * NVS Khondaya approval: entry was on Dec 15, 2026; FDA's Novel Drug Approvals for 2026 gives approval date
    12/14/2026: https://www.fda.gov/drugs/novel-drug-approvals-fda/novel-drug-approvals-2026

Idempotent: the entry is added once, keyed on (date, page, was).

    python apply_0102c_ics.py
"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CORR = os.path.join(HERE, "_corrections.json")
DAY = "2027-01-01"

CORRS = [{
    "date": DAY,
    "page": "/calendar/pdufa.ics",
    "was": ("The PDUFA calendar feed (/calendar/pdufa.ics, and the same entries in the per-ticker feeds under "
            "/calendar/ticker/) put each FDA decision on the day the sponsor announced it, until January 1, 2027. "
            "Where the FDA acted a day or more earlier, a calendar app showing only titles gave the wrong day: the "
            "Praxis relutrigine CRL sat on December 15, 2026 though the FDA's letter is dated December 14; Takeda's "
            "pediatric ENTYVIO approval sat on December 21 though the FDA's letter is dated December 18; Novartis's "
            "Khondaya approval sat on December 15 though the FDA approved it on December 14. Twelve decisions in the "
            "feed were affected. /calendar.ics placed the Khondaya entry on December 15 the same way."),
    "now": ("Each decided entry sits on the FDA's own action day wherever an FDA letter or record gives one, and its "
            "notes name the announcement day (\"The FDA acted on December 14, 2026; announced December 15, 2026.\") "
            "and the FDA record for the day. A decision known only from the sponsor's announcement stays on that day, "
            "and its title now says \"FDA decision announced\". Each entry keeps its calendar id, so a subscriber's "
            "calendar moves the existing entry rather than adding a second one."),
    "source": ("FDA complete response letter to Praxis, NDA 221226, signed 12/14/2026: "
               "https://download.open.fda.gov/crl/CRL_NDA221226_20261214.pdf ; FDA approval letter to Takeda, "
               "BLA 125476/S-067 and 761133/S-015, signed 12/18/2026: "
               "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/125476Orig1s067;761133Orig1s015ltr.pdf ; "
               "FDA Novel Drug Approvals for 2026, Khondaya (ianalumab-bdux), approval date 12/14/2026: "
               "https://www.fda.gov/drugs/novel-drug-approvals-fda/novel-drug-approvals-2026"),
}]


def main():
    c = json.load(io.open(CORR, encoding="utf-8"))
    have = {(e.get("date"), e.get("page"), e.get("was")) for e in c["entries"]}
    add = [e for e in CORRS if (e["date"], e["page"], e["was"]) not in have]
    if add:
        c["entries"].extend(add)
        io.open(CORR, "w", encoding="utf-8", newline="").write(json.dumps(c, indent=1, ensure_ascii=False) + "\n")
    print(f"apply_0102c_ics: {len(add)} correction(s) added")


if __name__ == "__main__":
    main()
