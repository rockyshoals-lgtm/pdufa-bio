# -*- coding: utf-8 -*-
"""apply_1226b_new_pdufas.py -- six PDUFA goal periods for 2027 that were on no page (UTHR, TEVA, TAK, AZN x2, CRMD).

OMW mining, 2026-12-26 (UTC; the machine clock is Pacific, dates here are Eastern). Sponsor releases, SEC filings and
investor decks were searched for 2027 PDUFA goal dates and diffed against api/v1/dataset.mjs. Each find was then
re-read blind at its source by a second reader, who also looked for a newer sponsor statement. Only goal dates the
sponsor itself states as a PDUFA / target action date are added; softer wording ("potential approval in Q1 2027",
"decision expected") is left out (Regeneron Libtayo dosing, Incyte povorcitinib and Monjuvi 1L, Roche vamikibart).
Private sponsors with no US listing (LEO Pharma, Kowa, Elevar, PolarityBio) are left out, as before. Eton's KHINDIVI
row stays held (apply_1224q_new_pdufas.py: Eton says only "PAS").

  UTHR  day      Apr 26, 2027  United Therapeutics Q3 2026 investor presentation (Nov 4, 2026), slide 9: "April 26,
                               2027 PDUFA Date Set"; the Sep 2, 2026 acceptance release said "late April 2027".
  TEVA  quarter  Q1 2027       Teva release Aug 19, 2026: "targeted action (PDUFA) date late in the first quarter of
                               2027"; the Nov 3, 2026 Q3 release (8-K EX-99.1) repeats Q1 2027.
  TAK   quarter  Q1 2027       Takeda release Sep 14, 2026; the Dec 11, 2026 Capital Markets Day 6-K says "U.S.
                               PDUFA date FY2026 Q4" (Takeda's FY2026 Q4 is Jan to Mar 2027).
  AZN   quarter  Q1 2027       AstraZeneca release Sep 8, 2026 (tozorakimab, COPD).
  AZN   half     H1 2027       AstraZeneca release Sep 18, 2026 (efzimfotase alfa, hypophosphatasia).
  CRMD  quarter  Q1 2027       CorMedix 8-K EX-99.1 Oct 19, 2026 (REZZAYO prophylaxis sNDA, filed by Mundipharma).
  PFE   HELD     H2 2027       Pfizer release Dec 2, 2026 (LITFULO, nonsegmental vitiligo): date confirmed, row held at
                               the publish gate, which needs the sponsor's words naming a supplemental NDA; Pfizer says
                               only "supplemental application" (the same hold as Eton's KHINDIVI).

A half-year has no precision of its own on the site (site_windows.py): the efzimfotase row uses year precision, keyed to
the half's last day as a sort key only, and says the half in date_note and goal_date, so no page states a narrower
date than the sponsor did. Day rows also go on the homepage slate (api/data.js), as in apply_1224q_new_pdufas.py.
Idempotent. Facts only, not investment advice.

    python apply_1226b_new_pdufas.py [--dry-run]
"""
import datetime as dt
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
DATAJS = os.path.join(HERE, "pdufa_site_src", "api", "data.js")
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
DRY = "--dry-run" in sys.argv
TODAY = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=5)).date()   # US Eastern (EST), not the machine's zone
NOTE = ("Found 2026-12-26 by an OMW sweep of sponsor releases, SEC filings and investor decks, and re-read blind at "
        "the sponsor's own document by a second reader; the {what} is the sponsor's own statement.")
RUNUP = "Run-up is measured for day-dated goals and decided events only"

R = [
 dict(id="pdufa_uthr_2027-04-26", t="UTHR", company="United Therapeutics Corporation", d="2027-04-26", dp="day",
      name="Tyvaso (treprostinil) inhalation solution - idiopathic pulmonary fibrosis (sNDA)", ta="Respiratory",
      slug="UTHR-tyvaso-ipf", indication="Idiopathic pulmonary fibrosis (IPF)",
      source="United Therapeutics Q3 2026 investor presentation, November 4, 2026 (slides 9 and 15)",
      source_url="https://ir.unither.com/~/media/Files/U/United-Therapeutics-IR/documents/events-and-presentations/q3-2026-investor-presentation.pdf",
      quote="April 26, 2027 PDUFA Date Set",
      extra={"earlier_source": "United Therapeutics release, September 2, 2026 (sNDA acceptance)",
             "earlier_source_url": "https://ir.unither.com/~/media/Files/U/United-Therapeutics-IR/documents/press-releases/2026/tyvaso-ipf-snda-acceptance-press-release.pdf",
             "earlier_quote": "United Therapeutics anticipates the agency's review to be complete in late April 2027."},
      app_type="sNDA", app_quote="the FDA has accepted the supplemental New Drug Application (sNDA) for nebulized Tyvaso",
      filed="Idiopathic pulmonary fibrosis (IPF)", ind_quote="to treat IPF", review="unstated", src_date="2026-11-04"),
 dict(id="pdufa_teva_2027-03-31_ecopipam", t="TEVA", company=None, d="2027-03-31", dp="quarter",
      name="Ecopipam - pediatric Tourette syndrome (NDA)", ta="Neurology", slug="TEVA-ecopipam-tourette",
      indication="Tourette syndrome in pediatric patients",
      source="Teva release, August 19, 2026 (GlobeNewswire; NDA accepted, Priority Review)",
      source_url="https://www.globenewswire.com/news-release/2026/08/19/3347619/0/en/index.html",
      quote="the U.S. Food and Drug Administration (FDA) accepted the New Drug Application (NDA) for ecopipam, with a targeted action (PDUFA) date late in the first quarter of 2027.",
      extra={"newer_source": "Teva Q3 2026 results, 8-K EX-99.1, November 3, 2026",
             "newer_source_url": "https://www.sec.gov/Archives/edgar/data/818686/000117184326007054/exh_991.htm",
             "newer_quote": "with an action date expected in Q1 2027"},
      app_type="NDA", app_quote="U.S. FDA Accepts Teva's New Drug Application (NDA) and Grants Priority Review for Ecopipam",
      filed="Tourette syndrome in pediatric patients",
      ind_quote="a first-in-class investigational therapy for the treatment of pediatric patients with Tourette syndrome",
      review="priority", src_date="2026-08-19", gd="Q1 2027, late in the quarter (stated by the sponsor)",
      dnote="Teva stated the PDUFA date as late in the first quarter of 2027, with no day; its November 3, 2026 results "
            "release says Q1 2027. The row is keyed to the quarter's last day as a sort key only; it is not a stated goal day."),
 dict(id="pdufa_tak_2027-03-31_zasocitinib", t="TAK", company=None, d="2027-03-31", dp="quarter",
      name="Zasocitinib (TAK-279) - moderate-to-severe plaque psoriasis (NDA)", ta="Immunology",
      slug="TAK-zasocitinib-psoriasis", indication="Moderate-to-severe plaque psoriasis in adults",
      source="Takeda release, September 14, 2026 (NDA accepted, Priority Review)",
      source_url="https://www.takeda.com/newsroom/newsreleases/2026/fda-priority-review-zasocitinib-psoriasis/",
      quote="The Prescription Drug User Fee Act (PDUFA) target action date is in the first quarter of calendar year 2027",
      extra={"newer_source": "Takeda Capital Markets Day, Form 6-K, December 11, 2026",
             "newer_source_url": "https://www.sec.gov/Archives/edgar/data/1395064/000139506426000355/a2026_cmd.htm",
             "newer_quote": "U.S. PDUFA date FY2026 Q4",
             "newer_note": "Takeda's fiscal 2026 fourth quarter is January to March 2027."},
      app_type="NDA",
      app_quote="accepted its New Drug Application (NDA) under Priority Review for zasocitinib (TAK-279) for the treatment of adults with moderate-to-severe plaque psoriasis",
      filed="Moderate-to-severe plaque psoriasis in adults",
      ind_quote="for the treatment of adults with moderate-to-severe plaque psoriasis", review="priority",
      src_date="2026-09-14", gd="Q1 2027 (quarter stated by the sponsor)",
      dnote="Takeda stated the PDUFA target action date as the first quarter of calendar 2027, with no day. The row is "
            "keyed to the quarter's last day as a sort key only; it is not a stated goal day."),
 dict(id="pdufa_azn_2027-03-31_tozorakimab", t="AZN", company=None, d="2027-03-31", dp="quarter",
      name="Tozorakimab - COPD add-on maintenance (BLA)", ta="Respiratory", slug="AZN-tozorakimab-copd",
      indication="Chronic obstructive pulmonary disease (COPD), add-on maintenance treatment in adults",
      source="AstraZeneca press release, September 8, 2026 (BLA accepted, Priority Review)",
      source_url="https://www.astrazeneca.com/media-centre/press-releases/2026/tozorakimab-demonstrated-statistically-significant-highly-clinically-meaningful-reduction-copd-exacerbations-oberon-titania-phase-iii-trials.html",
      quote="The Prescription Drug User Fee Act date is anticipated during the first quarter of 2027",
      extra={}, app_type="BLA",
      app_quote="Tozorakimab Biologics License Application accepted under Priority Review in US for patients with COPD",
      filed="Add-on maintenance treatment for adults with COPD",
      ind_quote="as an add-on maintenance treatment for adult patients with COPD", review="priority",
      src_date="2026-09-08", gd="Q1 2027 (quarter stated by the sponsor)",
      dnote="AstraZeneca stated the PDUFA date to the quarter only (Q1 2027). The row is keyed to the quarter's last day "
            "as a sort key only; it is not a stated goal day."),
 dict(id="pdufa_azn_2027-06-30_efzimfotase", t="AZN", company=None, d="2027-06-30", dp="year",
      name="Efzimfotase alfa - hypophosphatasia, ages 2 and older (BLA)", ta="Rare Disease",
      slug="AZN-efzimfotase-hpp", indication="Hypophosphatasia (HPP) in patients aged 2 years and older",
      source="AstraZeneca press release, September 18, 2026 (BLA accepted, Priority Review)",
      source_url="https://www.astrazeneca.com/media-centre/press-releases/2026/efzimfotase-alfa-granted-priority-review-us-as-treatment-for-patients-with-hypophosphatasia-aged-2-years-and-older.html",
      quote="The Prescription Drug User Fee Act (PDUFA) date, the FDA action date for its regulatory decision, is anticipated during the first half of 2027.",
      extra={}, app_type="BLA",
      app_quote="Alexion, AstraZeneca's Rare Disease's Biologics License Application (BLA) for efzimfotase alfa has been accepted and granted Priority Review",
      filed="Hypophosphatasia (HPP) in patients aged 2 years and older",
      ind_quote="for the treatment of patients with hypophosphatasia (HPP) aged \u22652 years", review="priority",
      src_date="2026-09-18", gd="H1 2027 (first half stated by the sponsor)",
      dnote="AstraZeneca stated the PDUFA date as the first half of 2027, with no month or day. The site has no "
            "half-year precision, so the row shows the year; it is keyed to June 30, 2027 as a sort key only, not a "
            "stated goal day."),
 dict(id="pdufa_crmd_2027-03-31_rezzayo", t="CRMD", company="CorMedix Inc.", d="2027-03-31", dp="quarter",
      name="REZZAYO (rezafungin) - prophylaxis of invasive fungal diseases in allogeneic HSCT (sNDA)",
      ta="Infectious Disease", slug="CRMD-rezzayo-prophylaxis",
      indication="Prophylaxis of invasive fungal diseases in adults undergoing allogeneic hematopoietic stem cell transplant",
      source="CorMedix 8-K EX-99.1, October 19, 2026 (sNDA accepted, Priority Review)",
      source_url="https://www.sec.gov/Archives/edgar/data/0001410098/000121390026110477/ea030895701ex99-1.htm",
      quote="with a Prescription Drug User Fee Act (PDUFA) target action date in Q1 2027.",
      extra={"newer_source": "CorMedix Q3 2026 earnings call transcript (call held November 12, 2026), 8-K EX-99.1",
             "newer_source_url": "https://www.sec.gov/Archives/edgar/data/1410098/000121390026120016/ea031221101ex99-1.htm",
             "newer_quote": "a target action date from the FDA in the first quarter of 2027.",
             "filer_note": "The sNDA was submitted by Mundipharma, CorMedix's global development partner."},
      app_type="sNDA",
      app_quote="has accepted for filing the supplemental New Drug Application (sNDA) seeking approval of REZZAYO (rezafungin for injection) for the prophylaxis of invasive fungal disease",
      filed="Prophylaxis of invasive fungal diseases in adults undergoing allogeneic HSCT",
      ind_quote="for the prophylaxis of invasive fungal diseases in adults undergoing allogeneic HSCT",
      review="priority", src_date="2026-10-19", gd="Q1 2027 (quarter stated by the sponsor)",
      dnote="CorMedix stated the PDUFA target action date as Q1 2027, with no day. The row is keyed to the quarter's "
            "last day as a sort key only; it is not a stated goal day.")

]


def row_text(row):
    return "\n".join(" " + ln for ln in json.dumps(row, indent=1, ensure_ascii=False).split("\n"))


src = io.open(DATASET, encoding="utf-8").read()
i, j = src.index("["), src.rindex("]") + 1
rows = json.loads(src[i:j])
ids = {r["id"] for r in rows}
slugs = {str((r.get("_d") or {}).get("event_slug") or "") for r in rows} | {str(r.get("url") or "") for r in rows}
s_ = io.open(DATAJS, encoding="utf-8").read()
k = s_.find("const SLATE=") + len("const SLATE=")
slate, end = json.JSONDecoder().raw_decode(s_[k:])
new, slate_add = [], 0
for x in R:
    tk, prec = x["t"], x["dp"]
    assert prec in ("day", "quarter", "year") and len(x["filed"]) <= 120, x["id"]
    assert (prec == "day") == ("dnote" not in x), x["id"]
    known = next((r for r in rows if r.get("t") == tk and r.get("company") and r.get("type") == "PDUFA"), None)
    company = x["company"] or (known or {}).get("company")
    assert company, tk
    if prec == "day" and not any(c.get("ticker") == tk and c.get("date") == x["d"] for c in slate["catalysts"]):
        ref = next((c for c in slate["catalysts"] if c.get("ticker") == tk), {})
        slate["catalysts"].append({"ticker": tk, "name": ref.get("name") or company, "date": x["d"],
                                   "t_minus": (dt.date.fromisoformat(x["d"]) - TODAY).days, "drug": x["name"],
                                   "indication": x["indication"], "price": ref.get("price"), "mcap": ref.get("mcap"),
                                   "cap": (known or {}).get("cap") or "", "adv": ref.get("adv"),
                                   "cash_months": ref.get("cash_months")})
        slate_add += 1
        print(f"  + slate: {tk} {x['d']}")
    if x["id"] in ids:
        print(f"  = {x['id']}: already present")
        continue
    assert x["slug"] not in slugs and f"/pdufa/{x['slug']}" not in slugs, x["slug"]
    what = {"day": "date", "quarter": "quarter", "year": "half-year"}[prec]
    d = {"indication": x["indication"], "event_slug": x["slug"], "source": x["source"], "source_url": x["source_url"],
         "source_quote": x["quote"], "source_note": NOTE.format(what=what)}
    if prec != "day":
        d.update({"date_note": x["dnote"], "goal_date": x["gd"]})
    d.update(x["extra"])
    d.update({"app_type": x["app_type"], "app_type_quote": x["app_quote"], "filed_indication": x["filed"],
              "indication_quote": x["ind_quote"], "review_type": x["review"], "verified_at": TODAY.isoformat()})
    if prec != "day":
        d["runup_note"] = RUNUP
    d["date_history"] = [{"date": x["d"], "note": f"created {TODAY.isoformat()} from the sponsor's own statement "
                                                  f"({x['src_date']})" + ("" if prec == "day" else f": {what} only")}]
    row = {"id": x["id"], "t": tk, "company": company, "d": x["d"], "dp": prec}
    if prec == "quarter":
        row["dm"] = x["d"][:7]
    row.update({"name": x["name"], "type": "PDUFA", "ta": x["ta"], "cap": (known or {}).get("cap") or "",
                "st": "Upcoming", "ua": NOW, "url": f"/pdufa/{x['slug']}", "_d": d})
    new.append(row)
    print(f"  + {x['id']}: {tk} {x['d']} ({prec}) {row['cap'] or '-'}  {x['name']}")
if new and not DRY:
    body = src[i:j].rstrip()
    assert body.endswith("]")
    out = src[:i] + body[:-1].rstrip() + ",\n" + ",\n".join(row_text(r) for r in new) + "\n]" + src[j:]
    json.loads(out[out.index("["):out.rindex("]") + 1])
    io.open(DATASET, "w", encoding="utf-8", newline="\n").write(out)
if slate_add and not DRY:
    slate["catalysts"].sort(key=lambda c: str(c.get("date") or "9999"))
    io.open(DATAJS, "w", encoding="utf-8", newline="\n").write(
        s_[:k] + json.dumps(slate, ensure_ascii=False, separators=(",", ":")) + s_[k + end:])
print(f"{len(new)} PDUFA row(s) {'would be ' if DRY else ''}added; {slate_add} slate row(s)")
