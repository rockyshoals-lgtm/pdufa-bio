# -*- coding: utf-8 -*-
"""CI guard: time-derived statuses are computed at REQUEST time (audit 2026-10-03, Tier 1.5).

While the build stalled (2026-09-27 to 10-03) the API kept serving the statuses baked into
dataset.mjs: AACR Pancreatic and ASTRO "In progress" after they ended, EASD and WMS "Scheduled"
while they ran. This runs the API's own code (api/v1/_lib.mjs, under node) for several Eastern dates,
including 2026-10-03, and fails when:
  * a Conference row's served status disagrees with its dates on that day
    (end < today -> Ended; start <= today <= end -> In progress; else Scheduled);
  * an Upcoming day-precision PDUFA whose goal date has passed is not served as "Awaiting";
  * a Decided row is served as anything but Decided;
  * the ?status= filter does not use the request-time status.

    python tests/test_request_time_status.py
"""
import json
import os
import shutil
import subprocess
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import readout_interim  # noqa: E402
from readout_tip import is_tip, LABEL  # noqa: E402
LIB = os.path.join(HERE, "pdufa_site_src", "api", "v1", "_lib.mjs").replace("\\", "/")

JS = r"""
const m = await import('file:///%s');
const out = [];
for (const today of ['2026-09-27', '2026-10-03', '2026-10-15', '2027-01-04']) {
  for (const e of m.DATA) {
    if (!['Conference', 'PDUFA', 'Readout'].includes(e.type)) continue;
    out.push([today, e.id, e.type, e.st, e.dp, e.d, (e._d && e._d.end) || e.dm || null, m.liveStatus(e, today), (e._d && e._d.registry) || null, (e._d && e._d.resolution) || null, (e._d && e._d.interim_release) || null, e.dm || null]);
  }
}
const src = (await import('node:fs')).readFileSync(new URL('file:///%s'), 'utf8');
console.log(JSON.stringify({ rows: out,
  shape_uses_live: /const live = liveStatus\(e\)/.test(src),
  filter_uses_live: /rows\.filter\(e => String\(liveStatus\(e, td\)/.test(src) }));
""" % (LIB, LIB)


def expected(typ, st, dp, d, end, today, reg=None, res=None, ir=None, dm=None):
    s = _expected(typ, st, dp, d, end, today, reg, res)
    # 2026-12-25 (readout_interim.py): a passed window with no result names the interim release made before it closed
    if typ == "Readout" and s and re.match(r"^(Window passed|No topline as of|Completed per registry|Scheduled date "
                                           r"passed|Results posted on ClinicalTrials\.gov)", s):
        ix = readout_interim.interim({"interim_release": ir, "resolution": res}, {"d": d, "dp": dp, "dm": dm})
        if ix:
            s += "; interim data released " + ix["date"]
    return s


def _expected(typ, st, dp, d, end, today, reg=None, res=None):
    if typ == "Conference":
        end = (end or d)[:10]
        return "Ended" if end < today else ("In progress" if d[:10] <= today else "Scheduled")
    if typ == "PDUFA" and st == "Upcoming" and dp == "day" and d[:10] < today:
        return "Awaiting"
    if typ == "Readout" and st in ("Estimated", "Guided"):
        # audit 2026-10-11 section 2c: a passed window states what we found (resolve_past_readouts.py)
        res = res or {}
        if res.get("state") == "sponsor_release" and res.get("date"):
            if is_tip(res):  # 2026-12-28: a trial-in-progress poster gives the study design only (readout_tip.py)
                return LABEL + " " + str(res["date"])[:10]
            if res.get("kind") == "presentation":  # 2026-12-01: posted by the company, no press release
                return "Company-posted presentation " + str(res["date"])[:10]
            if res.get("kind") == "publication":  # 2026-12-31: a journal paper, not a company release
                return "Published paper " + str(res["date"])[:10]
            return "Sponsor release " + str(res["date"])[:10]
        if res.get("state") == "company_stopped" and res.get("date"):
            return "Stopped per company " + str(res["date"])[:10]
        ended = ((end or d)[:7] < today[:7]) if dp == "month" else (d[:10] < today)
        if reg:
            os_ = reg.get("overall_status") or ""
            if os_ in ("TERMINATED", "WITHDRAWN", "SUSPENDED"):
                return os_.title() + " per registry"
            if os_ == "COMPLETED" or (reg.get("primary_completion_type") == "ACTUAL"
                                      and str(reg.get("primary_completion") or "9999")[:10] <= today):
                if res.get("state") == "no_topline" and res.get("checked"):
                    return "Completed per registry, no topline as of " + str(res["checked"])[:10]
                return "Completed per registry"
        if ended and res.get("state") == "no_topline" and res.get("checked"):
            return ("Scheduled date passed, no company results release as of " if dp == "day" else "No topline as of ") + str(res["checked"])[:10]
        if ended and res.get("state") == "results_posted_registry" and res.get("date"):
            return "Results posted on ClinicalTrials.gov " + str(res["date"])[:10]
        return "Window passed" if ended else st
    return st


def main():
    node = shutil.which("node")
    if not node:
        print("FAIL: node not found; this guard runs the API's own code")
        return 1
    r = subprocess.run([node, "--input-type=module", "-e", JS], capture_output=True, text=True, cwd=HERE)
    if r.returncode != 0:
        print("FAIL: node could not run api/v1/_lib.mjs:\n" + r.stderr[-1500:])
        return 1
    j = json.loads(r.stdout.strip().splitlines()[-1])
    fails = []
    if not j["shape_uses_live"]:
        fails.append("shape() does not apply liveStatus(e): the baked status is served")
    if not j["filter_uses_live"]:
        fails.append("?status= filters on the baked status, not the request-time one")
    for today, rid, typ, st, dp, d, end, got, reg, res, ir, dm in j["rows"]:
        want = expected(typ, st, dp, d, end, today, reg, res, ir, dm)
        if got != want:
            fails.append(f"{today} {rid}: served {got!r}, dates say {want!r} (baked {st!r})")
    if fails:
        print(f"FAIL: {len(fails)} request-time status failure(s):")
        for f in fails[:20]:
            print("   " + f)
        return 1
    n = len({x[1] for x in j['rows']})
    print(f"OK -- {n} Conference/PDUFA/Readout rows x 4 Eastern dates: statuses follow the date, not the build.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
