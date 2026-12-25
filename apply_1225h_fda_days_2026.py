# -*- coding: utf-8 -*-
"""apply_1225h_fda_days_2026.py -- three 2026 decision pages gave the sponsor's announcement day as the FDA's (OMW 2026-12-25).

Read at the source on 2026-12-24/25 (ET); each page had cited no source at all:
- /fda-decision/ABBV-2026-06-16, SKINVIVE by JUVEDERM (a device): PMA P110033 supplement S099 (Allergan), FDA decision
  date 06/11/2026 in the PMA database, letter dated June 11, 2026 (neck lines, adults over 21). Allergan Aesthetics
  announced it June 16, 2026 (PR Newswire, Irvine, 8:00 AM ET), before the US open.
- /fda-decision/AMRX-2026-06-04, romidepsin injection solution 27.5 mg/5.5 mL: ANDA 219099, approval date 06/02/2026 on
  Drugs@FDA (applicant Amneal; the letter is an image scan). Amneal announced it June 4, 2026 (GlobeNewswire, 8:00 AM EDT).
- /fda-decision/MRK-2026-06-18, CAPVAXIVE: CBER approval letter for BL 125814/428 (Merck Sharp & Dohme LLC) dated
  June 17, 2026, extending the indication to children and adolescents 2 through 17 at increased risk. Merck announced it
  June 18, 2026 at 6:45 AM EDT (Business Wire), before the US open.
Each page keeps its address (the announcement day, a trading day). _fda_action_archive.json gets the FDA record, so the
rebuild's injectors state the FDA's day; this puts it in the key facts and h1 with an "Announced" fact beside it and adds
/corrections entries. Idempotent. Facts only, not investment advice.
"""
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402  (RULE 1)

SITE = os.path.join(HERE, "pdufa_site_src")
ARCH = os.path.join(HERE, "_fda_action_archive.json")
CORR = os.path.join(HERE, "_corrections.json")
DAY = eastern_today().isoformat()
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONTH = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
         "December"]
FIX = [  # slug, FDA day, record, url, name, announced (kv text), announcement source, basis
    ("ABBV-2026-06-16", "2026-06-11", "PMA P110033 S099",
     "https://www.accessdata.fda.gov/cdrh_docs/pdf11/P110033S099A.pdf",
     "SKINVIVE by JUVEDERM, neck lines (PMA supplement)", "2026-06-16, 8:00 AM ET, before the US open",
     "Allergan Aesthetics (AbbVie) release, June 16, 2026 (PR Newswire)", "FDA approval letter dated June 11, 2026; PMA database decision date 06/11/2026"),
    ("AMRX-2026-06-04", "2026-06-02", "ANDA 219099",
     "https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=219099",
     "Romidepsin injection solution, 27.5 mg/5.5 mL (ANDA)", "2026-06-04, 8:00 AM ET, before the US open",
     "Amneal release, June 4, 2026 (GlobeNewswire)", "Drugs@FDA lists approval 06/02/2026 (letter is an image scan)"),
    ("MRK-2026-06-18", "2026-06-17", "BL 125814/428",
     "https://www.fda.gov/media/193219/download",
     "CAPVAXIVE, children and adolescents 2 through 17 at increased risk", "2026-06-18, 6:45 AM ET, before the US open",
     "Merck release, June 18, 2026 (Business Wire)", "CBER approval letter dated June 17, 2026"),
]


def h(iso, long=False):
    y, m, d = iso.split("-")
    return f"{(MONTH if long else MON)[int(m) - 1]} {int(d)}, {y}"


def main():
    arch = json.load(io.open(ARCH, encoding="utf-8"))
    corr = json.load(io.open(CORR, encoding="utf-8"))
    na = np_ = nc = 0
    for slug, fda, record, url, name, ann, ann_src, basis in FIX:
        tk, day = slug.split("-", 1)
        rec = {"basis": f"OMW 2026-12-25: {basis}", "checked": DAY, "date": fda, "name": name, "oc": "Approved",
               "record": record, "source_url": url}
        if (arch.get(slug) or {}).get("date") != fda or (arch.get(slug) or {}).get("source_url") != url:
            arch[slug] = rec
            na += 1
        p = os.path.join(SITE, "fda-decision", slug, "index.html")
        doc = io.open(p, encoding="utf-8").read()
        new = doc.replace(f'<div class="kv"><span>FDA decision date</span><b>{day}</b></div>',
                          f'<div class="kv"><span>FDA decision date</span><b>{fda}</b></div>'
                          f'<div class="kv"><span>Announced</span><b>{ann}</b></div>')
        new = new.replace(f'<h1>{tk} <span class="g">FDA decision</span>: {h(day)}</h1>',
                          f'<h1>{tk} <span class="g">FDA decision</span>: {h(fda)} (announced {h(day)})</h1>')
        assert f"<b>{fda}</b>" in new and f"(announced {h(day)})</h1>" in new, (slug, "page shape changed")
        if new != doc:
            io.open(p, "w", encoding="utf-8").write(new)
            np_ += 1
        e = {"date": DAY, "page": f"/fda-decision/{slug}",
             "was": (f"Its key facts and title gave {h(day, True)}, the day the approval was announced, as the FDA decision "
                     f"date, and the page cited no source."),
             "now": (f"The FDA's record ({record}) gives {h(fda, True)}; it was announced on {h(day, True)}. The page now "
                     f"gives both days and links the FDA record."),
             "source": f"FDA, {record} ({url}); {ann_src}"}
        if not any(x.get("page") == e["page"] and x.get("was") == e["was"] for x in corr["entries"]):
            corr["entries"].append(e)
            nc += 1
    if na:
        io.open(ARCH, "w", encoding="utf-8").write(json.dumps(arch, indent=1, ensure_ascii=False, sort_keys=True) + "\n")
    if nc:
        io.open(CORR, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
    print(f"done: {na} archive record(s), {np_} page(s), {nc} correction(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
