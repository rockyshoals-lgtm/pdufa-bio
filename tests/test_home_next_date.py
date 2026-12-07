# -*- coding: utf-8 -*-
"""CI guard: the homepage search snippet names the next PDUFA date, read from /calendar's own rows, and stays whole.

WHY (2026-12-04): Bing, 3 months to Dec 2: "pdufa" 3.1K impressions at 0.62% CTR and the homepage 8.5K impressions
at 1.04%, both near position 6. The description listed counts a searcher cannot act on. build_hub_lede.hub_snippets
now opens it with the next goal date ("Next PDUFA date: Imsidolimab (ANAB/VNDA), Dec 12, 2026."), taken from the
earliest pending, day-dated, non-estimate row on /calendar, and the title names next year too once its goal dates are
published (from October). Checks:

  1. next_goal_clause on planted calendars: skips decided, estimate, past and undated rows; "and N more" for a shared
     day; strips the parenthetical code name; None when nothing is ahead;
  2. the built homepage: a "Next PDUFA date" clause names a drug and day that a pending row on the built /calendar
     carries, the description fits fix_meta_lengths.DESC_MAX (so the later trim never cuts it), and the og: and
     twitter: mirrors say the same.

  3. the /calendar title year comes from its own rows (one year, or "2026-2027" when the grid spans two), so it
     cannot keep a literal 2026 once the grid shows 2027 months; the built /calendar title names its rows' year(s).

Plants (must FAIL): PLANT=wrong (a clause naming a drug no calendar row carries); PLANT=long (a 190-character
description); PLANT=longtitle (a 73-character title; Bing flags titles over 70).

    python tests/test_home_next_date.py
"""
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import build_hub_lede as h  # noqa: E402
import fix_meta_lengths as fm  # noqa: E402

HOME = os.path.join(HERE, "pdufa_site_src", "index.html")
CAL = os.path.join(HERE, "pdufa_site_src", "calendar", "index.html")


def _row(text):
    return f'<a class="row" href="/x">{text}</a>'


def _clause_for(rows, today="2026-12-04"):
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, "calendar"))
    with open(os.path.join(d, "calendar", "index.html"), "w", encoding="utf-8") as f:
        f.write("<html>" + "".join(_row(t) for t in rows) + "</html>")
    site, et = h.SITE, h._eastern_today
    try:
        import datetime as dt
        h.SITE = d
        h._eastern_today = lambda: dt.date.fromisoformat(today)
        return h.next_goal_clause()
    finally:
        h.SITE, h._eastern_today = site, et


def test_next_goal_clause():
    cases = [
        (["ANAB / VNDA · 2026-12-12 Imsidolimab (ANB019): Generalized pustular psoriasis",
          "CORT · 2026-12-17 Relacorilant: Cushing's syndrome"],
         "Next PDUFA date: Imsidolimab (ANAB/VNDA), Dec 12, 2026."),
        (["COGT · 2026-11-24 Bezuclastinib: GIST · Approved",        # decided
          "ABBV · Q4 2026 (est.) Tavapadon: Parkinson's",               # estimate, no day
          "XYZ · 2026-12-01 Oldrug: something",                          # past, no outcome
          "PRAX · 2026-12-27 Relutrigine: SCN2A epilepsy",
          "VTRS · 2026-12-27 MR-107A-02 (fast-acting meloxicam): pain"],
         "Next PDUFA date: Relutrigine (PRAX) and 1 more, Dec 27, 2026."),
        (["COGT · 2026-11-24 Bezuclastinib: GIST · Approved"], None),
    ]
    bad = []
    for rows, want in cases:
        got = _clause_for(rows)
        if got != want:
            bad.append(f"next_goal_clause({rows[0][:30]}...) = {got!r}, expected {want!r}")
    assert not bad, "\n".join(bad)


def _meta(doc, key):
    m = re.search(r'<meta ' + key + r' content="([^"]*)"', doc)
    return m.group(1) if m else None


def test_built_homepage():
    import html as _html
    doc = open(HOME, encoding="utf-8", errors="replace").read()
    desc = _html.unescape(_meta(doc, 'name="description"') or "")
    plant = os.environ.get("PLANT")
    if plant == "wrong":
        desc = "Next PDUFA date: Notadrug (ZZZZ), Dec 12, 2026. Upcoming goal dates."
    if plant == "long":
        desc = "Next PDUFA date: Imsidolimab (ANAB/VNDA), Dec 12, 2026. " + "x" * 140
    bad = []
    title = _html.unescape((re.search(r"<title>([^<]*)</title>", doc) or [None, ""])[1])
    if plant == "longtitle":
        title = "PDUFA Dates 2026-2027: FDA Decision Calendar and CRL Database | pdufa.bio"
    if len(title) > 70:   # 2026-12-06: Bing URL Inspection flags "Title too long" over 70 characters
        bad.append(f"homepage title is {len(title)} characters, over Bing's 70: {title!r}")
    if len(desc) > fm.DESC_MAX:
        bad.append(f"homepage description is {len(desc)} characters, over fix_meta_lengths.DESC_MAX {fm.DESC_MAX}")
    m = re.match(r"Next PDUFA date: (.+?) \(([^)]+)\)(?: and \d+ more)?, ([A-Z][a-z]{2}) (\d{1,2}), (\d{4})\.", desc)
    if desc.startswith("Next PDUFA date") and not m:
        bad.append(f"homepage description opens with an unreadable next-date clause: {desc[:80]!r}")
    if m:
        drug, tk, mon, day, yr = m.groups()
        iso = f"{yr}-{h.ABBR[mon.lower()]:02d}-{int(day):02d}"
        cal = open(CAL, encoding="utf-8", errors="replace").read()
        rows = h.parse(re.sub(re.escape(h.B) + ".*?" + re.escape(h.E), "", cal, flags=re.S))
        hit = [r for r in rows if r["iso"] == iso and not (r["approved"] or r["crl"] or r["est"])
               and r["text"].startswith(tk.split("/")[0]) and drug in r["text"]]
        if not hit:
            bad.append(f"homepage names {drug} ({tk}) on {iso}, but no pending row on /calendar carries it")
    if not plant:
        for k in ('property="og:description"', 'name="twitter:description"'):
            v = _meta(doc, k)
            if v is not None and _html.unescape(v) != desc:
                bad.append(f"{k} differs from the description")
    assert not bad, "\n".join(bad)


def test_calendar_title_year():
    R = lambda y, m: {"date": (y, m), "approved": False, "crl": False}  # noqa: E731
    bad = []
    for rows, want in (([R(2026, 6), R(2026, 12)], "FDA Calendar 2026:"),
                       ([R(2027, 1), R(2027, 3)], "FDA Calendar 2027:"),
                       ([R(2026, 12), R(2027, 1)], "FDA Calendar 2026-2027:")):
        t = h.hub_snippets("calendar", rows, {})[0]
        if not t.startswith(want):
            bad.append(f"calendar title {t!r}, expected it to start {want!r}")
    cal = open(CAL, encoding="utf-8", errors="replace").read()
    rows = h.parse(re.sub(re.escape(h.B) + ".*?" + re.escape(h.E), "", cal, flags=re.S))
    yrs = sorted({r["date"][0] for r in rows if r["date"]})
    m = re.search(r"<title>FDA Calendar ([\d-]+):", cal)
    if yrs and m:
        want = str(yrs[0]) if len(yrs) == 1 else f"{yrs[0]}-{yrs[-1]}"
        if m.group(1) != want:
            bad.append(f"built /calendar title says {m.group(1)}, its rows cover {want}")
    assert not bad, "\n".join(bad)


if __name__ == "__main__":
    fails = 0
    for t in (test_next_goal_clause, test_built_homepage, test_calendar_title_year):
        try:
            t()
            print(f"PASS {t.__name__}")
        except AssertionError as e:
            fails += 1
            print(f"FAIL {t.__name__}\n{e}")
    sys.exit(1 if fails else 0)
