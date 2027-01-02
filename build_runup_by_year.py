# -*- coding: utf-8 -*-
"""build_runup_by_year.py -- regenerate /runup-by-year from the master run-up dataset.

Why regenerate rather than patch: the page was produced by a separate T-120 pipeline whose source
files stopped updating in March 2026, so it had drifted from the master study
(pdufa_runup_bifrost_v2.csv) that everything else on the site is derived from. Two different run-up
numbers on one site is worse than one number that moves.

The page is now computed directly from the master dataset, so it updates whenever the study is
extended. Methodology is stated on the page: medians (not means) of the same columns the study uses,
on the T-120 baseline, which is now the single baseline used everywhere on the site.

    python build_runup_by_year.py [--dry-run]
"""
import argparse, csv, math, os, re, statistics as st, sys, collections
import datetime as dt

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
CSVF = os.path.join(HERE, "pdufa_runup_bifrost_v2.csv")
PAGE = os.path.join(SITE, "runup-by-year", "index.html")
# Audit 2026-09-07 C2: was dt.date.today() (UTC on the runner, local here) -- printed "Sep 7"
# on a build stamped Sept 6 Eastern everywhere else. One clock: site_dates.
from site_dates import eastern_today as _eastern_today
from copyright_year import COPYRIGHT_YEAR   # footer year = build's Eastern year (2027-01-01)
TODAY = _eastern_today()


def fnum(r, k):
    try:
        x = float(r.get(k))
    except Exception:
        return None
    return x if math.isfinite(x) else None   # "nan" and "inf" in the CSV are no value, not a number


def med(vals):
    vals = [v for v in vals if v is not None]
    return st.median(vals) if vals else None


def sg(x):
    """Signed one-decimal percent; a figure that rounds to zero reads 0.0%, never -0.0% or +0.0% (upkeep 2026-12-24)."""
    return "0.0%" if round(x, 1) == 0 else f"{x:+.1f}%"


def pc(v, frac=False):
    if v is None:
        return "n/a"
    x = v * 100 if frac else v
    return sg(x).replace("-", "&minus;")


# Design red team 2026-11-18 (change 12): the study was all tables. One chart carries the run-up by company size: the
# median T-120 -> T-1 run-up per market-cap tier, a bar either side of zero. It is HTML, not an SVG, so its labels
# stay readable at phone width, and every bar carries its signed figure in text (direction is never colour alone).
# Blue for a rise, orange for a fall: a polarity pair checked for colour-blind separation and 3:1 against the card.
UP, DOWN = "#3d8ad0", "#d9703a"


def tier_runup_chart(rows, order):
    vals = []
    for t in order:
        v = [fnum(r, "T-120_T-1") for r in rows if r.get("mcap_tier") == t]
        v = [x * 100 for x in v if x is not None]
        if v:
            vals.append((t, st.median(v), len(v)))
    if not vals:
        return ""
    neg = max([-v for _, v, _ in vals if v < 0] or [0.0])
    pos = max([v for _, v, _ in vals if v > 0] or [0.0])
    span = (neg + pos) or 1.0
    zero = 100.0 * neg / span
    def e(x):
        return x.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
    said = e("; ".join(f"{t}: {'up' if v >= 0 else 'down'} {abs(v):.1f}% (n={n:,})" for t, v, n in vals))
    yrs = sorted({(r.get("pdufa_date") or "")[:4] for r in rows if re.match(r"^\d{4}", r.get("pdufa_date") or "")})
    yspan = f", decisions {yrs[0]} to {yrs[-1]}" if yrs else ""
    out = [f'<div class="rc" role="figure" aria-label="Median run-up from T-120 to T-1 by market-cap tier{yspan}. '
           f'{said}.">']
    for t, v, n in vals:
        w = 100.0 * abs(v) / span
        left = zero if v >= 0 else zero - w
        rad = "0 4px 4px 0" if v >= 0 else "4px 0 0 4px"
        txt = sg(v).replace("-", "&minus;")
        out.append(f'<div class="rc-r" title="{e(t)}: median run-up {txt.replace("&minus;", "-")}, n={n:,}">'
                   f'<div class="rc-l">{e(t).replace("(", "<span>(").replace(")", ")</span>")}'
                   f'<small>n={n:,}</small></div>'
                   f'<div class="rc-t" aria-hidden="true"><i style="left:{zero:.1f}%"></i>'
                   f'<b style="left:{left:.1f}%;width:{max(w, 0.6):.1f}%;background:{UP if v >= 0 else DOWN};'
                   f'border-radius:{rad}"></b></div>'
                   f'<div class="rc-v">{txt}</div></div>')
    out.append("</div>")
    return "".join(out)


SIZES = os.path.join(os.path.dirname(PAGE), "versions.json")


def sizes_table(n, rate, day):
    """2027-01-01: other sites quote this study at an earlier size (1,178 decisions, 90.0% of 2026 approved, as of
    December 27). versions.json keeps the size at the end of each day it changed; the table says which day a figure
    belongs to. One entry per day, the last build of the day; earlier days are never edited."""
    import json
    doc = json.load(open(SIZES, encoding="utf-8")) if os.path.exists(SIZES) else {"sizes": []}
    rows = doc["sizes"]
    now = {"date": day, "n": n, "approval_rate": rate}
    if not rows or (rows[-1]["n"], rows[-1]["approval_rate"]) != (n, rate):
        if rows and rows[-1]["date"] == day:
            rows.pop()
        rows.append(now)
        open(SIZES, "w", encoding="utf-8", newline="\n").write(json.dumps(doc, indent=1))
    long = lambda iso: dt.date.fromisoformat(iso).strftime("%B ") + f"{int(iso[8:])}, {iso[:4]}"
    trs = "".join(f'<tr><td>{long(r["date"])}{" (current)" if i == 0 else ""}</td><td class="num">{r["n"]:,}</td>'
                  f'<td class="num">{r["approval_rate"]:.1f}%</td></tr>' for i, r in enumerate(reversed(rows)))
    return ('<h2 id="sizes">If you have seen a different count</h2><p>Decisions are added as they are published, and some have been taken '
            'out when a check showed they did not belong, so an article may carry an earlier size. Each line is the size at the end '
            'of a day it changed, since every event was re-checked on November 20, 2026.</p><div class="card"><details><summary>Every '
            f'size since then ({len(rows)})</summary><table><tr><th>Day</th><th class="num">Decisions</th><th class="num">Share '
            f'approved</th></tr>{trs}</table></details></div>')


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    rows = list(csv.DictReader(open(CSVF, encoding="utf-8-sig", errors="replace")))
    byyr = collections.defaultdict(list)
    for r in rows:
        d = (r.get("pdufa_date") or "")[:10]
        if len(d) == 10:
            byyr[d[:4]].append(r)

    years = sorted(byyr)
    dmin = min((r.get("pdufa_date") or "")[:10] for r in rows)
    dmax = max((r.get("pdufa_date") or "")[:10] for r in rows)

    trs = []
    for y in years:
        g = byyr[y]
        r120 = med([fnum(r, "T-120_T-1") for r in g])       # fraction
        rpk = med([fnum(r, "T-120_peak") for r in g])       # fraction
        n120 = sum(1 for r in g if fnum(r, "T-120_T-1") is not None)
        # 2026-12-24 (OMW): no 30-day column. runup_30d is about 20 sessions (30 calendar days) for the research rows
        # (through February 2, 2026) and 30 sessions for rows added later by extend_runup_study.py, so a median across them measures neither;
        # the page said "30 trading days". It returns once every row is measured over one window.
        p1 = med([fnum(r, "post_1d") for r in g])            # percent
        p5 = med([fnum(r, "post_5d") for r in g])            # percent
        appr = sum(1 for r in g if r.get("outcome") == "APPROVAL")
        ar = 100 * appr / len(g)
        star = "*" if y == str(TODAY.year) else ""
        trs.append(
            f"<tr><td class='y'>{y}{star}</td><td class='num'>{len(g)}</td>"
            f"<td class='num'>{pc(r120, frac=True)}</td><td class='num'>{pc(rpk, frac=True)}</td>"
            f"<td class='num'>{pc(p1)}</td><td class='num'>{pc(p5)}</td>"
            f"<td class='num'>{ar:.1f}%</td></tr>")

    # tier cohort table -- the numbers the decision pages quote
    tiers = collections.defaultdict(list)
    for r in rows:
        v = fnum(r, "post_1d")
        if v is not None and r.get("mcap_tier"):
            tiers[r["mcap_tier"]].append(abs(v))
    order = ["Nano (<$50M)", "Micro ($50M-$300M)", "Small ($300M-$2B)", "Mid ($2B-$10B)", "Large (>$10B)"]
    ttrs = []
    for t in order:
        if tiers.get(t):
            ttrs.append(f"<tr><td class='y'>{t}</td><td class='num'>{len(tiers[t])}</td>"
                        f"<td class='num'>{st.median(tiers[t]):.1f}%</td></tr>")

    chart = tier_runup_chart(rows, order)
    allr120 = med([fnum(r, "T-120_T-1") for r in rows])
    allpk = med([fnum(r, "T-120_peak") for r in rows])
    n120 = sum(1 for r in rows if fnum(r, "T-120_T-1") is not None)
    allp1 = med([fnum(r, "post_1d") for r in rows])
    appr_all = sum(1 for r in rows if r.get("outcome") == "APPROVAL")

    # 2026-12-31: decisions from 2025 on with no /fda-decision page, each with its dated announcement
    # (runup_study_decision_sources.json). They are listed below the method note, source linked.
    from runup_study_events import decision_facts, load_decision_sources
    src = load_decision_sources()
    nopage = [(r, src[f"{r['ticker']}-{r['pdufa_date'][:10]}"]) for r in rows
              if r["pdufa_date"][:4] >= "2025" and f"{r['ticker']}-{r['pdufa_date'][:10]}" in src
              and decision_facts(r["ticker"], r["pdufa_date"][:10]) is None]
    nopage.sort(key=lambda x: (x[0]["pdufa_date"], x[0]["ticker"]), reverse=True)
    from html import escape as e
    np_rows = "".join(
        f"<tr><td class='y'>{r['pdufa_date'][:10]}</td><td>{e(r['ticker'])}</td><td>{e(s['drug'])}</td>"
        f"<td>{'Approved' if s['outcome'] == 'APPROVAL' else 'CRL'}</td>"
        f"<td>{e(s.get('fda_action_date') or 'not stated')}</td>"
        f"<td><a href=\"{e(s['source'])}\" rel=\"nofollow noopener\">announcement</a>"
        f"{'; ' + e(s['timing']) if s.get('timing') else ''}</td></tr>" for r, s in nopage)
    waiting = sum(1 for k, s in src.items() if s.get("in_study")
                  and not any(k == f"{r['ticker']}-{r['pdufa_date'][:10]}" for r in rows))
    wait_note = (f" {waiting:,} more {'is' if waiting == 1 else 'are'} on record and will join once we have closing prices "
                 "for the days around the decision." if waiting else "")
    np_block = (f"""<h2 id="no-page">Decisions in the study without their own page</h2>
<p class="note">{len(nopage):,} decisions from 2025 on were added after we matched the study against every 2025 and 2026 approval in
Drugs@FDA, the FDA&rsquo;s released CRLs and its biologics approval lists on December 31, 2026. Each has a dated public
announcement by the company or the FDA. Decision day is the day the news came out, or the next trading day when markets were closed,
because that is the day the shares could react; the FDA&rsquo;s own action date is beside it and is often a few days earlier.{wait_note}</p>
<div class="card" style="overflow-x:auto"><details><summary>Show all {len(nopage):,}</summary><table>
<tr><th>Decision day</th><th>Ticker</th><th>Drug</th><th>Outcome</th><th>FDA acted</th><th>Source</th></tr>{np_rows}</table></details></div>
""" if nopage else "")

    html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="robots" content="index,follow,max-image-preview:large">
<title>PDUFA Run-up by Year (2020-2026): {len(rows):,} FDA Decisions, Real Prices</title>
<meta name="description" content="How biotech stocks actually behave into and out of an FDA decision, by year: {len(rows):,} PDUFA events from {dmin} to {dmax} with real daily closes. Median run-up, decision-day move, T+5 move and approval rate per year, plus decision-day move by market-cap tier. Free, sourced, no login.">
<link rel="canonical" href="https://www.pdufa.bio/runup-by-year"><meta name="theme-color" content="#060b14">
<meta property="og:type" content="article"><meta property="og:title" content="PDUFA run-up by year: {len(rows):,} FDA decisions with real price data"><meta property="og:url" content="https://www.pdufa.bio/runup-by-year">
<style>*{{box-sizing:border-box}}
:root{{--bg:#060b14;--card:#0e1c33;--line:#1e3a63;--line2:#294d80;--gold:#f0c86a;--ink:#eef4fc;--mut:#9db3d4;--mut2:#7c93b6;--green:#46d17f;--red:#ff8f6b}}
html,body{{margin:0;background:var(--bg);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;line-height:1.55}}
a{{color:#6fb6ff;text-decoration:none}}a:hover{{text-decoration:underline}}
header.site{{position:sticky;top:0;z-index:20;backdrop-filter:blur(10px);background:rgba(6,11,20,.85);border-bottom:1px solid var(--line)}}
.hd{{max-width:1020px;margin:0 auto;padding:12px 22px;display:flex;align-items:center;justify-content:space-between;gap:16px}}
.hd .brand{{font-size:20px;font-weight:800;letter-spacing:-.4px;color:var(--ink)}}.hd .brand b{{color:var(--gold)}}
.hd nav{{display:flex;gap:2px;flex-wrap:wrap}}.hd nav a{{font-size:13.5px;color:var(--mut);padding:7px 10px;border-radius:8px}}.hd nav a:hover{{color:var(--ink);background:var(--card);text-decoration:none}}
.wrap{{max-width:1020px;margin:0 auto;padding:22px 22px 70px}}
.bc{{font-size:12px;color:var(--mut2);margin:2px 0 10px}}.bc a{{color:var(--mut2)}}
h1{{font-size:31px;line-height:1.14;font-weight:800;letter-spacing:-.6px;margin:6px 0 8px}}h1 .g{{color:var(--gold)}}
h2{{font-size:19px;margin:32px 0 8px;border-bottom:1px solid var(--line);padding-bottom:6px}}
p{{color:var(--mut);font-size:15px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:15px;margin:14px 0}}
table{{width:100%;border-collapse:collapse;font-size:14px}}
th{{text-align:left;color:var(--gold);font-size:11.5px;text-transform:uppercase;letter-spacing:.4px;padding:9px 8px;border-bottom:1px solid var(--line2)}}
th.num,td.num{{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}}
td{{padding:9px 8px;border-bottom:1px solid var(--line);color:var(--mut)}}
td.y{{color:var(--ink);font-weight:700;white-space:nowrap}}
.stats{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:16px 0}}
@media(max-width:760px){{.stats{{grid-template-columns:1fr 1fr}}h1{{font-size:25px}}.hd nav{{display:none}}}}
.stat{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:13px}}
.big{{font-size:25px;font-weight:800;letter-spacing:-.5px;color:var(--ink)}}
.note{{font-size:12px;color:var(--mut2);line-height:1.6}}
.fresh{{display:inline-block;background:rgba(70,209,127,.13);border:1px solid #2f6b45;color:#46d17f;font-size:12px;font-weight:700;padding:4px 11px;border-radius:20px;margin:4px 0 2px}}
.rc{{display:flex;flex-direction:column;gap:12px;margin:4px 0 2px}}
.rc-r{{display:grid;grid-template-columns:minmax(92px,170px) 1fr 62px;gap:10px;align-items:center}}
.rc-l{{color:var(--ink);font-size:13.5px;font-weight:700;line-height:1.25}}.rc-l span{{color:var(--mut);font-weight:400}}
.rc-l small{{display:block;color:var(--mut2);font-size:11.5px;font-weight:400}}
.rc-t{{position:relative;height:16px}}.rc-t i{{position:absolute;top:-5px;bottom:-5px;width:1px;background:#7c93b6}}
.rc-t b{{position:absolute;top:0;bottom:0}}
.rc-v{{text-align:right;font-size:14px;font-weight:700;font-variant-numeric:tabular-nums;color:var(--ink)}}
@media(max-width:420px){{.rc-r{{grid-template-columns:86px 1fr 54px;gap:7px}}.rc-l span{{display:block}}}}
.legal{{border-top:1px solid var(--line);margin-top:36px;padding-top:16px;font-size:11.5px;color:#8aa0bf;line-height:1.6}}
</style><link rel="icon" type="image/svg+xml" href="/favicon.svg"></head><body>
<header class="site"><div class="hd"><a class="brand" href="/">pdufa<b>.bio</b></a><nav><a href="/calendar">Calendar</a><a href="/conferences">Conferences</a><a href="/adcomm">AdComm</a><a href="/decisions">Decisions</a><a href="/readouts">Readouts</a><a href="/screener">Screener</a><a href="/tickers">Tickers</a><a href="/sls" style="color:#46d17f;font-weight:700">SLS</a><a class="pro" href="/pricing" style="color:var(--gold)">Pro</a></nav></div></header>
<main class="wrap">
<div class="bc"><a href="/">Home</a> &rsaquo; <a href="/research">Research</a> &rsaquo; Run-up by year</div>
<div class="fresh">Updated {TODAY.strftime("%b %-d, %Y") if os.name != "nt" else TODAY.strftime("%b %d, %Y").replace(" 0", " ")} &middot; {len(rows):,} decisions</div>
<h1>PDUFA run-up <span class="g">by year</span>: {years[0]} to {years[-1]}</h1>
<p>What biotech stocks actually did into and out of an FDA decision, measured on real daily closes across
<b>{len(rows):,} PDUFA events</b> from {dmin} to {dmax}. Updated as each decision is published and folded back
into the dataset. Medians throughout. A handful of 300% moves would make means meaningless here.
All run-up figures use a single <b>T-120 baseline</b> (120 trading days before the decision), the same baseline quoted everywhere else on the site.</p>

<div class="stats">
  <div class="stat"><div class="note">PDUFA events</div><div class="big">{len(rows):,}</div><div class="note">{dmin} &rarr; {dmax}</div></div>
  <div class="stat"><div class="note">Approval rate</div><div class="big">{100*appr_all/len(rows):.1f}%</div><div class="note">{appr_all:,} approvals</div></div>
  <div class="stat"><div class="note">Median run-up T-120 &rarr; T-1</div><div class="big">{sg(allr120*100 if allr120 is not None else 0)}</div><div class="note">the whole pre-decision drift</div></div>
  <div class="stat"><div class="note">Median decision-day move</div><div class="big">{sg(allp1 if allp1 is not None else 0)}</div><div class="note">signed, all events</div></div>
</div>

<h2>By year</h2>
<div class="card"><table>
<tr><th>Year</th><th class="num">Events</th><th class="num">Run-up T-120&rarr;T-1</th><th class="num">Peak run-up from T-120</th><th class="num">Decision day</th><th class="num">T+5</th><th class="num">Approval rate</th></tr>
{"".join(trs)}
</table>
<div class="note" style="margin-top:10px">All figures are medians of the events in that year. <b>Run-up T-120&rarr;T-1</b> is the
return from 120 trading days before the decision to the last session before it. <b>Peak run-up</b> is the
return from that same T-120 close to the highest close anywhere in the window, which is what was actually
on the table for anyone who sold into the run-up rather than holding to the last session. <b>Decision day</b> is the first session on/after the decision versus the prior close.
<b>T+5</b> is five sessions after the decision versus that same prior close. {"*" + str(TODAY.year) + " is a partial year." if str(TODAY.year) in byyr else ""}<br><br>
<b>How each year was checked.</b> From 2025 every event is an FDA decision with a primary source: {sum(1 for r in rows if str(r.get("pdufa_date", ""))[:4] >= "2025") - len(nopage):,} have their own page in our archive and {len(nopage):,} are <a href="#no-page">listed below</a> with their announcement ({sum(1 for r in rows if str(r.get("pdufa_date", ""))[:4] >= "2025"):,} events). The 2020 to 2024 events
({sum(1 for r in rows if str(r.get("pdufa_date", ""))[:4] < "2025"):,}) were re-checked on 2026-11-20 against the FDA&rsquo;s
records, the company&rsquo;s own release or filing, or a dated report of the action, and rows that were not a PDUFA approval
or CRL were removed (see Method &amp; limits); they have no per-decision pages.</div></div>

{sizes_table(len(rows), round(100*appr_all/len(rows), 1), TODAY.isoformat())}

<h2>Run-up by market-cap tier</h2>
<p>How a stock typically moved over the 120 trading days into its decision, by company size: the median return from
T-120 to the last session before the decision.</p>
<div class="card">{chart}
<div class="note" style="margin-top:12px">Medians of the events in each tier with a full 120 sessions of history
(n shown), for the {sum(1 for r in rows if r.get("mcap_tier")):,} of {len(rows):,} decisions with a size on record, {dmin[:4]} to {dmax[:4]}. The
<a href="/research/pdufa-stock-run-up-by-market-cap">run-up by market cap study</a> covers 2024 onward only, so its tier
medians are not the same as these. A bar right of the line is a rise into the decision; left is a fall. The typical peak inside the window is far
higher than where the run-up ended (see <b>Peak run-up</b> by year above).</div></div>

<h2>Decision-day move by market-cap tier</h2>
<p>The single most useful number here: how far a stock typically moves on the day, by company size. This is the
figure quoted on every individual decision page.</p>
<div class="card"><table>
<tr><th>Market-cap tier</th><th class="num">Events</th><th class="num">Median absolute move</th></tr>
{"".join(ttrs)}
</table>
<div class="note" style="margin-top:10px">Median <b>absolute</b> decision-day move. Direction removed, so this
answers &ldquo;how big is the move&rdquo; not &ldquo;which way&rdquo;. Smaller companies move far more: the nano-cap
median is several times the large-cap median.</div></div>

<h2>Method &amp; limits</h2>
<p class="note">Universe: FDA decisions with usable daily price history, {dmin} to {dmax}, one row per price event
(two decisions for one company on the same day count once, and a move that answers an approval and a CRL together
is left out because it belongs to neither). From 2025 every event is an FDA decision with a primary FDA, SEC or company source, in our
<a href="/decisions">published archive</a> or, for those without a page, <a href="#no-page">listed with their
announcement</a>, and its outcome is the one that source states; approvals for which we found no dated public
announcement (most are label updates) are left out; so are events where our price feed has no fresh US price on the decision day; records whose outcome was only inferred from the share price, whose cited source was re-read and did
not state the FDA action, or whose own page says the label was wrong, are left out. The 2020 to 2024 events come from the research set the study began with. On 2026-11-20
each was re-checked against the FDA's own records (Drugs@FDA approvals, the FDA's published CRL letters), the company's own
release or SEC filing, or for a few a dated trade report; each is dated to the day the action became public. Rows that
were not a PDUFA approval or CRL (trial readouts, advisory votes, emergency use authorizations, tentative approvals,
generic-drug and device actions; the 2025-on events follow the same rule), matched neither the action nor its announcement, counted one action twice, or were
priced under a company with no stake in the drug were removed. These events have no per-decision pages on this site. Biosimilar approvals and CRLs are counted in every year: the FDA reviews them
as biologics license applications with goal dates, under the biosimilar user-fee program (BsUFA) rather than PDUFA itself. Prices are
split-adjusted daily closes (Polygon through 2026-11-09, FMP since; checked close by close at the switch); for the events
that came from the research set (through February 2, 2026), the closes of some dividend-paying companies, such as Pfizer and
Merck, were also adjusted for dividends. Those closes feed the price on the eve of the decision, the decision-day move and
the T+5 move. The T-120 run-up and the peak use split-adjusted closes at both ends, so the dividend adjustment does not
affect them. It changes a decision-day move only when that day is an ex-dividend day, and a T+5 move only when an
ex-dividend day falls inside it (checked against split-adjusted closes on 2026-12-24).
Returns are
computed in trading days, not calendar days.<br><br>
<b>T-120 coverage.</b> {n120:,} of {len(rows):,} events ({100*n120/len(rows):.1f}%) have a full 120 sessions of prior trading history; for the rest our price series does not go back 120 sessions under that ticker (often a recent listing), or the window reaches into prices we hold for checking, and they are excluded from the T-120 columns rather than measured over a short window.<br><br>
<b>What a decision-day move can miss.</b> When the news came after the close, that day's move was made before the market knew, and the reaction is in the next session. A few Complete Response Letters were first disclosed inside a quarterly results release, so the move answers the results as well. Neither is adjusted for; the list below marks the ones we know of.<br><br><b>Limits worth stating.</b> Daily closes understate intraday ranges, so every move here is a floor, not a ceiling.
Medians hide dispersion, a typical move of a few percent coexists with a long tail of very large ones. A
partial current year is marked with an asterisk and will move as more decisions land. Market-cap tier is assigned
from the company's size at the time we recorded the event. This is a description of what happened historically; it
is not a prediction and not investment advice.</p>
{np_block}<p class="note">Reuse encouraged with attribution: &ldquo;pdufa.bio, PDUFA run-up study (n={len(rows):,},
{dmin} to {dmax})&rdquo;. See <a href="/research">all research</a> and the free
<a href="/developers">API</a>.</p>

<div class="legal"><a href="/about" style="color:#8aa0bf">About</a> &middot; <a href="/corrections" style="color:#8aa0bf">Corrections</a> &middot; <a href="/methodology" style="color:#8aa0bf">Methodology</a><br><br>
<b>Not affiliated with or endorsed by the FDA.</b> pdufa.bio is an independent service.
<b>Informational and educational only. Not investment advice.</b> Historical statistics only; past behaviour
does not predict future outcomes. Verify every date and outcome against primary FDA / SEC / company filings.
Last computed {TODAY.isoformat()}. &copy; {COPYRIGHT_YEAR} pdufa.bio</div>
</main><script src="/cmdk.js" defer></script></body></html>"""

    print(f"/runup-by-year: {len(rows):,} events, {dmin} .. {dmax}, {len(years)} years")
    for y in years:
        print(f"    {y}: n={len(byyr[y])}")
    if a.dry_run:
        print("DRY RUN -- not written."); return
    os.makedirs(os.path.dirname(PAGE), exist_ok=True)
    open(PAGE, "w", encoding="utf-8").write(html)
    print(f"wrote runup-by-year/index.html ({len(html)} bytes)")


if __name__ == "__main__":
    main()
