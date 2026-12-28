# -*- coding: utf-8 -*-
"""inject_goal_date_facts.py -- two sourced lines near the goal date on open /pdufa event pages (2026-12-28, OMW).

1. Weekend and holiday goal dates. When an open PDUFA goal date known to the day falls on a Saturday, a Sunday or a
   US federal holiday, the page says so in one calendar-fact line and names the last federal business day before it,
   for example "January 10, 2027 is a Sunday. The last federal business day before it is Friday, January 8, 2027."
   Holidays come from _federal_holidays.json, read from OPM's federal holiday page (the observed dates OPM lists).
   No claim is made about when the FDA will act. Below it, one line of past counts from this site's own decision
   timing study (build_decision_timing_since_2024.py, the same rows and the same weekend and holiday flag that page
   uses): how many past weekend or holiday goal dates saw the FDA act before, on and after the goal date. It is shown
   only when the study has at least MIN_PAST such goal dates, and it is worded as past counts, not a forecast.

2. Pivotal trial result. For rows listed in _pivotal_results.json, one line "Pivotal trial: <trial>" with the
   company's own result words in quotation marks, the source link and the release date. Nothing is computed or
   interpreted: the quote is copied from the stored record, which holds the words as read from the source.

Both lines sit in one marker block <!--GDF:B--> ... <!--GDF:E-->, just after the date's source line (<!--SRC:END-->),
else before Copy as Markdown or Key facts. Pages whose event is no longer open lose the block. Idempotent. The page
schema is left alone: schema.org's Event type has no property for a prior business day.

The rebuild runs it after inject_copy_markdown.py / build_pdufa_ics.py, in both of their passes.
tests/test_weekend_goal_dates.py and tests/test_pivotal_results.py recompute both lines.

    python inject_goal_date_facts.py [--dry-run]
"""
import datetime as dt
import glob
import html
import io
import json
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # noqa: BLE001
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
sys.path.insert(0, HERE)
import build_upcoming_csv as U  # noqa: E402

HOLIDAYS = os.path.join(HERE, "_federal_holidays.json")
PIVOTAL = os.path.join(HERE, "_pivotal_results.json")
B, E = "<!--GDF:B-->", "<!--GDF:E-->"
STRIP = re.compile(re.escape(B) + ".*?" + re.escape(E), re.S)
MONTHS = U.MONTHS
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
STUDY = "/research/fda-decision-timing/since-2024"
MIN_PAST = 10


def load_holidays():
    d = json.load(io.open(HOLIDAYS, encoding="utf-8"))
    return {dt.date.fromisoformat(h["date"]): h["name"] for h in d["holidays"]}, set(d["years"]), d


def long_day(d):
    return f"{MONTHS[d.month - 1]} {d.day}, {d.year}"


def prior_business_day(d, hol):
    p = d - dt.timedelta(days=1)
    while p.weekday() >= 5 or p in hol:
        p -= dt.timedelta(days=1)
    return p


def weekend_fact(day, today, hol, years):
    """(sentence, prior business day) for a weekend or holiday goal date, else None. None too when the holiday file
    does not cover the years involved (the guard test fails on that)."""
    d = dt.date.fromisoformat(day)
    name = hol.get(d)
    if d.weekday() < 5 and not name:
        return None
    p = prior_business_day(d, hol)
    if d.year not in years or p.year not in years:
        return None
    past = d < today
    verb = "was" if past else "is"
    if d.weekday() >= 5:
        what = f"a {DAYS[d.weekday()]}"
    else:
        what = f"{name}, a US federal holiday"
    s = (f"{long_day(d)} {verb} {what}. The last federal business day before it {verb} "
         f"{DAYS[p.weekday()]}, {long_day(p)}.")
    return s, p


def past_counts():
    """(n, early, on, late) for past goal dates on a weekend or federal holiday, from the decision timing study."""
    import build_decision_timing_since_2024 as T
    _doc, r45, _dropped = T.load_2024_2025()
    rows = r45 + T.load_2026()
    wk = [x for x in rows if T.goal_flag(x["goal"])]
    b = [T.bucket(x["delta"]) for x in wk]
    return len(wk), b.count("early"), b.count("on"), b.count("late")


def past_line(c):
    n, e, o, l = c
    if n < MIN_PAST:
        return ""
    return (f'Past counts, not a forecast: of the {n} FDA actions in this site&rsquo;s '
            f'<a href="{STUDY}">decision timing study</a> (2024 to date) whose goal date fell on a Saturday, Sunday '
            f'or US federal holiday, the FDA acted before the goal date in {e}, on it in {o} and after it in {l}.')


def load_pivotal():
    if not os.path.exists(PIVOTAL):
        return {}
    d = json.load(io.open(PIVOTAL, encoding="utf-8"))
    return {r["row_id"]: r for r in d.get("rows") or []}


def pivotal_line(r):
    qs = " and ".join(f"&ldquo;{html.escape(q, quote=False)}&rdquo;" for q in r["quotes"])
    d = dt.date.fromisoformat(r["date"])
    return (f'<b>Pivotal trial:</b> {html.escape(r["trial"], quote=False)}. {html.escape(r["company"], quote=False)}, '
            f'{long_day(d)}: {qs} <a href="{html.escape(r["url"])}" rel="noopener">Source</a>.')


def open_rows(today):
    """{page file: (record, dataset row)} for open PDUFA events, the first (earliest) open event on each page."""
    rows = U.load_rows()
    by_url = {}
    for r in rows:
        if r.get("type") == "PDUFA" and str(r.get("st") or "").strip().lower() in U.OPEN:
            by_url.setdefault(str(r.get("url") or ""), []).append(r)
    out = {}
    for x in U.records(rows, today):
        if x["event"] != "PDUFA goal date":
            continue
        p = x["pdufa_bio_page"].replace(U.BASE, "")
        if not p.startswith("/pdufa/") or ".." in p:
            continue
        f = os.path.join(SITE, p.strip("/"), "index.html")
        if not os.path.exists(f) or f in out:
            continue
        cand = [r for r in by_url.get(p, []) if str(r.get("d") or "")[:10] == (x["date"] or str(r.get("d") or "")[:10])]
        out[f] = (x, cand[0] if cand else None)
    return out


def lines_for(x, row, today, hol, years, past, piv):
    """The block's lines for one page: (weekend sentence or "", past line or "", pivotal line or "")."""
    wk = pl = pv = ""
    if x["date"] and x["date_precision"] == "day":
        f = weekend_fact(x["date"], today, hol, years)
        if f:
            wk, pl = f[0], past
    if row is not None and row.get("id") in piv:
        pv = pivotal_line(piv[row["id"]])
    return wk, pl, pv


def block(wk, pl, pv):
    if not (wk or pv):
        return ""
    ps = []
    if wk:
        ps.append(f'<p data-gdf="weekend" style="margin:0 0 4px">{html.escape(wk, quote=False)} '
                  f'<span style="color:var(--mut2)">(Federal holidays as listed by '
                  f'<a href="https://www.opm.gov/policy-data-oversight/pay-leave/federal-holidays/" rel="noopener">OPM</a>.)</span></p>')
        if pl:
            ps.append(f'<p data-gdf="past" style="margin:0 0 4px;color:var(--mut2)">{pl}</p>')
    if pv:
        ps.append(f'<p data-gdf="pivotal" style="margin:0 0 4px">{pv}</p>')
    return f'{B}<div class="note gdf" style="margin:8px 0;font-size:13.5px;line-height:1.6">{"".join(ps)}</div>{E}'


def place(base, blk):
    for anchor, after in (("<!--SRC:END-->", True), ("<!--MDCOPY:B-->", False), ("<h2>Key facts</h2>", False)):
        i = base.find(anchor)
        if i >= 0:
            j = i + len(anchor) if after else i
            return base[:j] + blk + base[j:]
    return None


def want_blocks(today=None):
    today = today or U.eastern_today()
    hol, years, _ = load_holidays()
    piv = load_pivotal()
    past = past_line(past_counts())
    out = {}
    for f, (x, row) in open_rows(today).items():
        out[f] = lines_for(x, row, today, hol, years, past, piv)
    return out


def main(dry=False):
    want = want_blocks()
    changed = placed = wkn = pvn = 0
    for f in sorted(glob.glob(os.path.join(SITE, "pdufa", "*", "index.html"))):
        doc = io.open(f, encoding="utf-8", errors="replace").read()
        if B not in doc and f not in want:
            continue
        base = STRIP.sub("", doc)
        new = base
        blk = block(*want[f]) if f in want else ""
        if blk:
            put = place(base, blk)
            if put is not None:
                new = put
                placed += 1
                wkn += bool(want[f][0])
                pvn += bool(want[f][2])
        if new != doc:
            changed += 1
            if not dry:
                io.open(f, "w", encoding="utf-8", newline="").write(new)
    print(f"Goal-date facts: {placed} open event page(s) carry the block ({wkn} weekend or holiday line(s), "
          f"{pvn} pivotal line(s)); {changed} file(s) changed" + (" (dry run)" if dry else ""))
    return placed


if __name__ == "__main__":
    main("--dry-run" in sys.argv)
