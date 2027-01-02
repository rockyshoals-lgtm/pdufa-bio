# -*- coding: utf-8 -*-
"""apply_0102e_pdufa.py -- Organon MIUDELLA (copper intrauterine system) sNDA, PDUFA action expected Q2 2027.

OMW 2027 mining, 2027-01-02 ~04:20 UTC (Jan 1, 2027, 11:20 PM Eastern; this machine's clock is Pacific, dates here are Eastern).
SEC EDGAR full-text search (8-K, 6-K, 10-Q; Jun 1, 2026 to Jan 2, 2027) for "PDUFA", "action date", "goal date"
with 2027, the press wires, and the 2027 lists of outside calendars (used as leads only) were diffed against
api/v1/dataset.mjs. Every company-stated 2027 PDUFA goal date found was already on the site except one:

  OGN  quarter  Q2 2027  Organon (NYSE: OGN) release, September 14, 2026, 7:30 am EDT (Business Wire), on Organon's
                         own site: the FDA "has accepted for review" Sebela Women's Health's supplemental New Drug
                         Application (sNDA) for MIUDELLA (copper intrauterine system) "for an extended duration of use
                         for up to 6 years, with Prescription Drug User Fee Act (PDUFA) action expected in the second
                         quarter of calendar year 2027." Organon holds the exclusive global license to MIUDELLA; the
                         applicant, Sebela, is private, so the row is carried under the US-listed licensee that
                         announced it (as the CRMD REZZAYO row is carried for Mundipharma's sNDA).
                         URL: https://www.organon.com/news/organon-announces-us-fda-has-accepted-for-review-a-
                         supplemental-new-drug-application-for-miudella-a-hormone-free-intrauterine-device/

The quarter is the sponsor's own words; the row is keyed to the quarter's last day as a sort key only, never shown as
a day, like the TEVA / TAK / AZN quarter rows (apply_1226b_new_pdufas.py). organon.com is added to the publish gate's
sponsor hosts (tests/test_pdufa_publish_gate.py) for OGN. Quotes are exact pieces of the release as read on
2027-01-02 UTC (Jan 1 ET) (the reader returns at most 125 characters per piece). Idempotent. Facts only, not investment advice.

    python apply_0102e_pdufa.py [--dry-run]
"""
import datetime as dt
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
GATE = os.path.join(HERE, "tests", "test_pdufa_publish_gate.py")
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
DRY = "--dry-run" in sys.argv
TODAY = "2027-01-01"   # the Eastern day the release was read (read 2027-01-02 ~04:20 UTC = Jan 1, 11:20 PM ET)
URL = ("https://www.organon.com/news/organon-announces-us-fda-has-accepted-for-review-a-supplemental-new-drug-"
       "application-for-miudella-a-hormone-free-intrauterine-device/")
RID = "pdufa_ogn_2027-06-30_miudella"
SLUG = "OGN-miudella-6-year"

ROW = {
    "id": RID, "t": "OGN", "company": "Organon & Co.", "d": "2027-06-30", "dp": "quarter", "dm": "2027-06",
    "name": "MIUDELLA (copper intrauterine system) - extended duration of use up to 6 years (sNDA)",
    "type": "PDUFA", "ta": "Women's Health", "cap": "", "st": "Upcoming", "ua": NOW, "url": f"/pdufa/{SLUG}",
    "_d": {
        "indication": "Prevention of pregnancy: extending MIUDELLA's approved duration of use from 3 to 6 years",
        "event_slug": SLUG,
        "source": "Organon release, September 14, 2026, 7:30 am EDT (Business Wire; sNDA accepted for review)",
        "source_url": URL,
        "source_quote": ("with Prescription Drug User Fee Act (PDUFA) action expected in the second quarter of "
                         "calendar year 2027."),
        "source_note": ("Found 2027-01-01 (ET) by an OMW sweep of SEC filings, press wires and sponsor releases for "
                        "2027 PDUFA dates, and read on Organon's own release page; the quarter is the sponsor's own "
                        "statement."),
        "date_note": ("Organon stated the PDUFA action as expected in the second quarter of calendar year 2027, with "
                      "no day. The row is keyed to the quarter's last day as a sort key only; it is not a stated goal "
                      "day."),
        "goal_date": "Q2 2027 (quarter stated by the sponsor)",
        "applicant_note": ("The sNDA was submitted by Sebela Women's Health (private); Organon (NYSE: OGN) holds the "
                           "exclusive global license to MIUDELLA and announced the acceptance."),
        "app_type": "sNDA",
        "app_type_quote": ("Sebela Women\u2019s Health\u2019s supplemental New Drug Application (sNDA) for MIUDELLA\u00ae "
                           "(copper intrauterine system)"),
        "filed_indication": "Prevention of pregnancy, extended duration of use for up to 6 years",
        "indication_quote": "for an extended duration of use for up to 6 years",
        "review_type": "unstated",
        "verified_at": TODAY,
        "runup_note": "Run-up is measured for day-dated goals and decided events only",
        "date_history": [{"date": "2027-06-30",
                          "note": f"created {TODAY} from the sponsor's own statement (2026-09-14): quarter only"}],
    },
}


def row_text(row):
    return "\n".join(" " + ln for ln in json.dumps(row, indent=1, ensure_ascii=True).split("\n"))


def add_row():
    src = io.open(DATASET, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    if any(r["id"] == RID for r in rows):
        print(f"  = {RID}: already present")
        return 0
    slugs = {str((r.get("_d") or {}).get("event_slug") or "") for r in rows} | {str(r.get("url") or "") for r in rows}
    assert SLUG not in slugs and f"/pdufa/{SLUG}" not in slugs, SLUG
    assert not any(r.get("t") == "OGN" and r.get("type") == "PDUFA" and r.get("st") == "Upcoming" for r in rows)
    assert len(ROW["_d"]["filed_indication"]) <= 120
    if not DRY:
        body = src[i:j].rstrip()
        assert body.endswith("]")
        out = src[:i] + body[:-1].rstrip() + ",\n" + row_text(ROW) + "\n]" + src[j:]
        json.loads(out[out.index("["):out.rindex("]") + 1])
        io.open(DATASET, "w", encoding="utf-8", newline="\n").write(out)
    print(f"  + {RID}: OGN 2027-06-30 (quarter)  {ROW['name']}")
    return 1


def add_gate_host():
    s = io.open(GATE, encoding="utf-8").read()
    if '"OGN": ("organon.com",)' in s:
        print("  = gate host OGN already present")
        return 0
    anchor = '    "TAK": ("takeda.com",),\n'
    assert anchor in s, "gate anchor moved"
    add = ('    # 2027-01-01 (OMW 2027 mining): MIUDELLA sNDA (PDUFA Q2 2027) cited to Organon\'s own release\n'
           '    "OGN": ("organon.com",),\n')
    if not DRY:
        io.open(GATE, "w", encoding="utf-8", newline="\n").write(s.replace(anchor, anchor + add, 1))
    print("  + gate host OGN: organon.com")
    return 1


if __name__ == "__main__":
    n = add_row()
    add_gate_host()
    print(f"{n} PDUFA row(s) {'would be ' if DRY else ''}added")
