# -*- coding: utf-8 -*-
"""apply_1224zj_crl_resubmissions.py -- three applications back under FDA review after a complete response letter.

2026-12-24 (OMW, coordinator): Disc's bitopertin resubmission went unnoticed because IRON had no open row after its
CRL (the watcher arms only sponsors with open rows). First pass of the new sweep check: every rejection-letter
decision page since January 2025 whose application has no open row and no later decision, read against the
sponsor's own releases. Three are back under review; each row is read from the sponsor's release (all Eastern):

  * AbbVie trenibotulinumtoxinE (trenibotE), glabellar lines. CRL April 22, 2026. PR Newswire, Dec 22, 2026,
    08:00 ET: "AbbVie (NYSE: ABBV) today announced that it has resubmitted its Biologics License Application (BLA)"
    and "The FDA will review the resubmission and determine the appropriate review classification and timeline."
    No goal date and no timing: goal date not announced.
  * Telix TLX250-Px (Zircaix), ccRCC imaging. CRL August 27, 2025. GlobeNewswire, Dec 15, 2026, 16:54 ET (dateline
    Melbourne and Indianapolis, Dec 16): "Telix has resubmitted its BLA to the U.S. FDA for TLX250-Px (Zircaix(R))"
    and "U.S. regulatory decision in 2027, subject to FDA acceptance and review". Goal date not announced.
  * Regeneron Ordspono (odronextamab), relapsed or refractory DLBCL. Q3 2026 results, Oct 30, 2026, 6:30 AM EDT:
    "The FDA accepted for review the resubmission of the BLA for Ordspono(TM) (odronextamab)" ... "in relapsed or
    refractory diffuse large B-cell lymphoma (DLBCL)" ... "which has a target action date in February 2027". Month
    only, keyed to the month's last day as a sort key, like argenx's pediatric gMG row. The release does not say
    which earlier letter the resubmission answers, so no prior CRL is linked.

The not-announced rows follow Novo Nordisk's Mim8 and Disc's bitopertin rows: st "Under review", _d.goal_date "not
announced", d/dp a sort key only, off the calendar grid; fix_not_announced_pages.py states it on the event page.
Facts only, not investment advice. The dataset is edited in place, never re-serialised. Idempotent.
"""
import datetime as dt
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
RUN_NOTE = "Run-up is measured for day-dated goals and decided events only"

ABBV_URL = ("https://www.prnewswire.com/news-releases/abbvie-announces-resubmission-of-trenibotulinumtoxine-trenibote-"
            "biologics-license-application-to-us-food-and-drug-administration-302972982.html")
TLX_URL = "https://www.globenewswire.com/news-release/2026/12/15/3422193/0/en/telix-files-tlx250-px-zircaix-bla-with-u-s-fda.html"
REGN_URL = ("https://investor.regeneron.com/news-releases/news-release-details/regeneron-reports-third-quarter-2026-"
            "financial-and-operating")


def not_announced(rid, t, company, name, ta, slug, ind, ind_q, app_q, application, source, url, quote, note,
                  upd_text, upd_quote, upd_date, crl_date, crl_page, d="2027-06-30"):
    return {"id": rid, "t": t, "company": company, "d": d, "dp": "year", "name": name, "type": "PDUFA", "ta": ta,
            "cap": "", "st": "Under review", "ua": NOW, "url": f"/pdufa/{slug}",
            "_d": {"indication": ind, "event_slug": slug, "application": application, "source": source,
                   "source_url": url, "source_quote": quote, "app_type": "BLA", "app_type_quote": app_q,
                   "filed_indication": ind, "indication_quote": ind_q, "verified_at": "2026-12-24",
                   "source_note": "Read from the sponsor's release on 2026-12-24 (Eastern). The release gives no PDUFA date.",
                   "goal_date": "not announced", "date_note": note,
                   "date_history": [{"date": d, "changed": "2026-12-24",
                                     "why": "row created on the resubmission; sort key only, not a stated goal date"}],
                   "review_update": {"date": upd_date, "source": source, "source_url": url, "text": upd_text,
                                     "quote": upd_quote},
                   "prior_crl": {"date": crl_date, "page": crl_page},
                   "runup_summary": None, "runup_note": RUN_NOTE}}


ROWS = [
    not_announced(
        "pdufa_abbv_trenibote_resub", "ABBV", "AbbVie", "TrenibotulinumtoxinE (trenibotE) - glabellar lines (BLA resubmission)",
        "Other", "ABBV-trenibote-glabellar-lines", "Moderate to severe glabellar lines",
        "for the treatment of moderate to severe glabellar lines",
        "AbbVie (NYSE: ABBV) today announced that it has resubmitted its Biologics License Application (BLA)",
        "BLA resubmission (after the April 22, 2026 complete response letter)",
        "AbbVie press release, December 22, 2026, 8:00 AM ET (PR Newswire)", ABBV_URL,
        "The FDA will review the resubmission and determine the appropriate review classification and timeline.",
        ("FDA goal date not announced. AbbVie resubmitted the BLA on December 22, 2026 and says the FDA will determine "
         "the review classification and timeline; it gives no date or expected timing. The row's date is a sort key "
         "only; it stays off the calendar and out of counts of dated goals."),
        ("AbbVie said on December 22, 2026 that it has resubmitted its BLA for trenibotulinumtoxinE for moderate to "
         "severe glabellar lines, and that the FDA will determine the review classification and timeline."),
        "The FDA will review the resubmission and determine the appropriate review classification and timeline.",
        "2026-12-22", "2026-04-22", "/fda-decision/ABBV-2026-04-23"),
    not_announced(
        "pdufa_tlx_zircaix_resub", "TLX", "Telix Pharmaceuticals Limited",
        "TLX250-Px (Zircaix) - ccRCC PET imaging (BLA resubmission)", "Oncology", "TLX-zircaix-ccrcc-imaging",
        "Diagnosis and characterization of clear cell renal cell carcinoma (ccRCC)",
        "for the diagnosis and characterization of clear cell renal cell carcinoma (ccRCC)",
        "Telix has resubmitted its BLA to the U.S. FDA for TLX250-Px",
        "BLA resubmission (after the August 27, 2025 complete response letter)",
        "Telix press release, December 15, 2026, 4:54 PM ET (GlobeNewswire; dateline December 16)", TLX_URL,
        "U.S. regulatory decision in 2027, subject to FDA acceptance and review",
        ("FDA goal date not announced. Telix resubmitted the BLA (announced December 15, 2026, 4:54 PM ET) and expects a "
         "U.S. regulatory decision in 2027, subject to FDA acceptance and review; it gives no PDUFA date. The row's date "
         "is a sort key in 2027 only; it stays off the calendar and out of counts of dated goals."),
        ("Telix said on December 15, 2026 (Eastern) that it has resubmitted its BLA for TLX250-Px (Zircaix), a PET "
         "imaging agent for clear cell renal cell carcinoma, and expects a U.S. regulatory decision in 2027, subject to "
         "FDA acceptance and review."),
        "U.S. regulatory decision in 2027, subject to FDA acceptance and review",
        "2026-12-15", "2025-08-27", "/fda-decision/TLX-2025-08-28", d="2027-12-31"),
    {"id": "pdufa_regn_2027-02-28", "t": "REGN", "company": "Regeneron Pharmaceuticals Inc.", "d": "2027-02-28",
     "dp": "month", "dm": "2027-02", "name": "Ordspono (odronextamab) - relapsed or refractory DLBCL (BLA resubmission)",
     "type": "PDUFA", "ta": "Hematology", "cap": "", "st": "Upcoming", "ua": NOW,
     "url": "/pdufa/REGN-odronextamab-dlbcl",
     "_d": {"indication": "Relapsed or refractory diffuse large B-cell lymphoma (DLBCL)",
            "event_slug": "REGN-odronextamab-dlbcl",
            "source": "Regeneron Q3 2026 results release, October 30, 2026, 6:30 AM EDT",
            "source_url": REGN_URL, "source_quote": "which has a target action date in February 2027",
            "source_note": ("Found 2026-12-24 by the rejection-letter sweep and read on the release itself; the month is the "
                            "sponsor's own statement."),
            "date_note": ("Regeneron stated the target action date as February 2027, with no day. The row is keyed to the "
                          "month's last day as a sort key only; it is not a stated goal day."),
            "goal_date": "February 2027 (month stated by the sponsor)",
            "app_type": "BLA", "app_type_quote": "The FDA accepted for review the resubmission of the BLA for Ordspono™ (odronextamab)",
            "filed_indication": "Relapsed or refractory diffuse large B-cell lymphoma (DLBCL)",
            "indication_quote": "in relapsed or refractory diffuse large B-cell lymphoma (DLBCL)",
            "application": "BLA resubmission, accepted for review",
            "verified_at": "2026-12-24", "runup_note": RUN_NOTE,
            "date_history": [{"date": "2027-02-28",
                              "note": "created 2026-12-24 from the sponsor's own statement (release 2026-10-30): month only"}],
            "runup_summary": None}},
]


def row_text(row):
    return "\n".join(" " + ln for ln in json.dumps(row, indent=1, ensure_ascii=False).split("\n"))


def main():
    src = io.open(DATASET, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    have = {r.get("id") for r in rows}
    slugs = {str((r.get("_d") or {}).get("event_slug") or "") for r in rows}
    add = []
    for row in ROWS:
        if row["id"] in have:
            print(f"  = {row['id']}: already present")
            continue
        assert row["_d"]["event_slug"] not in slugs, row["_d"]["event_slug"]
        known = next((r for r in rows if r.get("t") == row["t"] and r.get("company")), {})
        row["company"] = known.get("company") or row["company"]
        add.append(row)
    if not add or "--dry-run" in sys.argv:
        print(f"  {len(add)} row(s) to add")
        return 0
    head = src[i:j].rstrip()[:-1].rstrip()
    out = src[:i] + head + "".join(",\n" + row_text(r) for r in add) + "\n]" + src[j:]
    json.loads(out[out.index("["):out.rindex("]") + 1])
    io.open(DATASET, "w", encoding="utf-8").write(out)
    for r in add:
        print(f"  + {r['id']}: {r['t']} {r['_d']['goal_date']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
