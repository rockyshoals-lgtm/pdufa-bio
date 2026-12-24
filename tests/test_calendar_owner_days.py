# -*- coding: utf-8 -*-
"""CI guard: a decided row's own days are never "owned elsewhere" on the calendar (2026-12-24).

    python tests/test_calendar_owner_days.py

A decision page sits on the first US trading day on the news, which need not be the FDA's action day. The /calendar
entry of a row whose goal was a month or a quarter is listed under the FDA's action day. mark_calendar_decided.py's
one-decision-one-row rule (_owned_elsewhere) compared the entry's day with the goal date and the page's day only, so
AstraZeneca's Ultomiris row (FDA action October 21, 2026; page AZN-2026-10-22; goal December 2026) was returned to
pending on every run and test_calendar_rows_backed blocked the build (run 51525548630). PR 857 taught the rule the
FDA's action day; this guard holds it there, so the next page move is caught here and not by a blocked rebuild.

Checked:
  1. Unit, on planted values: the goal date, the page's day and the FDA action day are the owner's; an unrelated
     day is not. With the action day forgotten (the rule before PR 857) the action day is refused: the planted case.
  2. Data: for every decided PDUFA row whose url is a decision page, its goal date, its decision day and its FDA
     action day are each accepted for that page.
Facts only; not investment advice.
"""
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import mark_calendar_decided as m  # noqa: E402

ISO = re.compile(r"\d{4}-\d{2}-\d{2}")


def main():
    fails = []
    real_o, real_a = m.OWNERS, m.ACTION_DAYS
    try:
        key = ("ZZZZ", "2026-10-22")                    # page day Oct 22, goal Dec 31, FDA action Oct 21
        m.OWNERS, m.ACTION_DAYS = {key: "2026-12-31"}, {key: "2026-10-21"}
        for label, day in (("goal date", "2026-12-31"), ("page day", "2026-10-22"), ("FDA action day", "2026-10-21")):
            if m._owned_elsewhere("ZZZZ", "2026-10-22", day):
                fails.append(f"unit: the {label} is refused for the row that owns the page")
        if not m._owned_elsewhere("ZZZZ", "2026-10-22", "2026-11-05"):
            fails.append("unit: an unrelated day is accepted for a page another row owns")
        m.ACTION_DAYS = {}                              # the rule before PR 857
        if not m._owned_elsewhere("ZZZZ", "2026-10-22", "2026-10-21"):
            fails.append("unit: with the action day forgotten the row was still accepted (this guard cannot fail)")
    finally:
        m.OWNERS, m.ACTION_DAYS = real_o, real_a

    src = io.open(os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs"), encoding="utf-8",
                  errors="replace").read()
    rows = json.loads(src[src.index("["):src.rindex("]") + 1])
    n = 0
    for r in rows:
        mm = re.match(r"^/fda-decision/(.+)-(\d{4}-\d{2}-\d{2})$", str(r.get("url") or ""))
        if r.get("type") != "PDUFA" or not mm:
            continue
        tk, page_day = mm.group(1).upper(), mm.group(2)
        for label, day in (("goal date", r.get("d")), ("decision day", r.get("dcd")),
                           ("FDA action day", (r.get("_d") or {}).get("fda_action_date"))):
            day = str(day or "")[:10]
            if not ISO.fullmatch(day):
                continue
            n += 1
            if m._owned_elsewhere(tk, page_day, day):
                fails.append(f"{r.get('id')}: its {label} {day} is refused for its own page {tk}-{page_day}")
    if fails:
        print("FAIL -- " + "; ".join(fails[:12]))
        return 1
    print(f"OK -- {n} day(s) of decided rows are each accepted for the row's own decision page; an unrelated day "
          "is refused, and so is the action day once it is forgotten.")
    return 0


if __name__ == "__main__":
    sys.exit(main())