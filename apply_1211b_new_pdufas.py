# -*- coding: utf-8 -*-
"""apply_1211b_new_pdufas.py -- Aquestive LIBERVANT ages 6-11 Type 9 NDA goal date (2026-12-11).

Same mechanics as apply_1211_new_pdufas.py (read that docstring); one row from the same Aquestive release.

OMW accuracy sweep, 2026-12-11: a sweep of sponsor releases and SEC exhibits Nov 3 - Dec 11, 2026 for newly
announced PDUFA goal dates, then a census of every pending 2027 goal date (aggregator calendars used only as lead
lists), diffed against api/v1/dataset.mjs. Left out: ETON KHINDIVI (May 28, 2027) because Eton calls the filing a
"Prior Approval Supplement" and the publish gate needs the sponsor's own words naming the application type; argenx
pediatric gMG because only a slide ties the day (Feb 18, 2027) to that filing. Every row quotes the sponsor's own release (newswire,
IR page or SEC exhibit), which states a DAY, and every row was re-opened by an independent red-team pass
(quote, date, application type, indication, ticker). No market data is read here: a row takes the cap tier the site
already holds for its ticker, or none. The dataset is edited in place (new rows inserted as text before the closing
bracket), never re-serialised, so the diff holds only the new rows. Idempotent. Facts only, not investment advice.

    python apply_1211b_new_pdufas.py [--dry-run]
"""
import datetime as dt
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
DATASET = os.path.join(SITE, "api", "v1", "dataset.mjs")
DATAJS = os.path.join(SITE, "api", "data.js")
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
DRY = "--dry-run" in sys.argv
NOTE = ("Found 2026-12-11 by an OMW sweep of sponsor releases (Nov 3 - Dec 11, 2026) and re-opened by an "
        "independent red-team pass; the date is the sponsor's own statement.")
FILES = [os.path.join(HERE, "odin_cowork_dropbox", n) for n in ("2026-12-11_new_pdufas_b.json",)]
SKIP = set()

# (id suffix, ticker, company if new, name, ta, slug, review) keyed by ticker in the red-teamed file
META = {
    "AQST": ("aqst_2027-03-29", None, "LIBERVANT (diazepam) buccal film - ages 6 to 11 label expansion (Type 9 NDA)",
             "Neurology", "AQST-libervant-ages-6-11"),
}

FILED = {
    "AQST": "Acute treatment of seizure clusters, adding patients six to eleven years of age to the label",
}


def row_text(row):
    return "\n".join(" " + ln for ln in json.dumps(row, indent=1, ensure_ascii=False).split("\n"))


recs = [x for fn in FILES for x in json.load(io.open(fn, encoding="utf-8"))]
src = io.open(DATASET, encoding="utf-8").read()
i, j = src.index("["), src.rindex("]") + 1
rows = json.loads(src[i:j])
ids = {r["id"] for r in rows}
slugs = {str((r.get("_d") or {}).get("event_slug") or "") for r in rows} | {str(r.get("url") or "") for r in rows}
s_ = io.open(DATAJS, encoding="utf-8").read()
k = s_.find("const SLATE=") + len("const SLATE=")
slate, end = json.JSONDecoder().raw_decode(s_[k:])
today = dt.date.today()
new = []
for rec in recs:
    if rec.get("rt_verdict") not in ("CONFIRMED", "FIX") or rec["ticker"] in SKIP:
        continue
    tk = rec["ticker"]
    sfx, co, name, ta, slug = META[tk]
    filed = FILED[tk]
    assert len(filed) <= 120, tk
    rid = "pdufa_" + sfx
    assert rec["goal_date"] == sfx.split("_")[1], (tk, rec["goal_date"])
    if rid in ids:
        print(f"  = {rid}: already present")
        continue
    assert slug not in slugs and f"/pdufa/{slug}" not in slugs, slug
    known = next((r for r in rows if r.get("t") == tk and r.get("company")), None)
    company = (known or {}).get("company") or co or rec["company"]
    row = {"id": rid, "t": tk, "company": company, "d": rec["goal_date"], "dp": "day", "name": name, "type": "PDUFA",
           "ta": ta, "cap": (known or {}).get("cap") or "", "st": "Upcoming", "ua": NOW, "url": f"/pdufa/{slug}",
           "_d": {"indication": rec["indication"], "event_slug": slug, "source": rec["source_label"],
                  "source_url": rec["source_url"], "source_quote": rec["goal_quote"], "source_note": NOTE,
                  "app_type": rec["app_type"], "app_type_quote": rec["app_type_quote"],
                  "filed_indication": filed, "indication_quote": rec["indication_quote"],
                  "review_type": rec.get("review") or "unstated", "verified_at": today.isoformat()}}
    new.append(row)
    ref = next((c for c in slate["catalysts"] if c.get("ticker") == tk), {})
    slate["catalysts"].append({"ticker": tk, "name": ref.get("name") or company, "date": row["d"],
                               "t_minus": (dt.date.fromisoformat(row["d"]) - today).days, "drug": name,
                               "indication": rec["indication"], "price": ref.get("price"), "mcap": ref.get("mcap"),
                               "cap": row["cap"], "adv": ref.get("adv"), "cash_months": ref.get("cash_months")})
    print(f"  + {rid}: {tk} {row['d']} {row['cap'] or '-'}  {name}")
if new and not DRY:
    body = src[i:j].rstrip()
    assert body.endswith("]")
    head = body[:-1].rstrip()
    out = src[:i] + head + ",\n" + ",\n".join(row_text(r) for r in new) + "\n]" + src[j:]
    json.loads(out[out.index("["):out.rindex("]") + 1])
    io.open(DATASET, "w", encoding="utf-8").write(out)
    slate["catalysts"].sort(key=lambda c: str(c.get("date") or "9999"))
    io.open(DATAJS, "w", encoding="utf-8").write(s_[:k] + json.dumps(slate, ensure_ascii=False, separators=(",", ":"))
                                                  + s_[k + end:])
print(f"{len(new)} PDUFA row(s) {'would be ' if DRY else ''}added (dataset + slate)")
