# -*- coding: utf-8 -*-
"""apply_1227c_libtayo.py -- Regeneron Libtayo (cemiplimab) alternative dosing sBLA: target action date March 2027.

OMW 2026-12-27 (dates Eastern). Regeneron's Q3 2026 results release (October 30, 2026, 6:30 AM EDT), Libtayo
section, after the EU dosing opinion: "There is also a supplemental Biologics License Application (sBLA) under review
by the U.S. Food and Drug Administration (FDA), which has a target action date in March 2027." Its release of
November 17, 2026 (GlobeNewswire, 07:00 ET) names the application: "In the U.S., a supplemental Biologics License
Application (sBLA) for this alternative dosing regimen is under review, with a decision expected in March 2027."

apply_1226b left this out because the November release says only "decision expected"; the October release states a
target action date, so the row rests on it. Month precision, keyed to March 31, 2027 as a sort key only (the REGN
odronextamab precedent). Not on the homepage slate (no day). Also records two date checks: Palvella's Dec 15, 2026
8-K exhibit and Aquestive's Dec 23, 2026 8-K deck restate their dates (Feb 28 and Mar 16, 2027).

Idempotent. Facts only, not investment advice.
"""
import datetime as dt
import io
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402  (RULE 1)
TODAY = eastern_today().isoformat()

Q3 = ("https://investor.regeneron.com/news-releases/news-release-details/"
      "regeneron-reports-third-quarter-2026-financial-and-operating")
NOV = ("https://www.globenewswire.com/news-release/2026/11/17/3404448/0/en/libtayo-cemiplimab-approved-in-the-european-"
       "union-eu-for-extended-dosing-and-faster-infusion-times-across-skin-lung-and-cervical-cancer-indications.html")
ROW = {
    "id": "pdufa_regn_2027-03-31_libtayo", "t": "REGN", "company": "Regeneron Pharmaceuticals Inc.",
    "d": "2027-03-31", "dp": "month", "dm": "2027-03",
    "name": "Libtayo (cemiplimab) - alternative dosing regimen, every six weeks (sBLA)",
    "type": "PDUFA", "ta": "Oncology", "cap": "", "st": "Upcoming", "ua": NOW, "url": "/pdufa/REGN-libtayo-dosing",
    "_d": {
        "indication": "Alternative dosing regimen for Libtayo (700 mg every six weeks after the first 12 weeks)",
        "event_slug": "REGN-libtayo-dosing",
        "source": "Regeneron Q3 2026 results release, October 30, 2026, 6:30 AM EDT",
        "source_url": Q3,
        "source_quote": "which has a target action date in March 2027",
        "source_note": ("Found 2026-12-27 by an OMW sweep and read on Regeneron's own releases; the month is the "
                        "sponsor's own statement."),
        "date_note": ("Regeneron stated the target action date as March 2027, with no day. The row is keyed to the "
                      "month's last day as a sort key only; it is not a stated goal day."),
        "goal_date": "March 2027 (month stated by the sponsor)",
        "newer_source": "Regeneron release, November 17, 2026 (GlobeNewswire)",
        "newer_source_url": NOV,
        "newer_quote": ("In the U.S., a supplemental Biologics License Application (sBLA) for this alternative dosing "
                        "regimen is under review, with a decision expected in March 2027."),
        "evidence_source_url": NOV,
        "app_type": "sBLA",
        "app_type_quote": ("a supplemental Biologics License Application (sBLA) for this alternative dosing regimen "
                           "is under review"),
        "filed_indication": "Alternative dosing regimen for Libtayo",
        "indication_quote": ("a supplemental Biologics License Application (sBLA) for this alternative dosing regimen "
                             "is under review"),
        "verified_at": TODAY,
        "runup_note": "Run-up is measured for day-dated goals and decided events only",
        "date_history": [{"date": "2027-03-31",
                          "note": f"created {TODAY} from the sponsor's own statement (release 2026-10-30): month only"}],
    },
}


def row_text(row):
    return "\n".join(" " + ln for ln in json.dumps(row, indent=1, ensure_ascii=False).split("\n"))


def main():
    src = io.open(DATASET, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    if any(r["id"] == ROW["id"] for r in rows):
        print("  = already present")
        return 0
    assert not any(str(r.get("url")) == ROW["url"] for r in rows)
    body = src[i:j].rstrip()
    out = src[:i] + body[:-1].rstrip() + ",\n" + row_text(ROW) + "\n]" + src[j:]
    json.loads(out[out.index("["):out.rindex("]") + 1])
    io.open(DATASET, "w", encoding="utf-8", newline="\n").write(out)
    print(f"  + {ROW['id']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
