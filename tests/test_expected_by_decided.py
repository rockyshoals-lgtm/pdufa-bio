# -*- coding: utf-8 -*-
"""CI guard (OMW 2027-01-02): a decided row whose goal day is a company's "expected to decide by" day
(goal_wording.expected_by_day) keeps its place in the early-or-late figures, but its pages say what the day is.

Fails when such a row's decision page or event page says "before its {day} goal date", "its goal date, per the FDA
letter", "{day} PDUFA goal date", "The FDA goal date for this application was", or a bare "FDA goal date" key fact;
or when the decision-timing study lists such a row without naming it in "Where each goal date comes from".
A row the FDA's own words give a goal for (_d.goal_named_by_fda) is exempt.
Plant: PLANT_EXPECTED_BY_DECIDED=1 puts "1 day before its October 9, 2026 goal date" back on /pdufa/RHHBY-tecentriq.

    python tests/test_expected_by_decided.py
"""
import html
import io
import json
import os
import re
import sys
import glob

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import goal_wording as GW  # noqa: E402

SITE = os.path.join(HERE, "pdufa_site_src")
EVENT_PAGES = sorted(glob.glob(os.path.join(SITE, "pdufa", "*", "index.html")))


def read(p):
    return io.open(p, encoding="utf-8").read() if os.path.exists(p) else ""


def main():
    src = read(os.path.join(SITE, "api", "v1", "dataset.mjs"))
    rows = json.loads(src[src.index("["):src.rindex("]") + 1])
    fails, n = [], 0
    study = html.unescape(read(os.path.join(SITE, "research", "fda-decision-timing", "index.html")))
    gsec = re.search(r"Where each goal date comes from</h2>(.*?)</div>", study, re.S)
    gsec = gsec.group(1) if gsec else ""
    for r in rows:
        if str(r.get("st")) != "Decided":
            continue
        x = GW.expected_by_day(r)
        if not x:
            continue
        n += 1
        day = GW.long_day(x["day"])
        tk = str(r.get("t") or "").upper()
        dpage = os.path.join(SITE, str(r.get("url") or "").strip("/"), "index.html")
        slug = (r.get("_d") or {}).get("event_slug")
        pages = [dpage] + ([os.path.join(SITE, "pdufa", slug, "index.html")] if slug else [])
        # the event page a decided row's banner lives on: any /pdufa page whose banner links this decision page
        dhref = f'href="/fda-decision/{tk}-{str(r.get("dcd"))[:10]}"'
        for ep in EVENT_PAGES:
            ban = re.search(r"<!--DECBAN:BEGIN-->(.*?)<!--DECBAN:END-->", read(ep), re.S)
            if ban and dhref in ban.group(1) and ep not in pages:
                pages.append(ep)
        for p in pages:
            doc = html.unescape(read(p))
            if os.environ.get("PLANT_EXPECTED_BY_DECIDED") == "1" and p.endswith("RHHBY-tecentriq/index.html"):
                doc += " 1 day before its October 9, 2026 goal date."
            if not doc:
                continue
            for bad in (f"before its {day} goal date", f"after its {day} goal date", f"{day} PDUFA goal date",
                        "its goal date, per the FDA letter", "The FDA goal date for this application was",
                        "<span>FDA goal date</span>", f"The goal date was {day}", f"as the goal date, so"):
                if bad in doc:
                    fails.append(f"/{os.path.relpath(os.path.dirname(p), SITE)}: says {bad!r} for {x['who']}'s expected-by day")
        if study and f'href="/fda-decision/{tk}-{str(r.get("dcd"))[:10]}"' in study and f"/fda-decision/{tk}-{str(r.get('dcd'))[:10]}" not in gsec:
            fails.append(f"/research/fda-decision-timing: lists {tk}-{r.get('dcd')} but its goal-date note does not name it")
    if fails:
        print("FAIL test_expected_by_decided:\n  " + "\n  ".join(fails))
        sys.exit(1)
    print(f"OK test_expected_by_decided: {n} decided row(s) name the company's expected-by day; none calls it the goal date")


if __name__ == "__main__":
    main()
