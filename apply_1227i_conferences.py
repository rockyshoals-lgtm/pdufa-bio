# -*- coding: utf-8 -*-
"""apply_1227i_conferences.py -- eight 2027 meetings added from their organisers' pages; DDW and ACC organiser links fixed.

OMW 2026-12-27 (ET), conference audit follow-up. Each meeting below was read on the organiser's own page on
2026-12-27 and its dates and city are taken from that page alone:

  Tandem   cibmtr.org Tandem Meetings page: "Orlando, FL February 17-20, 2027 Pre-Meeting: February 16, 2027"
  ELCC     esmo.org, page "European Lung Cancer Congress 2027": "Join ELCC 2027 in Munich, 17-20 March"
  SGO      sgo.org annual meeting page: "SGO 2027 Annual Meeting on Gynecologic Cancer, March 19 to 22, 2027" and
           "Defining the Next Era Begins in Phoenix" (the page prints the range with a dash)
  MDA      mdaconference.org: "March 21-24, 2027 at the Rosen Shingle Creek in Orlando, FL."
  EBMT     ebmt.org: the 53rd Annual Meeting, "taking place in Rotterdam, the Netherlands, from 11-14 April 2027."
  ARVO     arvo.org meeting info: "For 2027, the Meeting will be hosted May 2 - 6 in San Diego, Calif."
  ECO      eco2027.org, the congress site that EASO's own menu links as "ECO 2027": page title "34th European Congress
           on Obesity | 18 to 21 May 2027 - Munich, Germany" (the title prints the range with a dash)
  SNMMI    snmmi.org/AM, "Save the Date for Next Year!": "Washington, D.C., from June 5-8, 2027". The organiser's
           event listing shows "Jun 5 2027 12:00AM - Jun 8 2027 12:00AM"; its 2026 listing ran the same way and the
           2026 programme covered Saturday to Tuesday, May 30 to June 2. The organiser's own words say June 5-8, so
           the last day is June 8 (a Tuesday).

Organiser links:
  DDW      ddw.org's home page as read today shows only DDW 2025. AASLD, a DDW sponsor, prints DDW 2027 on its own page:
           "Saturday, May 15, 8:00 am - Tuesday, May 18, 5:00 pm (EDT)", "Washington, DC". The row now links there.
           Its key dates stay sourced to ddw.org, now named in organiser_hosts.
  ACC      accscientificsession.acc.org answers with a maintenance page today. ACC's own ACC.27 media policy PDF on
           acc.org says ACC "will join with the World Heart Federation to host ACC.27 Together With WCC in Houston,
           April 10 to 12, 2027". The row now links there; its key dates stay sourced to accscientificsession.acc.org.

Dates and cities of the two existing rows are unchanged (the audit found them right). No presenters are added.
Idempotent. Facts only, not investment advice.

    python apply_1227i_conferences.py [--dry-run]
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CONF = os.path.join(HERE, "conferences.json")
DAY = "2026-12-27"

NEW = [
    {"code": "Tandem", "name": "Tandem Meetings of ASTCT and CIBMTR", "start": "2027-02-17", "end": "2027-02-20",
     "city": "Orlando, US", "focus": "Blood and marrow transplantation, cell therapy",
     "source": "https://cibmtr.org/CIBMTR/Meetings/Tandem-Meetings", "verified_on": DAY,
     "quote": "Orlando, FL February 17-20, 2027 Pre-Meeting: February 16, 2027"},
    {"code": "ELCC", "name": "European Lung Cancer Congress", "start": "2027-03-17", "end": "2027-03-20",
     "city": "Munich, DE", "focus": "Oncology, lung",
     "source": "https://www.esmo.org/meeting-calendar/european-lung-cancer-congress-2027", "verified_on": DAY,
     "quote": "Join ELCC 2027 in Munich, 17-20 March"},
    {"code": "SGO", "name": "SGO Annual Meeting on Gynecologic Cancer", "start": "2027-03-19", "end": "2027-03-22",
     "city": "Phoenix, US", "focus": "Oncology, gynecologic",
     "source": "https://www.sgo.org/events/annual-meeting/", "verified_on": DAY},
    {"code": "MDA", "name": "MDA Clinical and Scientific Conference", "start": "2027-03-21", "end": "2027-03-24",
     "city": "Orlando, US", "focus": "Neuromuscular disease", "source": "https://mdaconference.org/",
     "verified_on": DAY, "venue": "Rosen Shingle Creek",
     "quote": "Join us in-person or for our virtual conference, March 21-24, 2027 at the Rosen Shingle Creek in Orlando, FL."},
    {"code": "EBMT", "name": "EBMT Annual Meeting", "start": "2027-04-11", "end": "2027-04-14",
     "city": "Rotterdam, NL", "focus": "Blood and marrow transplantation, cell therapy",
     "source": "https://www.ebmt.org/annual-meeting/about", "verified_on": DAY,
     "quote": "taking place in Rotterdam, the Netherlands, from 11-14 April 2027."},
    {"code": "ARVO", "name": "Association for Research in Vision and Ophthalmology Annual Meeting",
     "start": "2027-05-02", "end": "2027-05-06", "city": "San Diego, US", "focus": "Ophthalmology",
     "source": "https://www.arvo.org/annual-meeting/meeting-info/meeting-info", "verified_on": DAY,
     "venue": "San Diego Convention Center",
     "quote": "For 2027, the Meeting will be hosted May 2 - 6 in San Diego, Calif."},
    {"code": "ECO", "name": "European Congress on Obesity", "start": "2027-05-18", "end": "2027-05-21",
     "city": "Munich, DE", "focus": "Obesity", "source": "https://www.eco2027.org/", "verified_on": DAY},
    {"code": "SNMMI", "name": "Society of Nuclear Medicine and Molecular Imaging Annual Meeting",
     "start": "2027-06-05", "end": "2027-06-08", "city": "Washington DC, US",
     "focus": "Nuclear medicine and radiopharmaceuticals", "source": "https://snmmi.org/AM", "verified_on": DAY,
     "quote": "Washington, D.C., from June 5-8, 2027"},
]

LINKS = {
    ("DDW", "2027-05-15"): {"source": "https://www.aasld.org/digestive-disease-weekr-2027",
                            "organiser_hosts": ["ddw.org"], "verified_on": DAY},
    ("ACC", "2027-04-10"): {"source": ("https://www.acc.org/-/media/Non-Clinical/Files-PDFs-Excel-MS-Word-etc/ACC27/"
                                       "A27022-ACC27-WCC-Media-and-Communications-Policies.pdf"),
                            "organiser_hosts": ["accscientificsession.acc.org"], "verified_on": DAY},
}

CORR = os.path.join(HERE, "_corrections.json")
CORRECTIONS = [
    {"date": DAY, "page": "/conference/DDW",
     "was": ("The DDW 2027 page linked ddw.org's home page as the organiser source, which shows only DDW 2025."),
     "now": ("The page links AASLD's DDW 2027 page, which gives May 15-18, 2027 in Washington, DC; the meeting dates "
             "are unchanged."),
     "source": "https://www.aasld.org/digestive-disease-weekr-2027"},
    {"date": DAY, "page": "/conference/ACC",
     "was": ("The ACC.27 page linked accscientificsession.acc.org as the organiser source, which answers with a "
             "maintenance page."),
     "now": ("The page links the American College of Cardiology's own ACC.27 document, which gives April 10-12, 2027 "
             "in Houston; the meeting dates are unchanged."),
     "source": LINKS[("ACC", "2027-04-10")]["source"]},
]


def main():
    dry = "--dry-run" in sys.argv
    conf = json.load(io.open(CONF, encoding="utf-8"))
    rows = conf["conferences"]
    have = {(c.get("code"), c.get("start")) for c in rows}
    n = 0
    for c in NEW:
        if (c["code"], c["start"]) not in have:
            rows.append(c)
            n += 1
            print(f"  + {c['code']} {c['start']} to {c['end']}, {c['city']}")
    for c in rows:
        fix = LINKS.get((c.get("code"), c.get("start")))
        if fix and c.get("source") != fix["source"]:
            c.update(fix)
            n += 1
            print(f"  ~ {c['code']} {c['start'][:4]}: organiser link {fix['source']}")
    rows.sort(key=lambda c: (c.get("start") or "", c.get("code") or ""))
    if n and not dry:
        io.open(CONF, "w", encoding="utf-8").write(json.dumps(conf, indent=1, ensure_ascii=False) + "\n")
    print(f"conferences.json: {n} change(s){' (dry run)' if dry else ''}")
    corr = json.load(io.open(CORR, encoding="utf-8"))
    k = 0
    for e in CORRECTIONS:
        if not any(x.get("page") == e["page"] and x.get("date") == e["date"] for x in corr["entries"]):
            corr["entries"].append(e)
            k += 1
    if k and not dry:
        io.open(CORR, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
    print(f"_corrections.json: {k} entr{'y' if k == 1 else 'ies'} added")
    return 0


if __name__ == "__main__":
    sys.exit(main())
