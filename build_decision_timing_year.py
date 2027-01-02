# -*- coding: utf-8 -*-
"""build_decision_timing_year.py -- the running count: this year's FDA decisions, early, on the goal date or late.

2027-01-01 (David: "update daily the decisions that happened early, how many"). /research/fda-decision-timing counts
2026, a finished year whose numbers other sites quote, so it stays 2026. Each year from 2027 on gets its own page,
/research/fda-decision-timing/<year>, rebuilt from the dataset on every rebuild with nothing typed in.

WHAT IS COUNTED. The rows of build_early_decisions.collect(year), the rule behind the 2026 count: a PDUFA goal date
the sponsor stated to the day, a decision page with its primary source, and the year read from the day the FDA acted.
One thing is stricter here: the action day has to come from the FDA's own record (Drugs@FDA, an FDA approval letter or
notice, or the released Complete Response Letter). Until that record is posted the decision is listed as waiting. An
announcement day is never used as an action day.

WHAT A SMALL COUNT MAY SAY. Zero is printed as zero. Counts only, no percentage and no median, below MIN_SHARE
decisions: two early decisions out of two is not "100%".

Also listed, so the count cannot mislead by what it leaves out: decisions waiting for the FDA's record, decisions that
cannot be measured because no day-exact goal date was published, goal dates that have passed with no decision on
record here, goal dates in the year that the FDA decided in an earlier year, and the next goal dates.

    python build_decision_timing_year.py            the page for each year since 2027, its CSV, the /research card
    python build_decision_timing_year.py --links    the one-line running count on the decision pages (runs late, after
                                                    the steps that rewrite those pages)
tests/test_decision_timing_year.py recounts every figure from the dataset with its own code.
Facts only: counts of past decisions, no forecast for any pending application, not investment advice.
"""
import csv
import datetime as dt
import glob
import html
import io
import json
import os
import re
import shutil
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
sys.path.insert(0, HERE)
from build_early_decisions import act_day, collect  # noqa: E402  -- the counting rule has one owner
from cite_box import cite_box, long_date  # noqa: E402
from copyright_year import COPYRIGHT_YEAR  # noqa: E402
from site_dates import eastern_today  # noqa: E402
from site_windows import is_closed, is_day  # noqa: E402
from timing_versions import record, table  # noqa: E402

FIRST_YEAR = 2027
MIN_SHARE = 20          # below this many decisions: counts only
NEXT_ROWS = 8
BASE = "https://www.pdufa.bio"
HUB = "/research/fda-decision-timing"
FDA = re.compile(r"^https://(www\.)?(fda\.gov|accessdata\.fda\.gov|download\.open\.fda\.gov)/")
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]
# the FDA's own words on a margin where the company gave no goal day, each read at the record the row links
FDA_SAYS = {"https://www.fda.gov/drugs/resources-information-approved-drugs/fda-grants-accelerated-approval-dostarlimab-"
            "locally-advanced-rectal-cancer": "4 months ahead of the FDA goal date"}
CARD_B, CARD_E = "<!--TIMINGRUN-CARD:BEGIN-->", "<!--TIMINGRUN-CARD:END-->"
RUN_B, RUN_E = "<!--TIMINGRUN:BEGIN-->", "<!--TIMINGRUN:END-->"
CSV_HEAD = ["ticker", "drug", "outcome", "goal_date", "fda_action_date", "announcement_date", "margin_days", "timing",
            "goal_source", "goal_source_url", "fda_record", "fda_record_url", "announcement_source_url",
            "decision_page", "license"]


def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def days(n):
    return f"{n} day" if n == 1 else f"{n} days"


def plural(n, one, many):
    return f"{n} {one if n == 1 else many}"


def load_rows():
    src = io.open(os.path.join(SITE, "api", "v1", "dataset.mjs"), encoding="utf-8", errors="replace").read()
    return [r for r in json.loads(src[src.index("["):src.rindex("]") + 1]) if r.get("type") == "PDUFA"]


def drug(name):
    """The row's drug name without its trial tag: 'Aficamten - (MAPLE-HCM)' -> 'Aficamten'."""
    return re.sub(r"\s+-\s+\([^)]*\)\s*$", "", str(name or "")).strip()


def url_of(r):
    u = str(r.get("url") or "")
    return u if u.startswith("/") and os.path.exists(os.path.join(SITE, *u.strip("/").split("/"), "index.html")) else ""


def data(year, today):
    """Everything the page states, from the dataset. `today` is the Eastern ISO date of the build."""
    rows = load_rows()
    by = {f"{str(r.get('t') or '').upper()}-{str(r.get('dcd') or '')[:10]}": r for r in rows if r.get("dcd")}
    counted, held = [], set()
    for x in collect(year):
        if FDA.match(x.get("fda_url") or ""):
            counted.append(dict(x, row=by.get(x["slug"]) or {}))
        else:
            held.add(x["slug"])
    counted.sort(key=lambda x: (x["actual"], x["ticker"]))
    known = {t + "-" + x["slug"][-10:] for x in counted for t in x["ticker"].split("/")}
    waiting, unmeasured = [], []
    for r in rows:
        if str(r.get("st") or "").lower() != "decided" or not act_day(r).startswith(str(year)):
            continue
        slug = f"{str(r.get('t') or '').upper()}-{str(r.get('dcd') or '')[:10]}"
        if slug in known:
            continue
        d = r.get("_d") or {}
        item = {"t": str(r.get("t") or "").upper(), "drug": drug(r.get("name")), "day": str(r.get("dcd") or "")[:10],
                "oc": str(r.get("oc") or ""), "url": url_of(r), "goal": str(r.get("d") or "")}
        if not is_day(r) or d.get("goal_unsourced"):
            unmeasured.append(item)
        else:                                   # a day-exact goal date, and no FDA record of the action day yet
            waiting.append(item)
    open_ = [r for r in rows if not is_closed(r) and is_day(r) and re.match(r"^\d{4}-\d{2}-\d{2}$", str(r.get("d")))]
    passed = sorted((r for r in open_ if str(r["d"]) < today), key=lambda r: (r["d"], r["t"]))
    ahead = sorted((r for r in open_ if str(r["d"]) >= today), key=lambda r: (r["d"], r["t"]))
    before = []      # goal date in `year`, FDA action in an earlier year: listed on its own, never in this year's count
    for r in rows:
        d = r.get("_d") or {}
        if (str(r.get("st") or "").lower() == "decided" and re.match(rf"^{year}-\d{{2}}-\d{{2}}$", str(r.get("d") or ""))
                and act_day(r) < f"{year}-01-01" and not d.get("goal_unsourced")
                and FDA.match(d.get("fda_action_source_url") or "")):
            g, x = str(r["d"]), act_day(r)
            page = f"/fda-decision/{str(r['t']).upper()}-{str(r.get('dcd') or '')[:10]}"
            exact = is_day(r)                    # "February 2027" is a goal month: shown as stated, no days early
            before.append({"t": str(r["t"]).upper(), "drug": drug(r.get("name")), "goal": g, "day": x,
                           "url": page if os.path.exists(os.path.join(SITE, *page.strip("/").split("/"), "index.html")) else url_of(r),
                           "oc": {"crl": "Complete Response Letter"}.get(str(r.get("oc") or "").lower(), str(r.get("oc") or "")),
                           "stated": long_date(g) if exact else MONTHS[int(g[5:7]) - 1] + f" {year}" if r.get("dp") == "month"
                           else f"Q{(int(g[5:7]) + 2) // 3} {year}" if r.get("dp") == "quarter" else str(year),
                           "goal_url": d.get("source_url") or "", "fda_url": d["fda_action_source_url"],
                           "fda_record": d.get("fda_action_record") or "FDA record",
                           "early": (dt.date.fromisoformat(g) - dt.date.fromisoformat(x)).days if exact else None})
    before.sort(key=lambda b: (b["goal"], b["t"]))
    return {"counted": counted, "waiting": waiting, "unmeasured": unmeasured, "passed": passed, "ahead": ahead,
            "before": before, "n": len(counted), "early": sum(1 for x in counted if x["delta"] < 0),
            "on": sum(1 for x in counted if x["delta"] == 0), "late": sum(1 for x in counted if x["delta"] > 0)}


def split_words(D):
    """'3 came before the PDUFA goal date, 1 on it and 0 after it' -- the one wording every surface uses."""
    return (f'{D["early"]} came before the PDUFA goal date, {D["on"]} on it and {D["late"]} after it')


def wait_words(D):
    w = len(D["waiting"])
    return (f" {plural(w, 'more decision has', 'more decisions have')} been announced and "
            f"{'waits' if w == 1 else 'wait'} for the FDA's own record of the day it acted." if w else "")


def headline(D, year, today):
    """The sentence a writer can lift, with its date. Plain text."""
    day = long_date(today)
    if not D["n"]:
        return (f"As of {day}, no {year} FDA decision has been counted yet: 0 early, 0 on the goal date, 0 late. The "
                f"count opens with the first FDA action of {year} that has both a published goal date and an FDA "
                f"record of the day it acted.") + wait_words(D)
    s = (f"As of {day}, {plural(D['n'], 'FDA decision', 'FDA decisions')} made in {year} "
         f"{'has' if D['n'] == 1 else 'have'} been counted against {'its' if D['n'] == 1 else 'their'} goal "
         f"{'date' if D['n'] == 1 else 'dates'}: {split_words(D)}.")
    e = [x for x in D["counted"] if x["delta"] < 0]
    if e:
        m = min(e, key=lambda x: x["delta"])
        s += (f" The widest early margin is {days(-m['delta'])}: {drug(m['drug'])} ({m['ticker']}).")
    if D["n"] >= MIN_SHARE:
        s += (f" That is {100 * D['early'] / D['n']:.0f}% before the date, {100 * D['on'] / D['n']:.0f}% on it and "
              f"{100 * D['late'] / D['n']:.0f}% after it.")
    return s + wait_words(D)


def short(name):
    """The name a sentence can carry: 'ANKTIVA (N-803) + BCG - papillary-only ...' -> 'ANKTIVA'."""
    return re.split(r"\s+(?:\(|\+|-\s|IV\b)", name)[0]


def decided_words(D, year):
    """The sentence a writer can lift about goal dates in `year` that the FDA met in an earlier one. Plain text."""
    b, n = D["before"], len(D["before"])
    num = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine"}.get(n, str(n))
    bits = [f'{short(x["drug"])} ({x["t"]}, goal date {x["stated"]}, FDA acted {long_date(x["day"])}'
            + (f', {days(x["early"])} early)' if x["early"] else ")") for x in b]
    lst = bits[0] if n == 1 else ", ".join(bits[:-1]) + " and " + bits[-1]
    same = ", all approvals" if n > 1 and all(x["oc"].lower() == "approved" for x in b) else ""
    return f"Of the {year} goal dates we track, the FDA had already decided {num} before {year} began{same}: {lst}."


def decided_section(D, year, day):
    """The table of those decisions, and its own small CSV at one address."""
    b = D["before"]
    if not b:
        return ""
    name = f"{year}-goal-dates-already-decided.csv"
    with io.open(os.path.join(SITE, *HUB.strip("/").split("/"), name), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["ticker", "drug", "outcome", "goal_date_as_stated", "fda_action_date", "days_early", "goal_source_url",
                    "fda_record", "fda_record_url", "decision_page", "license"])
        for x in b:
            w.writerow([x["t"], x["drug"], x["oc"], x["stated"], x["day"], "" if x["early"] is None else x["early"],
                        x["goal_url"], x["fda_record"], x["fda_url"], BASE + x["url"] if x["url"] else "",
                        "CC BY 4.0 https://pdufa.bio"])
    trs = "".join(
        f'<tr><td>{esc(x["stated"])}</td><td><b>{esc(x["t"])}</b> &middot; {linked(x["drug"], x["url"])}</td><td>{esc(x["oc"])}</td>'
        f'<td>{esc(long_date(x["day"]))}</td><td>{"<b>" + days(x["early"]) + "</b>" if x["early"] else "no goal day given" + (f"<br><span class='p'>FDA notice: &ldquo;{esc(FDA_SAYS[x['fda_url']])}&rdquo;</span>" if x["fda_url"] in FDA_SAYS else "")}</td>'
        f'<td class="s">' + (f'<a href="{esc(x["goal_url"])}" rel="nofollow noopener">goal date</a> &middot; ' if x["goal_url"] else "")
        + f'<a href="{esc(x["fda_url"])}" rel="nofollow noopener">{esc(x["fda_record"])}</a></td></tr>' for x in b)
    month = (" Where the company gave only a month or a quarter, it is shown as stated and no days-early figure is worked out."
             if any(x["early"] is None for x in b) else "")
    return (f'<h2 id="already-decided">{year} goal dates already decided</h2><p class="sub" data-run="before-line">As of {esc(day)}: '
            f'{esc(decided_words(D, year))}</p><p class="note">A calendar that still lists one of these as upcoming is out of date. A '
            f'decision belongs to the year the FDA acted, so none of them is in the {year} count above.{month}</p>'
            f'<div class="tw"><table data-run="before"><tr><th>Goal date</th><th>Decision</th><th>Outcome</th><th>FDA acted</th>'
            f'<th>Days early</th><th>Sources</th></tr>{trs}</table></div><p class="note"><a href="{HUB}/{name}" download>Download '
            f'these rows (CSV)</a></p>')


def prior_years(year):
    """[(year, n, early, on, late)] for the finished years, from the census download /since-2024 publishes."""
    p = os.path.join(SITE, *HUB.strip("/").split("/"), "since-2024", "pdufa-decision-timing-2024-present.csv")
    if not os.path.exists(p):
        return []
    agg = {}
    with io.open(p, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            y = int(r["fda_action_year"])
            if y < year:
                a = agg.setdefault(y, [0, 0, 0])
                d = int(r["days_from_goal"])
                a[0 if d < 0 else 1 if d == 0 else 2] += 1
    return [(y, sum(a), *a) for y, a in sorted(agg.items())]


def timing_word(delta):
    return "early" if delta < 0 else "on the goal date" if delta == 0 else "late"


CSS = ("*{box-sizing:border-box}body{margin:0;background:#02060d;color:#f2f6fc;font-family:-apple-system,"
       "BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;line-height:1.5}a{color:#6fb6ff;"
       "text-decoration:none}a:hover{text-decoration:underline}.wrap{max-width:920px;margin:0 auto;padding:22px 18px 60px}"
       ".top{display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid #1a3358;"
       "padding-bottom:12px}.brand{font-size:19px;font-weight:800;color:#f2f6fc}.brand b{color:#e3ba5e}"
       ".nav a{color:#a7bcd9;font-size:13px;margin-left:14px}h1{font-size:27px;line-height:1.18;margin:10px 0 6px}"
       "h2{font-size:18px;color:#e3ba5e;margin:28px 0 8px}.bc{font-size:12px;color:#94a9c9;margin:16px 0 4px}"
       ".bc a{color:#94a9c9}.sub{color:#cfe0f5;font-size:15.5px}.note{font-size:13px;color:#9db3d4;line-height:1.65}"
       "table{border-collapse:collapse;width:100%;font-size:13.5px;margin:6px 0}th,td{border-bottom:1px solid #1a3358;"
       "padding:7px 8px;text-align:left;vertical-align:top}th{color:#a7bcd9;font-weight:600}"
       ".p{color:#94a9c9;font-size:12px}.s{font-size:12px}.tw{overflow-x:auto}"
       ".tiles{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:14px 0}"
       ".tile{background:#0c1d38;border:1px solid #1e3a63;border-radius:12px;padding:12px 14px}"
       ".tile b{display:block;font-size:28px;line-height:1.1;color:#f2f6fc}.tile span{color:#a7bcd9;font-size:13px}"
       ".q{background:#0c1d38;border:1px solid #1e3a63;border-radius:12px;padding:13px 15px;margin:10px 0}"
       ".q div{color:#9db3d4;font-size:14px;margin-top:6px}footer{border-top:1px solid #1a3358;margin-top:34px;"
       "padding-top:16px;font-size:11.5px;color:#94a9c9;line-height:1.6}footer b{color:#a7bcd9}")


def linked(text, url):
    return f'<a href="{esc(url)}">{esc(text)}</a>' if url else esc(text)


def write_csv(D, year):
    """The rows behind the count: one stable address that always holds the newest rows, and one copy per size."""
    out = os.path.join(SITE, *HUB.strip("/").split("/"))
    alias = f"fda-decision-timing-{year}.csv"
    with io.open(os.path.join(out, alias), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(CSV_HEAD)
        for x in D["counted"]:
            d = x["row"].get("_d") or {}
            w.writerow([x["ticker"], x["drug"], x["outcome"], x["goal"], x["actual"], x["announced"] or x["actual"],
                        x["delta"], timing_word(x["delta"]), d.get("source") or "", d.get("source_url") or "",
                        x["fda_record"], x["fda_url"], d.get("announcement_url") or d.get("decision_source_url") or "",
                        f"{BASE}/fda-decision/{x['slug']}", "CC BY 4.0 https://pdufa.bio"])
    if D["n"]:
        shutil.copyfile(os.path.join(out, alias), os.path.join(out, f"fda-decision-timing-{year}-v{D['n']}.csv"))
    return f"{HUB}/{alias}"


def build(year, today):
    D = data(year, today)
    done = today[:4] > str(year)
    versions = record(year, D["n"], D["early"], D["on"], D["late"], today)
    csv_path = write_csv(D, year)
    path = f"{HUB}/{year}"
    day = long_date(today)
    lede = headline(D, year, today)

    tiles = "".join(f'<div class="tile" data-run="{k}"><b>{D[k]}</b><span>{lab}</span></div>' for k, lab in
                    (("early", "before the goal date"), ("on", "on the goal date"), ("late", "after the goal date")))
    small = (f'<p class="note">Counts only: no percentage is given until {MIN_SHARE} decisions are in, because a share '
             f'of a handful says nothing.</p>' if D["n"] < MIN_SHARE else "")

    # ---- the decisions ----
    if D["n"]:
        body = "".join(
            f'<tr data-slug="{esc(x["slug"])}"><td>{esc(long_date(x["actual"]))}'
            + (f'<br><span class="p">announced {esc(long_date(x["announced"]))}</span>' if x["announced"] else "")
            + f'</td><td><b>{esc(x["ticker"])}</b> &middot; '
              f'<a href="/fda-decision/{esc(x["slug"])}">{esc(drug(x["drug"]))}</a></td>'
              f'<td>{esc(x["outcome"])}</td><td>{esc(long_date(x["goal"]))}</td>'
              f'<td><b>{"on the day" if not x["delta"] else days(abs(x["delta"])) + (" early" if x["delta"] < 0 else " late")}</b></td>'
              f'<td class="s">' + (f'<a href="{esc((x["row"].get("_d") or {}).get("source_url"))}" rel="nofollow noopener">goal date</a> &middot; '
                                   if (x["row"].get("_d") or {}).get("source_url") else "")
            + f'<a href="{esc(x["fda_url"])}" rel="nofollow noopener">{esc(x["fda_record"] or "FDA record")}</a></td></tr>'
            for x in reversed(D["counted"]))
        rows = (f'<div class="tw"><table data-run="rows"><tr><th>FDA acted</th><th>Decision</th><th>Outcome</th>'
                f'<th>Goal date</th><th>Timing</th><th>Sources</th></tr>{body}</table></div>')
        mon = []
        for m in range(1, 13):
            k = [x for x in D["counted"] if x["actual"][5:7] == f"{m:02d}"]
            if k:
                mon.append(f'<tr><td>{MONTHS[m - 1]}</td><td>{len(k)}</td><td>{sum(1 for x in k if x["delta"] < 0)}</td>'
                           f'<td>{sum(1 for x in k if x["delta"] == 0)}</td><td>{sum(1 for x in k if x["delta"] > 0)}</td></tr>')
        rows += (f'<h2>By month of the FDA action</h2><table data-run="months"><tr><th>{year}</th><th>Decisions</th>'
                 f'<th>Before</th><th>On the date</th><th>After</th></tr>{"".join(mon)}</table>')
    else:
        rows = f'<p class="note" data-run="rows">None yet. Each decision is added here with its two dates and the source of each.</p>'

    # ---- what the count leaves out ----
    def item(i):
        what = {"approved": "approval", "crl": "Complete Response Letter"}.get(i["oc"].lower(), "decision")
        return f'<li><b>{esc(i["t"])}</b> {linked(i["drug"], i["url"])}: {what} announced {esc(long_date(i["day"]))}</li>'
    out = ""
    if D["waiting"]:
        out += (f'<h2>Decided, waiting for the FDA&rsquo;s record</h2><p class="note">{plural(len(D["waiting"]), "decision has", "decisions have")} '
                f'been announced, but the FDA has not yet posted a document that gives the day it acted. '
                f'{"It joins" if len(D["waiting"]) == 1 else "Each joins"} the count when that appears; an announcement day is not used in its place.</p>'
                f'<ul class="note" data-run="waiting">{"".join(item(i) for i in D["waiting"])}</ul>')
    if D["unmeasured"]:
        out += (f'<h2>Decided, with no goal date to measure against</h2><p class="note">{plural(len(D["unmeasured"]), "decision is", "decisions are")} '
                f'left out because the company published no goal date, or only a month, quarter or half-year.</p>'
                f'<ul class="note" data-run="unmeasured">{"".join(item(i) for i in D["unmeasured"])}</ul>')
    if D["passed"]:
        out += (f'<h2>Goal date passed, no decision on record</h2><p class="note">A late decision joins the count only once the FDA '
                f'acts, so a goal date that has gone by is listed here until then. As of {esc(day)}:</p><ul class="note" data-run="passed">'
                + "".join(f'<li><b>{esc(r["t"])}</b> {linked(drug(r.get("name")), url_of(r))}: goal date {esc(long_date(r["d"]))}</li>'
                          for r in D["passed"]) + "</ul>")

    ahead = ""
    if D["ahead"] and not done:
        ahead = (f'<h2>Next goal dates</h2><p class="note">The next decisions that could join. The FDA can act before, on or after a '
                 f'goal date, and can extend it. Every date with its source is on the <a href="/calendar/{year}">{year} PDUFA calendar</a>.</p>'
                 f'<table data-run="ahead"><tr><th>Goal date</th><th>Drug</th></tr>'
                 + "".join(f'<tr><td>{esc(long_date(r["d"]))}</td><td><b>{esc(r["t"])}</b> &middot; '
                           f'{linked(drug(r.get("name")), url_of(r))}</td></tr>' for r in D["ahead"][:NEXT_ROWS]) + "</table>")

    prior = prior_years(year)
    past = ""
    if prior:
        past = (f'<h2>Earlier years</h2><table data-run="prior"><tr><th>FDA action year</th><th>Decisions</th><th>Before the goal date</th>'
                f'<th>On it</th><th>After it</th></tr>'
                + "".join(f'<tr><td>{y}</td><td>{n}</td><td>{e} ({100 * e / n:.0f}%)</td><td>{o} ({100 * o / n:.0f}%)</td>'
                          f'<td>{l_} ({100 * l_ / n:.0f}%)</td></tr>' for y, n, e, o, l_ in reversed(prior))
                + f'</table><p class="note">Every decision behind these rows: <a href="{HUB}">2026, case by case</a> and '
                  f'<a href="{HUB}/since-2024">all decisions since January 2024</a>. The 2026 rows are mostly from June 2026 on.</p>')

    how = (f'<h2>How it is counted</h2><p class="note" data-run="how">A decision is counted when three things can be checked: the company '
           f'published a PDUFA goal date to the day, the FDA&rsquo;s own record gives the day it acted (Drugs@FDA, an FDA approval '
           f'letter or notice, or the released Complete Response Letter), and our decision page links the source. Days early or '
           f'late are the FDA action date minus the goal date in effect that day, after any extension. Approvals and Complete '
           f'Response Letters count alike. One application listed under two companies counts once. Companies here are publicly '
           f'traded, so this is not every FDA action. The page is rebuilt with every site update, at least once a day, and the '
           f'count changes by itself when a decision or an FDA record is added.</p>')

    qa = [(f"How many FDA decisions came early in {year}?", lede),
          ("What does early mean here?",
           "The FDA acted on a calendar day before the PDUFA goal date in effect. The goal date is the day by which the FDA "
           "aims to finish its review, so it can act sooner."),
          (f"Why is a decision I have read about not in the {year} count?",
           "Most often the FDA has not yet posted the document that gives the day it acted, or the company never published a "
           "goal date to the day. Both kinds are listed on this page when there are any, and the first kind joins once the "
           "FDA's record appears.")]
    if D["before"]:
        qa.insert(1, (f"Which {year} PDUFA dates have already been decided?", decided_words(D, year)))
    faq = "".join(f'<div class="q"><b>{esc(q)}</b><div>{esc(a)}</div></div>' for q, a in qa)
    title = f"FDA Decisions in {year}: Early, on Time or Late, Running Count"
    desc = (f"{D['n']} FDA decisions of {year} counted against their PDUFA goal dates: {D['early']} early, {D['on']} on "
            f"the day, {D['late']} late. Updated daily, each with its source." if D["n"] else
            f"The running count of {year} FDA decisions that came before, on or after the PDUFA goal date. Updated daily, "
            f"each with its source.")
    cite = cite_box(f"FDA decision timing {year}, running count", path, day,
                    "the FDA&rsquo;s own record of each action and the company document that states each goal date, linked on "
                    "every row", csv_path)
    url = BASE + path
    ld = [{"@context": "https://schema.org", "@type": "Dataset",
           "name": f"FDA decision timing {year}: PDUFA goal date vs FDA action date, running count",
           "description": lede, "url": url, "license": "https://creativecommons.org/licenses/by/4.0/",
           "isAccessibleForFree": True, "creator": {"@type": "Organization", "name": "pdufa.bio", "url": BASE + "/"},
           "temporalCoverage": f"{year}-01-01/{min(today, f'{year}-12-31')}", "dateModified": today,
           "variableMeasured": ["goal_date", "fda_action_date", "margin_days", "outcome"],
           "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": BASE + csv_path}]},
          {"@context": "https://schema.org", "@type": "FAQPage",
           "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qa]}]
    lds = "".join(f'<script type="application/ld+json">{json.dumps(j, ensure_ascii=False)}</script>' for j in ld)
    page = (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,'
            f'initial-scale=1,viewport-fit=cover"><title>{esc(title)}</title><meta name="description" content="{esc(desc)}">'
            f'<link rel="canonical" href="{url}"><meta name="robots" content="index,follow,max-image-preview:large">'
            f'<meta name="theme-color" content="#02060d"><link rel="icon" type="image/svg+xml" href="/favicon.svg">'
            f'<meta property="og:type" content="article"><meta property="og:title" content="{esc(title)}">'
            f'<meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{url}">'
            f'<style>{CSS}</style>{lds}</head><body><div class="wrap"><div class="top"><a class="brand" href="/">pdufa<b>.bio</b></a>'
            f'<div class="nav"><a href="/calendar">Calendar</a><a href="/decisions">Decisions</a><a href="/readouts">Readouts</a>'
            f'<a href="/research">Research</a></div></div><div class="bc"><a href="/">Home</a> &rsaquo; <a href="/research">Research</a> '
            f'&rsaquo; <a href="{HUB}">Decision timing</a> &rsaquo; {year}</div>'
            f'<h1>FDA decisions in {year}: early, on time or late</h1><div class="sub" data-run="lede">{esc(lede)}</div>'
            f'<div class="tiles">{tiles}</div>{small}<h2>Every {year} decision counted</h2>{rows}{decided_section(D, year, day)}{out}{ahead}{past}{how}'
            + table(versions, year, HUB + "/fda-decision-timing-{y}-v{n}.csv", SITE) + cite
            + f'<h2>Questions</h2>{faq}<p class="note">A record of past decisions, each linked to its sources. Not a prediction '
              f'about any pending application, and not investment advice.</p><footer><b>Not affiliated with or endorsed by the FDA.</b> '
              f'pdufa.bio is an independent publication with no affiliation with, endorsement by, sponsorship by, or connection to '
              f'the U.S. Food and Drug Administration. <b>Informational and educational purposes only. Not investment advice.</b> '
              f'Verify every date and outcome against primary FDA, SEC or company filings.<br><br>&copy; {COPYRIGHT_YEAR} pdufa.bio. '
              f'All rights reserved.</footer></div><script src="/cmdk.js" defer></script></body></html>')
    root = os.path.join(SITE, *path.strip("/").split("/"))
    os.makedirs(root, exist_ok=True)
    io.open(os.path.join(root, "index.html"), "w", encoding="utf-8").write(page)
    print(f"{path}: n={D['n']} early={D['early']} on={D['on']} late={D['late']} | waiting {len(D['waiting'])}, "
          f"no goal day {len(D['unmeasured'])}, passed {len(D['passed'])}, decided before {len(D['before'])}")
    return D


def put(path, b, e, block, place):
    """Write `block` between its markers, or at place(text) the first time. True when the file changed."""
    if not os.path.exists(path):
        return False
    t = io.open(path, encoding="utf-8", errors="replace").read()
    if b in t:
        t2 = re.sub(re.escape(b) + ".*?" + re.escape(e), lambda m: block, t, flags=re.S)
    else:
        k = place(t)
        if k < 0:
            print(f"::warning::{os.path.relpath(path, SITE)}: no place found for the running count")
            return False
        t2 = t[:k] + block + t[k:]
    if t2 != t:
        io.open(path, "w", encoding="utf-8").write(t2)
        return True
    return False


def run_line(D, year):
    """The running count in one line for other pages. No date: those pages carry their own, and a date here would
    mark them as changed every night when nothing about the count had changed."""
    path = f"{HUB}/{year}"
    if D["n"]:
        txt = (f"{plural(D['n'], 'decision', 'decisions')} counted so far in {year}: {split_words(D)}.")
    else:
        prior = prior_years(year)
        txt = f"No {year} decision has been counted against its goal date yet."
        if prior:
            y, n, e, o, l_ = prior[-1]
            txt += f" In {y}, {e} of {n} came before the goal date, {o} on it and {l_} after it."
    return txt, path


def after(mark):
    def f(t):
        i = t.find(mark)
        return i + len(mark) if i >= 0 else -1
    return f


def before_first(*marks):
    def f(t):
        start = max(t.find("<h1"), 0)
        ks = [k for k in (t.find(m, start) for m in marks) if k >= 0]
        return min(ks) if ks else -1
    return f


def links(year, today):
    D = data(year, today)
    txt, path = run_line(D, year)
    blk = (f'{RUN_B}<p class="sub" data-timing="running" style="margin:10px 0"><b>Early, on time or late?</b> {esc(txt)} '
           f'<a href="{path}">{year} running count</a>.</p>{RUN_E}')
    spots = {"decisions": after("<!--LEDE:END-->"), f"decisions/{year}": after("<!--LEDE:END-->"),
             "fda-decisions-today": before_first("<h2"), "fda-approval-decisions-this-week": before_first("<h2"),
             "fda-this-month": before_first("<h2")}
    n = sum(put(os.path.join(SITE, *k.split("/"), "index.html"), RUN_B, RUN_E, blk, f) for k, f in spots.items())
    print(f"{path}: running count added or refreshed on {n} page(s)")


def main():
    today = eastern_today().isoformat()
    cur = int(today[:4])
    if cur < FIRST_YEAR:
        return 0
    if "--links" in sys.argv[1:]:
        links(cur, today)
        return 0
    D = None
    for y in range(FIRST_YEAR, cur + 1):
        D = build(y, today)
    txt, path = run_line(D, cur)
    card = (f'{CARD_B}<a class="row" href="{path}"><div class="t">FDA decisions in {cur}: early, on time or late (running count)'
            f'</div><div class="d">{esc(txt)} Updated with every rebuild, each decision with its two dates and their sources.'
            f'</div></a>{CARD_E}')
    put(os.path.join(SITE, "research", "index.html"), CARD_B, CARD_E, card, after("<div class='grid'>"))
    line = (f'{RUN_B}<p class="sub" data-timing="running">{esc(txt)} <a href="{path}">{cur} running count, updated daily</a>.</p>{RUN_E}')
    hub = os.path.join(SITE, *HUB.strip("/").split("/"))
    put(os.path.join(hub, "since-2024", "index.html"), RUN_B, RUN_E, line, before_first("<h2>By application type"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
