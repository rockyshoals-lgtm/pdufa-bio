# -*- coding: utf-8 -*-
"""apply_1223c_new_pdufas.py -- Biohaven VYGLXIA (troriluzole) NDA resubmission for spinocerebellar ataxia, goal date
Q1 2027, with an FDA advisory committee meeting on Feb 8, 2027.

OMW, 2026-12-23 (Eastern): FDA advisory committee notices checked against the dataset. The Federal Register notice of
Dec 15, 2026 (2026-25515) schedules the Peripheral and Central Nervous System Drugs Advisory Committee on Feb 8, 2027
for NDA 210862 (troriluzole), and pdufa.bio had no row for the review. Biohaven's 8-K of Oct 22, 2026 says the FDA
accepted the resubmission and "has assigned a user fee goal date in the first quarter of 2027": quarter precision, so
the row is keyed to the quarter's last day as a sort key only (same mechanics as apply_1222c_new_pdufas.py). The
sponsor's advisory-committee sentence is the row's sponsor caveat; the meeting date is the Federal Register's.
Idempotent. Facts only, not investment advice.

    python apply_1223c_new_pdufas.py [--dry-run]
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
FILES = [os.path.join(HERE, "odin_cowork_dropbox", "2026-12-23c_new_pdufas.json")]
NOTE = ("Found 2026-12-23 by checking FDA advisory committee notices against the dataset, and read on the "
        "sponsor's 8-K itself; the quarter is the sponsor's own statement.")

# id suffix, name, ta, slug, filed indication (<=120), date note
META = {
    "BHVN-troriluzole": ("bhvn_2027-03-31",
            "VYGLXIA (troriluzole) - spinocerebellar ataxia (NDA resubmission)",
            "Neurology", "BHVN-vyglxia-troriluzole-sca",
            "Spinocerebellar ataxia (SCA)",
            "Biohaven stated the user fee goal date as the first quarter of 2027, with no day. The row is keyed to the "
            "quarter's last day as a sort key only; it is not a stated goal day."),
}


def row_text(row):
    return "\n".join(" " + ln for ln in json.dumps(row, indent=1, ensure_ascii=False).split("\n"))


recs = [x for fn in FILES for x in json.load(io.open(fn, encoding="utf-8"))]
src = io.open(DATASET, encoding="utf-8").read()
i, j = src.index("["), src.rindex("]") + 1
rows = json.loads(src[i:j])
ids = {r["id"] for r in rows}
slugs = {str((r.get("_d") or {}).get("event_slug") or "") for r in rows} | {str(r.get("url") or "") for r in rows}
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402  (RULE 1)
today = eastern_today()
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
                  "date_note": dnote, "goal_date": "Q1 2027 (quarter stated by the sponsor)",
                  "app_type": rec["app_type"], "app_type_quote": rec["app_type_quote"],
                  "filed_indication": filed, "indication_quote": rec["indication_quote"],
                  "review_type": rec.get("review") or "unstated", "verified_at": today.isoformat(),
                  "listing": rec["listing"],
                  "runup_note": "Run-up is measured for day-dated goals and decided events only",
                  "date_history": [{"date": rec["goal_date"],
                                    "note": f"created {today.isoformat()} from the sponsor's own statement "
                                            f"(8-K {rec['source_date']}): quarter only"}],
                  "sponsor_caveat": rec["adcom_quote"],
                  "sponsor_caveat_source": "Biohaven 8-K, October 22, 2026",
                  "sponsor_caveat_url": rec["source_url"], "sponsor_caveat_date": rec["source_date"],
                  "sponsor_caveat_checked": today.isoformat(),
                  "adcom_date": rec["adcom_date"], "adcom_source_url": rec["adcom_source_url"],
                  "adcom_source_quote": rec["adcom_source_quote"]}}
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
