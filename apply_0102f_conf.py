"""apply_0102f_conf.py -- OMW conference audit, May to December 2027 meetings, and 2027 device timing search.
Round 0102f, Jan 2, 2027 (Eastern). Idempotent. Facts only, not investment advice.

Read 2027-01-02 about 05:30-06:45 UTC (12:30-1:45 AM ET Jan 2). Stored-copy times the fetch tool gave are UTC.

1. conferences.json: every meeting dated May to December 2027 was re-read on its organiser's page (the row's own
   source link). Dates and city match the organiser in all 40 rows read; no date or city changes, so no
   _corrections.json entry. Each re-read row's verified_on becomes 2027-01-02 (a provenance field; no builder
   renders it). Words read, as printed:

   APA          psychiatry.org Meetings: "May 01, 2027 - May 05, 2027", "New York City, N.Y."
   ARVO         arvo.org: "For 2027, the Meeting will be hosted May 2 - 6 in San Diego, Calif."
   ASGCT        asgct.org future meetings: "May 3-7, 2027 | Philadelphia, PA"
   ESMO Breast  esmo.org page description: "ESMO Breast Cancer 2027 in Milan, 12-14 May."
   HRS          hrsonline.org: "Heart Rhythm 2027 from May 13-16, 2027", San Francisco, CA, Moscone Center
                (an image's alt text on the page still reads "May 13-16, 2026"; the page text says 2027)
   ATS          thoracic.org: "May 14-19, 2027", "New Orleans, LA"
   DDW          aasld.org DDW 2027: "Saturday, May 15, 8:00 am - Tuesday, May 18, 5:00 pm (EDT)", "Washington, DC"
   ECO          eco2027.org title: "18-21 May 2027 - Munich, Germany"
   AUA          auanet.org: "From May 21-24, 2027, we will meet in San Diego, CA"
   ERA          era-online.org: "taking place on June 3-6, 2027", "Rotterdam, the Netherlands"
   ENDO         endocrine.org future meetings: "June 5-7, 2027", "Toronto, ON, Canada."
   SNMMI        snmmi.org/AM: "Washington, D.C., from June 5-8, 2027"
   EHA          ehaweb.org: "June 10-13, 2027 | Barcelona, Spain"
   EAN          ean.org future congresses: "12-15 June 2027, Gothenburg"
   EASL         easlcongress.eu: "16-19 June 2027", "London, United Kingdom & online."
   ISTH         isth.org future meetings: 35th ISTH Congress "June 26-30, 2027", "Vancouver, Canada."
   AAIC         aaic.alz.org: "July 18-21, 2027", "Chicago, United States, and Online"
   ESC          escardio.org future destinations: ESC Congress 2027 "27 to 30 August", "Milan, Italy."
   AACR-PANC    aacr.org: "September 8-11, 2027", "Westin Copley Place", "Boston, Massachusetts"
   ERS          ersnet.org: "The ERS Congress 2027 will be held from 11-14 September at Allianz MiCo, Milan"
   WCLC         iaslc.org release: "to be held in Denver, Colorado, United States of America, from September 11 - 14,
                2027."
   ASTRO        astro.org ASTROgram: "ASTRO's 69th Annual Meeting will take place September 18-22, 2027, in Chicago"
   EASD         easd.org: "Monday, 20 September to Friday, 24 September 2027", HUNGEXPO, Budapest, Hungary
   WMS          worldmusclesociety.org: "28 September - 2 October 2027", "Helsinki, Finland."
   ECTRIMS      ectrims.eu: "Join us in Vienna, 5-8 October 2027."
   IDWeek       idweek.org: "Oct. 6-9, 2027 | Boston, MA"
   ASBMR        asbmr.org: "October 15 - 18, 2027", "Metro Toronto Convention Centre, Toronto, Ontario, Canada"
   ENA          aacr.org: "October 26-30, 2027", "Sheraton Grand Chicago Riverwalk", "Chicago, Illinois"
   ASN          asn-online.org: "October 27-31, 2027 | San Diego, CA", San Diego Convention Center
   ACR          rheumatology.org: "Save the date for ACR Convergence 2027, October 29-November 3, in San Francisco, CA!"
   SITC         sitcancer.org: "Nov. 3-7, 2027 at Gaylord National Resort & Convention Center, National Harbor, MD."
   AHA          heart.org meetings: Scientific Sessions 2027 "November 5-8, 2027", "Boston, Massachusetts."
   ObesityWeek  obesityweek.org: "November 7-10, 2027, in Orlando, Florida.", Orange County Convention Center
   ACAAI        acaai.org future meeting dates: "November 11-15, 2027 Nashville, Tennessee"
   AAO          aao.org: "AAO 2027, Nov. 12-15 - Las Vegas, Venetian Expo & Hotel"
   AASLD        aasld.org: "The Liver Meeting 2027 will take place Nov. 12-16, 2027, in Philadelphia, Pennsylvania."
   SNO          soc-neuro-onc.org: "will be held November 18-21, 2027, in Phoenix, AZ"
   AES          aesnet.org future meetings: 2027 "Dec. 3-7", "Baltimore, MD"
   CTAD         ctad-alzheimer.com: "December 7-10, 2027", "Barcelona (Spain)"
   SABCS        sabcs.org future symposia: "our 50th annual San Antonio Breast Cancer Symposium, December 7-10, 2027."

   Not re-read this round (verified_on unchanged): ASCO (asco.org pages fail to load), ESMO and ESMO Asia (the
   esmo.org 2027 pages load without their text), AAN, EULAR, ADA and ASH (re-read in round 0102e, Jan 1).

   Not added: ACG 2027 (gi.org lists "ACG 2027 Annual Scientific Meeting and Postgraduate Course" "OCTOBER 22 - 27,
   2027" with no city; a row needs a city, so it waits for the organiser to name one); ESMO IO 2027 (no organiser
   page with dates found; the esmo.org URL fails).
   Investor conferences: conferences.json carries only JPM, so none are added.

2. device_milestones.json: no change. EDGAR full-text searches (Oct 1, 2026 to Jan 2, 2027) for PMA, De Novo and
   510(k) with 2027 found no new company-stated 2027 decision window for a US-listed company. Leads are in the
   round notes (r0102f/conf.md).

    python apply_0102f_conf.py [--dry-run]
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(ROOT, "conferences.json")
DAY = "2027-01-02"

# (code, start) of each 2027 row re-read on its organiser's page this round; dates and city matched in all.
REREAD = [
    ("APA", "2027-05-01"), ("ARVO", "2027-05-02"), ("ASGCT", "2027-05-03"), ("ESMO Breast", "2027-05-12"),
    ("HRS", "2027-05-13"), ("ATS", "2027-05-14"), ("DDW", "2027-05-15"), ("ECO", "2027-05-18"),
    ("AUA", "2027-05-21"), ("ERA", "2027-06-03"), ("ENDO", "2027-06-05"), ("SNMMI", "2027-06-05"),
    ("EHA", "2027-06-10"), ("EAN", "2027-06-12"), ("EASL", "2027-06-16"), ("ISTH", "2027-06-26"),
    ("AAIC", "2027-07-18"), ("ESC", "2027-08-27"), ("AACR-PANC", "2027-09-08"), ("ERS", "2027-09-11"),
    ("WCLC", "2027-09-11"), ("ASTRO", "2027-09-18"), ("EASD", "2027-09-20"), ("WMS", "2027-09-28"),
    ("ECTRIMS", "2027-10-05"), ("IDWeek", "2027-10-06"), ("ASBMR", "2027-10-15"), ("ENA", "2027-10-26"),
    ("ASN", "2027-10-27"), ("ACR", "2027-10-29"), ("SITC", "2027-11-03"), ("AHA", "2027-11-05"),
    ("ObesityWeek", "2027-11-07"), ("ACAAI", "2027-11-11"), ("AAO", "2027-11-12"), ("AASLD", "2027-11-12"),
    ("SNO", "2027-11-18"), ("AES", "2027-12-03"), ("CTAD", "2027-12-07"), ("SABCS", "2027-12-07"),
]


def main():
    dry = "--dry-run" in sys.argv
    raw = open(PATH, encoding="utf-8").read()
    data = json.loads(raw)
    rows = {(c["code"], c["start"]): c for c in data["conferences"]}
    changed = 0
    for key in REREAD:
        row = rows.get(key)
        if row is None:
            sys.exit(f"missing row {key}")
        if row.get("verified_on") != DAY:
            row["verified_on"] = DAY
            changed += 1
    print(f"{changed} rows stamped verified_on {DAY} ({len(REREAD)} re-read)")
    if changed and not dry:
        with open(PATH, "w", encoding="utf-8") as f:
            f.write(json.dumps(data, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
