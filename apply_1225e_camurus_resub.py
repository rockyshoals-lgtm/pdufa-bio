# -*- coding: utf-8 -*-
"""apply_1225e_camurus_resub.py -- Camurus resubmitted the CAM2029 (Oclaiz) NDA on December 22, 2026.

The CAMRF hub stopped at the FDA's complete response letter of December 18, 2026 (/fda-decision/CAMRF-2026-12-18)
and showed nothing upcoming. Camurus' own release on camurus.com (Lund, 23 December 2026, submitted for publication
at 9.00 am CET = 3:00 AM ET; read 2026-12-25 UTC, Eastern date 2026-12-24) says the company "on 22 December 2026
resubmitted the new drug application (NDA) for CAM2029 (Oclaiz)", that "The resubmission follows the complete
response letter (CRL) issued by the FDA on 18 December 2026", that "The FDA will assign a new PDUFA target action date
on acceptance of the resubmission", and that the review period is two or six months from the resubmission depending
on the FDA's classification.

So the row carries NO goal date, the same way as Disc's bitopertin (apply_1224zi_iron_bitopertin.py): st "Under
review", _d.goal_date "not announced", d/dp a sort key only (2027-06-30, year: six months from December 22, 2026 ends
in June 2027), off the calendar grid; fix_not_announced_pages.py states "no FDA goal date announced" on its event page
with Camurus' own sentences and links the December 18 letter. When Camurus announces the acceptance and a PDUFA date,
the row takes that day. Facts only, not investment advice. The dataset is edited in place, never re-serialised.
Idempotent.
"""
import datetime as dt
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
URL = "https://www.camurus.com/media/press-releases/2026/camurus-resubmits-nda-to-the-fda-for-cam2029-in-acromegaly-in-the-us/"
RID = "pdufa_camrf_cam2029_resub"
SLUG = "CAMRF-cam2029-acromegaly-resub"


def row_text(row):
    return "\n".join(" " + ln for ln in json.dumps(row, indent=1, ensure_ascii=False).split("\n"))


def main():
    sys.path.insert(0, HERE)
    from site_dates import eastern_today  # RULE 1: checked on the Eastern date
    src = io.open(DATASET, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    if any(r.get("id") == RID for r in rows):
        print(f"  = {RID}: already present")
        return 0
    assert not any(str((r.get("_d") or {}).get("event_slug") or "") == SLUG for r in rows)
    known = next((r for r in rows if r.get("id") == "pdufa_camrf_2026-12-18"), {})
    row = {"id": RID, "t": "CAMRF", "company": known.get("company") or "Camurus AB", "d": "2027-06-30",
           "dp": "year", "name": "CAM2029 (Oclaiz, octreotide) - acromegaly (NDA resubmission)", "type": "PDUFA",
           "ta": known.get("ta") or "Endocrinology / Metabolic", "cap": known.get("cap") or "", "st": "Under review",
           "ua": NOW, "url": f"/pdufa/{SLUG}",
           "_d": {"indication": "Acromegaly",
                  "event_slug": SLUG,
                  "application": "NDA resubmission (after the December 18, 2026 complete response letter)",
                  "source": "Camurus press release, December 23, 2026, 9:00 AM CET (camurus.com)",
                  "source_url": URL,
                  "source_quote": "The FDA will assign a new PDUFA target action date on acceptance of the resubmission.",
                  "app_type": "NDA",
                  "app_type_quote": "resubmitted the new drug application (NDA) for CAM2029",
                  "filed_indication": "Acromegaly",
                  "indication_quote": "Camurus resubmits NDA to the FDA for CAM2029 in acromegaly in the US",
                  "source_note": ("Announced by the sponsor 2026-12-23 at 9:00 AM CET (3:00 AM ET) and read from its release on "
                                  "2026-12-24 (Eastern). The release gives no PDUFA date."),
                  "goal_date": "not announced",
                  "date_note": ("FDA goal date not announced. Camurus resubmitted the NDA on December 22, 2026 and says the FDA "
                                "will assign a new PDUFA target action date when it accepts the resubmission; the review "
                                "period is two or six months from the resubmission, depending on the FDA's classification. "
                                "The row's date is a sort key at the end of H1 2027 only; it stays off the calendar and out of "
                                "counts of dated goals."),
                  "date_history": [{"date": "2027-06-30", "changed": "2026-12-24",
                                    "why": "row created on the resubmission; sort key only, not a stated goal date"}],
                  "review_update": {"date": "2026-12-23", "source": "Camurus press release, December 23, 2026",
                                    "source_url": URL,
                                    "text": ("Camurus said on December 23, 2026 that it resubmitted the NDA for CAM2029 (Oclaiz) "
                                             "in acromegaly on December 22, after the FDA's December 18 complete response letter. "
                                             "It says the resubmission rests on amendments filed November 30 and December 2 that "
                                             "set up a US-based contract manufacturer, and that the review period is two or six "
                                             "months from the resubmission, depending on the FDA's classification."),
                                    "quote": "The resubmission follows the complete response letter (CRL) issued by the FDA on 18 December 2026"},
                  "prior_crl": {"date": "2026-12-18", "page": "/fda-decision/CAMRF-2026-12-18"},
                  "review_type": "unstated (two or six months, by the FDA's classification)",
                  "runup_summary": None, "runup_note": "Run-up is measured for day-dated goals and decided events only",
                  "verified_at": eastern_today().isoformat()}}
    if "--dry-run" in sys.argv:
        print(json.dumps(row, indent=1)[:600])
        return 0
    body = src[i:j].rstrip()
    head = body[:-1].rstrip()
    out = src[:i] + head + ",\n" + row_text(row) + "\n]" + src[j:]
    json.loads(out[out.index("["):out.rindex("]") + 1])
    io.open(DATASET, "w", encoding="utf-8").write(out)
    print(f"  + {RID}: CAMRF, goal date not announced (sort key 2027-06-30)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
