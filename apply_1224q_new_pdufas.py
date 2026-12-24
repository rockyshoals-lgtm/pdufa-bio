# -*- coding: utf-8 -*-
"""apply_1224q_new_pdufas.py -- two PDUFA goal dates that were on no page: argenx and Gilead/Merck (Eton held).

2026-12-24 (UTC): two other calendars' 2027 lists were diffed against api/v1/dataset.mjs, and each difference was
read at the sponsor's own document. Three applications had no row here; two are added:

  ARGX  argenx Q3 2026 release (GlobeNewswire, October 22, 2026, 01:00 ET): "sBLA for VYVGART and VYVGART Hytrulo in
        pediatric gMG accepted for priority review by the FDA with a PDUFA target action date in February 2027".
        MONTH precision. Two aggregators print a day (January 3, 2027 and February 18, 2027); neither day is in an
        argenx document that was read (the corporate presentation's slide 6 also says "February 2027"), so the row
        states the month and is keyed to the month's last day as a sort key only, like the Roche Gazyva month rows
        (apply_1024_census_and_gazyva.py) and the quarter rows of apply_1222c_new_pdufas.py.
  GILD  Gilead and Merck release (Business Wire, December 14, 2026): the FDA accepted the NDA for once-weekly
        islatravir 2 mg/lenacapavir 300 mg and "has assigned a Prescription Drug User Fee Act (PDUFA) action date of
        July 25, 2027". Day precision.
  ETON  Eton Q3 2026 release (8-K EX-99.1, November 5, 2026): "KHINDIVI label expansion Prior Approval Supplement
        (PAS) accepted for review and assigned May 28, 2027 PDUFA date." Date confirmed, row HELD (rt_verdict in the
        JSON): the publish gate needs the sponsor's words naming a supplement to an NDA, and Eton says only PAS.

Idempotent. Facts only, not investment advice.

    python apply_1224q_new_pdufas.py [--dry-run]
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
FILES = [os.path.join(HERE, "odin_cowork_dropbox", "2026-12-24_new_pdufas.json")]
NOTE = {"month": "Found 2026-12-24 by comparing other calendars with this one and re-read on the release itself; "
                 "the month is the sponsor's own statement.",
        "day": "Found 2026-12-24 by comparing other calendars with this one and re-read on the sponsor's own "
               "document; the date is the sponsor's own statement."}

# id suffix, name, ta, slug, filed indication (<=120), date note (month rows only)
META = {
    "ARGX-efgartigimod-pediatric-gmg": ("argx_2027-02-28",
            "Efgartigimod (VYVGART and VYVGART Hytrulo) - pediatric generalized myasthenia gravis (sBLA)",
            "CNS", "ARGX-efgartigimod-pediatric-gmg",
            "Pediatric generalized myasthenia gravis (gMG)",
            "argenx stated the PDUFA target action date as February 2027, with no day. The row is keyed to the "
            "month's last day as a sort key only; it is not a stated goal day."),
    "GILD-islatravir-lenacapavir": ("gild_2027-07-25",
            "Islatravir/lenacapavir (ISL/LEN) once-weekly tablet - HIV treatment, virologically suppressed adults "
            "(NDA; with Merck)",
            "Infectious Disease", "GILD-islatravir-lenacapavir",
            "Treatment of HIV in adults who are virologically suppressed", None),
    "ETON-khindivi-under-five": ("eton_2027-05-28",
            "KHINDIVI - age range expansion to children under five (Prior Approval Supplement)",
            "Endocrinology / Metabolic", "ETON-khindivi-under-five",
            "Expansion of the indicated age range to include children under five", None),
}


def row_text(row):
    return "\n".join(" " + ln for ln in json.dumps(row, indent=1, ensure_ascii=False).split("\n"))


recs = [x for fn in FILES for x in json.load(io.open(fn, encoding="utf-8"))]
src = io.open(DATASET, encoding="utf-8").read()
i, j = src.index("["), src.rindex("]") + 1
rows = json.loads(src[i:j])
ids = {r["id"] for r in rows}
slugs = {str((r.get("_d") or {}).get("event_slug") or "") for r in rows} | {str(r.get("url") or "") for r in rows}
today = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=5)).date()   # US Eastern (EST), not the machine's zone
s_ = io.open(DATAJS, encoding="utf-8").read()
k = s_.find("const SLATE=") + len("const SLATE=")
slate, end = json.JSONDecoder().raw_decode(s_[k:])
slate_add = 0
new = []
for rec in recs:
    if rec.get("rt_verdict") not in ("CONFIRMED", "FIX"):
        continue
    tk = rec["ticker"]
    sfx, name, ta, slug, filed, dnote = META[rec["meta_key"]]
    prec = rec.get("goal_precision")
    assert len(filed) <= 120, tk
    assert prec in ("day", "month") and rec["goal_date"] == sfx.split("_")[1], (tk, rec["goal_date"])
    assert (dnote is not None) == (prec == "month"), tk
    rid = "pdufa_" + sfx
    # a day-dated goal also belongs on the homepage slate (api/data.js), as in apply_1223_new_pdufas.py
    if prec == "day" and not any(c.get("ticker") == tk and c.get("date") == rec["goal_date"] for c in slate["catalysts"]):
        ref = next((c for c in slate["catalysts"] if c.get("ticker") == tk), {})
        kn = next((r for r in rows if r.get("t") == tk and r.get("company") and r.get("type") == "PDUFA"), {})
        slate["catalysts"].append({"ticker": tk, "name": ref.get("name") or kn.get("company") or rec["company"],
                                   "date": rec["goal_date"],
                                   "t_minus": (dt.date.fromisoformat(rec["goal_date"]) - today).days, "drug": name,
                                   "indication": rec["indication"], "price": ref.get("price"),
                                   "mcap": ref.get("mcap"), "cap": kn.get("cap") or "", "adv": ref.get("adv"),
                                   "cash_months": ref.get("cash_months")})
        slate_add += 1
        print(f"  + slate: {tk} {rec['goal_date']}")
    if rid in ids:
        print(f"  = {rid}: already present")
        continue
    assert slug not in slugs and f"/pdufa/{slug}" not in slugs, slug
    known = next((r for r in rows if r.get("t") == tk and r.get("company") and r.get("type") == "PDUFA"), None) \
        or next((r for r in rows if r.get("t") == tk and r.get("company")), None)
    company = (known or {}).get("company") or rec["company"]
    d = {"indication": rec["indication"], "event_slug": slug, "source": rec["source_label"],
         "source_url": rec["source_url"], "source_quote": rec["goal_quote"], "source_note": NOTE[prec]}
    if prec == "month":
        d.update({"date_note": dnote, "goal_date": "February 2027 (month stated by the sponsor)"})
    d.update({"app_type": rec["app_type"], "app_type_quote": rec["app_type_quote"],
              "filed_indication": filed, "indication_quote": rec["indication_quote"],
              "review_type": rec.get("review") or "unstated", "verified_at": today.isoformat()})
    if rec.get("listing"):
        d["listing"] = rec["listing"]
    if rec.get("basis"):
        d["basis"] = rec["basis"]
    if prec == "month":
        d["runup_note"] = "Run-up is measured for day-dated goals and decided events only"
    d["date_history"] = [{"date": rec["goal_date"],
                          "note": f"created {today.isoformat()} from the sponsor's own statement "
                                  f"(press release {rec['source_date']})" + (": month only" if prec == "month" else "")}]
    row = {"id": rid, "t": tk, "company": company, "d": rec["goal_date"], "dp": prec}
    if prec == "month":
        row["dm"] = rec["goal_date"][:7]
    row.update({"name": name, "type": "PDUFA", "ta": ta, "cap": (known or {}).get("cap") or "", "st": "Upcoming",
                "ua": NOW, "url": f"/pdufa/{slug}", "_d": d})
    new.append(row)
    print(f"  + {rid}: {tk} {row['d'] if prec == 'day' else row['d'][:7] + ' (month)'} {row['cap'] or '-'}  {name}")
if new and not DRY:
    body = src[i:j].rstrip()
    assert body.endswith("]")
    head = body[:-1].rstrip()
    out = src[:i] + head + ",\n" + ",\n".join(row_text(r) for r in new) + "\n]" + src[j:]
    json.loads(out[out.index("["):out.rindex("]") + 1])
    io.open(DATASET, "w", encoding="utf-8", newline="\n").write(out)
if slate_add and not DRY:
    slate["catalysts"].sort(key=lambda c: str(c.get("date") or "9999"))
    io.open(DATAJS, "w", encoding="utf-8", newline="\n").write(s_[:k] + json.dumps(slate, ensure_ascii=False, separators=(",", ":"))
                                                               + s_[k + end:])
print(f"{len(new)} PDUFA row(s) {'would be ' if DRY else ''}added; {slate_add} slate row(s)")