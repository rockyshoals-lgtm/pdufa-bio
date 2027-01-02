# -*- coding: utf-8 -*-
"""timing_versions.py -- every size a decision-timing count has had, with the day it was first published.

2027-01-01. Other sites quote our yearly count, and most quote an earlier size of it: "30 decisions, 19 early" in
October 2026, "48 decisions, 34 early" on December 21, "52 decisions, 38 early" on December 31. Each was right on its
day. This keeps the sizes in one public file (research/fda-decision-timing/versions.json) and prints them as a table,
so a reader who meets an older figure can see which day it belongs to and what the count is now.

The dates for sizes 32 to 52 are the Eastern dates of the commits that first carried each download
(fda-decision-timing-2026-vNN.csv) on main; the eight before them (September 19 to October 8, 2026) were read off the
page itself in each commit that changed it. From here on, record() adds a size the first time a build counts it.
A size whose split changes (a row corrected) gets a new entry; an entry is never edited or removed.
"""
import html
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, "pdufa_site_src", "research", "fda-decision-timing", "versions.json")
MON = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
       "November", "December"]


def load():
    if not os.path.exists(PATH):
        return {}
    return json.load(io.open(PATH, encoding="utf-8")).get("years") or {}


def record(year, n, early, on, late, day, write=True):
    """Every entry for `year`, oldest first, adding this build's count when it is not the last one recorded."""
    years = load()
    rows = list(years.get(str(year)) or [])
    now = {"date": day, "n": n, "early": early, "on": on, "late": late}
    if n and (not rows or any(rows[-1][k] != now[k] for k in ("n", "early", "on", "late"))):
        rows.append(now)
        years[str(year)] = rows
        if write:
            os.makedirs(os.path.dirname(PATH), exist_ok=True)
            io.open(PATH, "w", encoding="utf-8", newline="\n").write(json.dumps(
                {"what": "Each size of pdufa.bio's yearly count of FDA decisions against the PDUFA goal date, with the "
                         "Eastern date it was first published. early, on and late add up to n.",
                 "page": "https://www.pdufa.bio/research/fda-decision-timing",
                 "years": dict(sorted(years.items()))}, indent=1) + "\n")
    return rows


def long_date(iso):
    return f"{MON[int(iso[5:7]) - 1]} {int(iso[8:10])}, {iso[:4]}"


def table(rows, year, csv_pattern, site):
    """The versions as a table, newest first; a size links its download where that file exists."""
    if len(rows) < 2:
        return ""
    out = []
    for i, r in enumerate(reversed(rows)):
        href = csv_pattern.format(y=year, n=r["n"])
        has = os.path.exists(os.path.join(site, *href.strip("/").split("/")))
        dl = f'<a href="{html.escape(href)}">v{r["n"]}</a>' if has else ""
        out.append(f'<tr><td>{long_date(r["date"])}{" (current)" if i == 0 else ""}</td><td>{r["n"]}</td>'
                   f'<td>{r["early"]}</td><td>{r["on"]}</td><td>{r["late"]}</td><td>{dl}</td></tr>')
    return (f'<h2 id="versions">If you have seen a different {year} figure</h2><p class="note">The count grows as decisions are added, and '
            f'it has gone down when a date was corrected to the FDA\'s own record or one application was listed twice. '
            f'Each line is one size of it and the day it was first published here; the top line is the current one.</p>'
            f'<table data-timing="versions" style="border-collapse:collapse;width:100%;font-size:13.5px"><tr>'
            f'<th style="text-align:left">First published</th><th style="text-align:left">Decisions</th>'
            f'<th style="text-align:left">Before the goal date</th><th style="text-align:left">On it</th>'
            f'<th style="text-align:left">After it</th><th style="text-align:left">Rows</th></tr>'
            + "".join(out) + '</table>')
