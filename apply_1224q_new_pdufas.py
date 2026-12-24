# -*- coding: utf-8 -*-
"""apply_1224q_new_pdufas.py -- argenx VYVGART / VYVGART Hytrulo pediatric gMG sBLA, PDUFA February 2027 (month).

2026-12-24 (UTC): a competitor's January 2027 list was diffed against api/v1/dataset.mjs. pdufa.bio carried three
argenx readout rows and no PDUFA row. argenx's Q3 2026 release (GlobeNewswire, October 22, 2026, 01:00 ET) says:
"sBLA for VYVGART and VYVGART Hytrulo in pediatric gMG accepted for priority review by the FDA with a PDUFA target
action date in February 2027". Slide 6 of argenx's corporate presentation says the same ("PDUFA date: February 2027").

Month precision. Two aggregators print a day (January 3, 2027 and February 18, 2027); neither day is in an argenx
document that was read, so the row states the month only and is keyed to the month's last day as a sort key, like
the Roche Gazyva month rows (apply_1024_census_and_gazyva.py) and the quarter rows of apply_1222c_new_pdufas.py:
never shown as a day, kept out of the day-dated slate. Idempotent. Facts only, not investment advice.

    python apply_1224q_new_pdufas.py [--dry-run]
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
FILES = [os.path.join(HERE, "odin_cowork_dropbox", "2026-12-24_new_pdufas.json")]
NOTE = ("Found 2026-12-24 by comparing other calendars with this one and re-read on the release itself; "
        "the month is the sponsor's own statement.")

# id suffix, name, ta, slug, filed indication (<=120), date note
META = {
    "ARGX-efgartigimod-pediatric-gmg": ("argx_2027-02-28",
            "Efgartigimod (VYVGART and VYVGART Hytrulo) - pediatric generalized myasthenia gravis (sBLA)",
            "CNS", "ARGX-efgartigimod-pediatric-gmg",
            "Pediatric generalized myasthenia gravis (gMG)",
            "argenx stated the PDUFA target action date as February 2027, with no day. The row is keyed to the "
            "month's last day as a sort key only; it is not a stated goal day."),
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
new = []
for rec in recs:
    if rec.get("rt_verdict") not in ("CONFIRMED", "FIX"):
        continue
    tk = rec["ticker"]
    sfx, name, ta, slug, filed, dnote = META[rec["meta_key"]]
    assert len(filed) <= 120, tk
    assert rec.get("goal_precision") == "month" and rec["goal_date"] == sfx.split("_")[1], (tk, rec["goal_date"])
    rid = "pdufa_" + sfx
    if rid in ids:
        print(f"  = {rid}: already present")
        continue
    assert slug not in slugs and f"/pdufa/{slug}" not in slugs, slug
    known = next((r for r in rows if r.get("t") == tk and r.get("company")), None)
    company = (known or {}).get("company") or rec["company"]
    row = {"id": rid, "t": tk, "company": company, "d": rec["goal_date"], "dp": "month", "dm": rec["goal_date"][:7],
           "name": name, "type": "PDUFA", "ta": ta, "cap": (known or {}).get("cap") or "", "st": "Upcoming",
           "ua": NOW, "url": f"/pdufa/{slug}",
           "_d": {"indication": rec["indication"], "event_slug": slug, "source": rec["source_label"],
                  "source_url": rec["source_url"], "source_quote": rec["goal_quote"], "source_note": NOTE,
                  "date_note": dnote, "goal_date": "February 2027 (month stated by the sponsor)",
                  "app_type": rec["app_type"], "app_type_quote": rec["app_type_quote"],
                  "filed_indication": filed, "indication_quote": rec["indication_quote"],
                  "review_type": rec.get("review") or "unstated", "verified_at": today.isoformat(),
                  "listing": rec["listing"],
                  "runup_note": "Run-up is measured for day-dated goals and decided events only",
                  "date_history": [{"date": rec["goal_date"],
                                    "note": f"created {today.isoformat()} from the sponsor's own statement "
                                            f"(press release {rec['source_date']}): month only"}]}}
    new.append(row)
    print(f"  + {rid}: {tk} {row['d'][:7]} (month) {row['cap'] or '-'}  {name}")
if new and not DRY:
    body = src[i:j].rstrip()
    assert body.endswith("]")
    head = body[:-1].rstrip()
    out = src[:i] + head + ",\n" + ",\n".join(row_text(r) for r in new) + "\n]" + src[j:]
    json.loads(out[out.index("["):out.rindex("]") + 1])
    io.open(DATASET, "w", encoding="utf-8", newline="\n").write(out)
print(f"{len(new)} PDUFA row(s) {'would be ' if DRY else ''}added")