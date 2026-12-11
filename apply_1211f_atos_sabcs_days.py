# -*- coding: utf-8 -*-
"""apply_1211f_atos_sabcs_days.py -- tighten Atossa's two SABCS 2026 readout rows to the session day.

Source read 2026-12-11 ~13:05 UTC (05:05 Pacific, 08:05 Eastern; RULE 1): Atossa release, PRNewswire,
dateline "SEATTLE, Dec. 2, 2026 /PRNewswire/", "Atossa Therapeutics Announces Four (Z)-Endoxifen Abstracts at the
2026 San Antonio Breast Cancer Symposium". Session times are Central (CT).
  - Abstract 1889, RF7-2, Oral Presentation (Rapid Fire), elagolix versus a GnRH agonist for ovarian function
    suppression with neoadjuvant (Z)-endoxifen: "Friday, December 11, 1:00–2:00 p.m. CT | Stars at Night 1–2".
    "The presentation will include data from the I-SPY 2 Endocrine Optimization Pilot comparing elagolix with a ..."
    The release does not mention the abemaciclib arm.
  - Abstract 1676, P3-4-08, poster, 24-month follow-up from the randomized Phase 2 ATOS-016R (KARISMA) study:
    "Thursday, December 10, 12:30–2:00 p.m. CT | Exhibit Hall".
Facts only; not investment advice.
"""
import datetime as dt
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
DAY = "2026-12-11"
REL = ("https://www.prnewswire.com/news-releases/atossa-therapeutics-announces-four-z-endoxifen-abstracts-at-the-"
       "2026-san-antonio-breast-cancer-symposium-302954759.html")
FIX = {
    "readout_atos_2026-12-31": {
        "d": "2026-12-11",
        "name": "(Z)-endoxifen + elagolix / (Z)-endoxifen + abemaciclib I-SPY2 Phase 2 Select data, SABCS oral RF7-2",
        "quote": "Friday, December 11, 1:00–2:00 p.m. CT | Stars at Night 1–2",
        "label": "Friday, December 11, 1:00–2:00 p.m. CT (SABCS Rapid Fire oral RF7-2)",
        "described": ("Select I-SPY 2 data, SABCS Rapid Fire oral RF7-2 (abstract 1889): elagolix versus a GnRH "
                      "agonist for ovarian function suppression with neoadjuvant (Z)-endoxifen. The December 2 release "
                      "does not mention the abemaciclib arm."),
        "text": ("The presentation will include data from the I-SPY 2 Endocrine Optimization Pilot comparing elagolix "
                 "with a gonadotropin-releasing hormone (GnRH) agonist"),
    },
    "readout_atos_2026-12-31-x": {
        "d": "2026-12-10",
        "name": "(Z)-endoxifen Karisma 24-month follow-up results, SABCS poster P3-4-08",
        "quote": "Thursday, December 10, 12:30–2:00 p.m. CT | Exhibit Hall",
        "label": "Thursday, December 10, 12:30–2:00 p.m. CT (SABCS poster P3-4-08)",
        "described": ("KARISMA (ATOS-016R) 24-month follow-up of mammographic breast density reduction, SABCS poster "
                      "P3-4-08 (abstract 1676)"),
        "text": ("The 24-month KARISMA follow-up examines whether changes in mammographic breast density persist"),
    },
}

src = io.open(DATASET, encoding="utf-8").read()
i, j = src.index("["), src.rindex("]") + 1
rows = json.loads(src[i:j])
asc = src[i:j] == json.dumps(rows, indent=1, ensure_ascii=True)
for r in rows:
    f = FIX.get(r["id"])
    if not f:
        continue
    d = r["_d"]
    if d.get("guided_precision") == "day" and d.get("source_url") == REL:
        print("  already applied:", r["id"])
        continue
    assert r["st"] == "Guided" and r["dp"] == "month" and r["d"] == "2026-12-11", r["id"]
    was = f"Was {r['d']} (window {d.get('guided_window')}, SABCS in December 2026)."
    r.update({"d": f["d"], "dp": "day", "name": f["name"], "url": REL, "ua": NOW})
    d.update({
        "guided_precision": "day", "guided_window": f["d"], "guided_label": f["label"],
        "guided_form": "press release", "guided_filed": "2026-12-02",
        "guidance_text": f["text"], "source_url": REL,
        "readout_described": f["described"], "date_quote": f["quote"],
    })
    d["red_team"] = (f"{DAY}: Atossa's December 2, 2026 release read by hand; session day and time quoted verbatim "
                     f"(times are Central). " + d.get("red_team", ""))
    if len(d["red_team"]) > 600:
        d["red_team"] = d["red_team"][:599].rsplit(" ", 1)[0] + "\u2026"
    d.setdefault("date_history", []).append({
        "date": f["d"], "changed": DAY,
        "why": (f"Tightened to the session day in the company's release of 2026-12-02: “{f['quote']}”. {was}"),
    })
    print("  ", r["id"], "->", f["d"], "day")
io.open(DATASET, "w", encoding="utf-8").write(src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:])
