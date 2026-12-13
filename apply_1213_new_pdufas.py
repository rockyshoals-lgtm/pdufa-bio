# -*- coding: utf-8 -*-
"""apply_1213_new_pdufas.py -- AstraZeneca Orpathys + Tagrisso NDA and Sone-Ve BLA, PDUFAs in Q2 2027 (2026-12-13).

Second row (Sone-Ve, AstraZeneca release 2026-11-19) added the same day from a sweep lead the thread confirmed.

OMW sweep, 2026-12-13: sponsor releases Nov 20 - Dec 13, 2026 searched for newly announced PDUFA dates and
diffed against api/v1/dataset.mjs. One new row. AstraZeneca states the date to the QUARTER only ("anticipated
during the second quarter of 2027"), so the row is quarter precision on the quarter's last day, like
pdufa_pfe_2026-12-31 (Pfizer's Q4 2026 talazoparib goal): a sort key, never shown as a day, and kept out of
the day-dated slate. Left out: Pfizer LITFULO vitiligo ("PDUFA action date in the second half of 2027")
because Pfizer's release says "supplemental application" without naming sNDA, and the publish gate needs the
sponsor's own words for the application type.

Same mechanics as apply_1211b_new_pdufas.py: the row quotes the sponsor's own release, was re-opened by the
thread on the sponsor's site, takes the cap tier the site already holds for the ticker, and is inserted as
text before the dataset's closing bracket (no re-serialisation). Idempotent. Facts only, not investment advice.

    python apply_1213_new_pdufas.py [--dry-run]
"""
import datetime as dt
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
DRY = "--dry-run" in sys.argv
FILES = [os.path.join(HERE, "odin_cowork_dropbox", "2026-12-13_new_pdufas.json")]
NOTE = ("Found 2026-12-13 by an OMW sweep of sponsor releases (Nov 20 - Dec 13, 2026) and re-opened on the "
        "sponsor's own site; the quarter is the sponsor's own statement.")

# id suffix, name, ta, slug, filed indication (<=120), date note
META = {
    "AZN-orpathys": ("azn_2027-06-30_orpathys",
            "Orpathys (savolitinib) + Tagrisso (osimertinib) - (SAFFRON)",
            "Oncology", "AZN-orpathys-tagrisso-saffron",
            "EGFR-mutated NSCLC with MET overexpression or amplification, after progression on Tagrisso",
            "AstraZeneca stated the PDUFA date to the quarter only (Q2 2027). The row is keyed to the quarter's "
            "last day as a sort key only; it is not a stated goal day."),
    "AZN-sone-ve": ("azn_2027-06-30_sone-ve",
            "Sonesitatug vedotin (Sone-Ve) - (CLARITY-Gastric01)",
            "Oncology", "AZN-sonesitatug-vedotin-clarity-gastric01",
            "2L+ CLDN18.2-positive advanced gastric, GEJ or oesophageal adenocarcinoma",
            "AstraZeneca stated the PDUFA date to the quarter only (Q2 2027). The row is keyed to the quarter's "
            "last day as a sort key only; it is not a stated goal day."),
}


def row_text(row):
    return "\n".join(" " + ln for ln in json.dumps(row, indent=1, ensure_ascii=False).split("\n"))


recs = [x for fn in FILES for x in json.load(io.open(fn, encoding="utf-8"))]
src = io.open(DATASET, encoding="utf-8").read()
i, j = src.index("["), src.rindex("]") + 1
rows = json.loads(src[i:j])
ids = {r["id"] for r in rows}
slugs = {str((r.get("_d") or {}).get("event_slug") or "") for r in rows} | {str(r.get("url") or "") for r in rows}
today = dt.date.today()
new = []
for rec in recs:
    if rec.get("rt_verdict") not in ("CONFIRMED", "FIX"):
        continue
    tk = rec["ticker"]
    sfx, name, ta, slug, filed, dnote = META[rec["meta_key"]]
    assert len(filed) <= 120, tk
    assert rec.get("goal_precision") == "quarter" and rec["goal_date"] == sfx.split("_")[1], (tk, rec["goal_date"])
    rid = "pdufa_" + sfx
    if rid in ids:
        print(f"  = {rid}: already present")
        continue
    assert slug not in slugs and f"/pdufa/{slug}" not in slugs, slug
    known = next((r for r in rows if r.get("t") == tk and r.get("company")), None)
    company = (known or {}).get("company") or rec["company"]
    row = {"id": rid, "t": tk, "company": company, "d": rec["goal_date"], "dp": "quarter", "dm": rec["goal_date"][:7],
           "name": name, "type": "PDUFA", "ta": ta, "cap": (known or {}).get("cap") or "", "st": "Upcoming",
           "ua": NOW, "url": f"/pdufa/{slug}",
           "_d": {"indication": rec["indication"], "event_slug": slug, "source": rec["source_label"],
                  "source_url": rec["source_url"], "source_quote": rec["goal_quote"], "source_note": NOTE,
                  "date_note": dnote, "goal_date": "Q2 2027 (quarter stated by the sponsor)",
                  "app_type": rec["app_type"], "app_type_quote": rec["app_type_quote"],
                  "filed_indication": filed, "indication_quote": rec["indication_quote"],
                  "review_type": rec.get("review") or "unstated", "verified_at": today.isoformat(),
                  "runup_note": "Run-up is measured for day-dated goals and decided events only",
                  "date_history": [{"date": rec["goal_date"],
                                    "note": f"created {today.isoformat()} from the sponsor's own statement "
                                            f"(press release {rec['source_date']}): quarter only"}]}}
    new.append(row)
    print(f"  + {rid}: {tk} {row['d']} (quarter) {row['cap'] or '-'}  {name}")
if new and not DRY:
    body = src[i:j].rstrip()
    assert body.endswith("]")
    head = body[:-1].rstrip()
    out = src[:i] + head + ",\n" + ",\n".join(row_text(r) for r in new) + "\n]" + src[j:]
    json.loads(out[out.index("["):out.rindex("]") + 1])
    io.open(DATASET, "w", encoding="utf-8").write(out)
print(f"{len(new)} PDUFA row(s) {'would be ' if DRY else ''}added")
