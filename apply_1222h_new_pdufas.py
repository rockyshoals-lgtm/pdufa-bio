# -*- coding: utf-8 -*-
"""apply_1222h_new_pdufas.py -- two goal dates announced 2026-12-22: Merck/Moderna intismeran (BLA, Jun 28, 2027) and
Clene CNM-Au8 (NDA, accelerated approval, Jun 9, 2027).

Same mechanics as apply_1220c_new_pdufas.py. OMW sweep of sponsor releases Dec 20 - 22, 2026 (Eastern); each
release was re-read on the sponsor's page or its wire copy the same evening (Eastern). Every row quotes the sponsor's
own release, which states a DAY. No market data is read here: a row takes the cap tier the site already holds for its
ticker, or none. The dataset is edited in place, never re-serialised. Idempotent. Facts only, not investment advice.

    python apply_1220c_new_pdufas.py [--dry-run]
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
NOTE = ("Announced by the sponsor 2026-12-22 and re-read from the release the same day; "
        "the date is the sponsor's own statement.")
FILES = [os.path.join(HERE, "odin_cowork_dropbox", n) for n in ("2026-12-22b_new_pdufas.json",)]
SKIP = set()

# (id suffix, ticker, company if new, name, ta, slug, review) keyed by ticker in the red-teamed file
META = {
    "MRK": ("mrk_2027-06-28", None, "Intismeran autogene + KEYTRUDA - adjuvant melanoma (BLA, priority review; with Moderna)",
            "Oncology", "MRK-intismeran-melanoma"),
    "CLNN": ("clnn_2027-06-09", "Clene Inc.", "CNM-Au8 - ALS (NDA, accelerated approval, priority review)",
             "Neurology", "CLNN-cnm-au8-als"),
}

FILED = {
    "MRK": "Adjuvant treatment of completely resected stage IIB-IV melanoma, with KEYTRUDA (pembrolizumab)",
    "CLNN": "Amyotrophic lateral sclerosis (ALS)",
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
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402  (RULE 1: the row is checked on the Eastern date)
today = eastern_today()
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
    for extra in ("partner", "adcom", "pathway"):
        if rec.get(extra):
            row["_d"][extra] = rec[extra]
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
