# -*- coding: utf-8 -*-
"""apply_1222c_new_pdufas.py -- Zealand Pharma dasiglucagon (congenital hyperinsulinism) NDA resubmission, PDUFA end of Q2 2027.

OMW sweep, 2026-12-22 (Eastern): sponsor releases Dec 15 - 22, 2026 searched for newly announced PDUFA dates and
diffed against api/v1/dataset.mjs. One new row: Zealand Pharma's Dec 21, 2026 release (GlobeNewswire, 11:00 ET)
says the FDA accepted its NDA resubmission for dasiglucagon in pediatric congenital hyperinsulinism and "has set a
Prescription Drug User Fee Act (PDUFA) target action date at the end of the second quarter of 2027". Quarter
precision, so the row is keyed to the quarter's last day as a sort key, like apply_1213_new_pdufas.py's AstraZeneca
rows: never shown as a day, kept out of the day-dated slate. Zealand is no longer US-listed; the row uses the OTC ADR
symbol ZLDPF from the SEC's company tickers list and records the primary listing, as the HNSBF row does.
Left out of this batch: Takeda ENTYVIO IV pediatric approval (Dec 21) and Luye ERZOFRI 351 mg sNDA approval
(Dec 15), which were never tracked rows. Idempotent. Facts only, not investment advice.

    python apply_1222c_new_pdufas.py [--dry-run]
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
FILES = [os.path.join(HERE, "odin_cowork_dropbox", "2026-12-22_new_pdufas.json")]
NOTE = ("Found 2026-12-22 by an OMW sweep of sponsor releases (Dec 15 - 22, 2026) and re-read on the "
        "release itself; the quarter is the sponsor's own statement.")

# id suffix, name, ta, slug, filed indication (<=120), date note
META = {
    "ZLDPF-dasiglucagon": ("zldpf_2027-06-30",
            "Dasiglucagon - congenital hyperinsulinism (NDA resubmission)",
            "Endocrinology / Metabolic", "ZLDPF-dasiglucagon-chi",
            "Hypoglycemia in pediatric patients with congenital hyperinsulinism (CHI)",
            "Zealand stated the PDUFA date as the end of the second quarter of 2027, with no day. The row is keyed to "
            "the quarter's last day as a sort key only; it is not a stated goal day."),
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
                  "listing": rec["listing"],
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
