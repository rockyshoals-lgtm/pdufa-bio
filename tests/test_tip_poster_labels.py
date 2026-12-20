# -*- coding: utf-8 -*-
"""A trial-in-progress poster (study design only) is never labeled as results (2026-12-20).

Geron's IMAGINE poster (ASH 2026 #3402) is resolved to the company's own release of the poster, so the ticker hub and
the calendar feed read "Results presented Dec 13, 2026" though the poster gave no results. readout_tip.is_tip() now
marks such rows; this checks every one on its ticker hub and in /calendar.ics.

    python tests/test_tip_poster_labels.py        PLANT=results makes it fail on purpose
"""
import html
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "pdufa_site_src")
sys.path.insert(0, ROOT)
from readout_tip import is_tip, LABEL  # noqa: E402

src = io.open(os.path.join(SITE, "api", "v1", "dataset.mjs"), encoding="utf-8").read()
rows = json.loads(src[src.index("["):src.rindex("]") + 1])
tips = [r for r in rows if r.get("type") == "Readout" and is_tip((r.get("_d") or {}).get("resolution"))]
ics = io.open(os.path.join(SITE, "calendar.ics"), encoding="utf-8").read().replace("\r\n ", "").replace("\n ", "")
bad = []
for r in tips:
    p = os.path.join(SITE, "ticker", r["t"], "index.html")
    if os.path.exists(p):
        doc = io.open(p, encoding="utf-8").read()
        if os.environ.get("PLANT") == "results":
            doc = doc.replace(LABEL, "Results presented")
        name = html.escape(str(r.get("name") or ""), quote=False)
        i = doc.find(f'<span class="d">{name}</span>')
        if i >= 0:
            badge = re.findall(r'<span class="badge past">([^<]*)</span>', doc[max(0, i - 400):i])
            if badge and not badge[-1].startswith(LABEL):
                bad.append(f"/ticker/{r['t']}: {r['id']} badge reads {badge[-1]!r}")
    name_ics = str(r.get("name") or "").replace(",", "\\,")[:60]
    j = ics.find(name_ics)
    if j >= 0 and re.match(r"[^\n]*\((results presented|results released)", ics[j:j + 400]):
        bad.append(f"calendar.ics: {r['id']} title says results")
if bad:
    print(f"FAIL test_tip_poster_labels: {len(bad)} trial-in-progress poster(s) labeled as results")
    print("\n".join("  " + b for b in bad))
    sys.exit(1)
assert tips, "no trial-in-progress row found; the guard has nothing to check"
print(f"OK test_tip_poster_labels: {len(tips)} trial-in-progress poster row(s) labeled as design only")
