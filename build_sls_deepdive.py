# -*- coding: utf-8 -*-
"""build_sls_deepdive.py -- generate the SLS (SELLAS Life Sciences) deep-dive research page.

Facts only. Every number is either (a) taken from a primary source (SEC 8-K exhibit, company press
release) and cited, or (b) computed here from Polygon daily closes with the method stated inline.
No opinions, no price targets, no recommendation.
"""
import json, os, re, time
import datetime as dt
import urllib.request, urllib.error
import statistics as st
from copyright_year import COPYRIGHT_YEAR   # footer year = build's Eastern year (2027-01-01)

HERE = os.path.dirname(os.path.abspath(__file__))

def _sg(x):
    """Signed one-decimal percent; a value that rounds to zero reads 0.0% (2026-12-24)."""
    return "0.0%" if round(x, 1) == 0 else f"{x:+.1f}%"


# The "80th event has not been announced" claim is a statement of ABSENCE. It is dated from
# _sls_verified_through.json, which check_sls_filings.py only advances when EDGAR confirms SELLAS
# has filed nothing material. Never from the clock: stamping today's date on an unverified negative
# is how a site ends up confidently wrong the morning after an announcement.


def _verified_through():
    import json as _json
    p = os.path.join(HERE, "_sls_verified_through.json")
    if os.path.exists(p):
        try:
            return dt.date.fromisoformat(_json.load(open(p, encoding="utf-8"))["verified_through"])
        except Exception:
            pass
    return dt.date(2026, 8, 1)

SITE = os.path.join(HERE, "pdufa_site_src")
OUTDIR = os.path.join(SITE, "research", "sls-deep-dive")
TODAY = _verified_through()
STALE_PRICE_DAYS = 6   # same limit as tests/test_sls_activity.py MAX_PRICE_AGE


def _eastern_today():
    try:
        from zoneinfo import ZoneInfo
        return dt.datetime.now(ZoneInfo("America/New_York")).date()   # Rule 1: market dates are Eastern
    except Exception:
        return dt.date.today()


PRICE_TODAY = _eastern_today()   # price age is measured against the calendar, not the EDGAR verified-through date


def _log_price_stale():
    """True when the activity log's close is older than the limit: the sign that closes are not coming in."""
    try:
        px = json.load(open(os.path.join(HERE, "_sls_activity.json"), encoding="utf-8")).get("price") or {}
        return (PRICE_TODAY - dt.date.fromisoformat(px.get("as_of", ""))).days > STALE_PRICE_DAYS
    except Exception:
        return True


_STAT = re.compile(r'(<div class="stat"><div class="note">)Last close(</div><div class="big">\$[0-9.,]+</div>'
                   r'<div class="note">)([^<]*)(</div>)')


def mark_existing_page_stale():
    """Kept page, no closes this run: label its close as paused. A close the page dates is judged by its own
    date; an undated one (built before 2026-12-10) by the activity log's price age. Numbers are not changed,
    and no date is added that the page did not already carry."""
    f = os.path.join(OUTDIR, "index.html")
    try:
        html = open(f, encoding="utf-8").read()
    except Exception:
        return
    m = _STAT.search(html)
    if not m or "px-stale" in html:
        return
    d = re.search(r"\d{4}-\d{2}-\d{2}", m.group(3))
    if d:
        try:
            stale = (PRICE_TODAY - dt.date.fromisoformat(d.group(0))).days > STALE_PRICE_DAYS
        except ValueError:
            stale = True
    else:
        stale = _log_price_stale()
    if not stale:
        return
    label = f"Last close we have ({d.group(0)})" if d else "Last close we have"
    note = m.group(3) + " &middot; <span class=\"px-stale\">price updates paused" + (
        f"; this close is from {d.group(0)}" if d else "; see the SELLAS tracker for its date") + "</span>"
    html = html[:m.start()] + m.group(1) + label + m.group(2) + note + m.group(4) + html[m.end():]
    open(f, "w", encoding="utf-8").write(html)
    print(f"  SLS deep dive: close marked as paused on the kept page")
BASE78 = dt.date(2026, 5, 11)          # as-of date of the 78-event disclosure
DAYS_SINCE = (TODAY - BASE78).days
VERIFIED_TXT = TODAY.strftime("%b ") + str(TODAY.day) + TODAY.strftime(", %Y")


def load_key():
    for p in (os.path.join(HERE, "Odin Perfection", ".env_master"), os.path.join(HERE, ".env")):
        if os.path.exists(p):
            for line in open(p, encoding="utf-8", errors="ignore"):
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    return os.environ.get("FMP_API_KEY")   # 2026-11-13: prices come from price_source (FMP)


def daily(t, start, end, key):
    import price_source  # 2026-11-10: FMP primary, Polygon fallback (audit 11-09 §4)
    return price_source.closes(t, start, end)


EV = json.load(open(os.path.join(HERE, "_sls_reactions.json"), encoding="utf-8"))


def price_chart(rows, marks):
    """Log-ish line chart of closes with gold dots on REGAL milestone dates."""
    W, H, PAD = 900, 240, 26
    ds = [d for d, c in rows]; cs = [c for d, c in rows]
    lo, hi = min(cs), max(cs); rng = (hi - lo) or 1
    n = len(cs)
    X = lambda i: PAD + i * (W - 2 * PAD) / (n - 1)
    Y = lambda c: H - PAD - (c - lo) / rng * (H - 2 * PAD)
    pts = " ".join(f"{X(i):.1f},{Y(c):.1f}" for i, c in enumerate(cs))
    parts = [f'<svg viewBox="0 0 {W} {H}" width="100%" style="max-width:{W}px;display:block">',
             f'<line x1="{PAD}" y1="{H-PAD}" x2="{W-PAD}" y2="{H-PAD}" stroke="#1a3358"/>',
             f'<polyline points="{pts}" fill="none" stroke="#6fb6ff" stroke-width="1.7"/>']
    idx = {d: i for i, d in enumerate(ds)}
    for mdate, mlabel in marks:
        i = idx.get(mdate)
        if i is None:
            nxt = [j for j, d in enumerate(ds) if d >= mdate]
            if not nxt:
                continue
            i = nxt[0]
        parts.append(f'<circle cx="{X(i):.1f}" cy="{Y(cs[i]):.1f}" r="4" fill="#e3ba5e" '
                     f'stroke="#02060d" stroke-width="1"><title>{mlabel} ({ds[i]}) ${cs[i]:.2f}</title></circle>')
    for frac in (0, .25, .5, .75, 1):
        v = lo + rng * frac
        parts.append(f'<text x="4" y="{Y(v)+4:.1f}" font-size="10" fill="#7c93b6">${v:.0f}</text>')
    for i in (0, n // 4, n // 2, 3 * n // 4, n - 1):
        parts.append(f'<text x="{X(i):.1f}" y="{H-8}" font-size="10" fill="#7c93b6" '
                     f'text-anchor="middle">{ds[i][:7]}</text>')
    parts.append("</svg>")
    return "".join(parts)


def _mon(iso):
    import calendar
    return f"{calendar.month_abbr[int(iso[5:7])]} {iso[:4]}"


def main():
    key = load_key()
    rows = daily("SLS", "2024-10-01", TODAY.isoformat(), key)
    marks = [("2024-12-10", "60th event / interim analysis triggered"),
             ("2025-01-23", "Interim analysis passed"),
             ("2025-08-07", "IDMC: continue without modification"),
             ("2025-12-29", "72 events disclosed"),
             ("2026-05-12", "78 events disclosed")]
    chart = price_chart(rows, marks) if rows else ""
    closes = [c for d, c in rows]
    if not closes:
        # 2026-10-22: Polygon returned nothing (429 right after build_sls_hub.py's own calls) and min([]) crashed the
        # run. No price data is no reason to rewrite the page: keep the one already built.
        print("::warning::SLS deep dive: no Polygon closes this run (rate limit or outage); page left unchanged")
        mark_existing_page_stale()
        return
    last = closes[-1] if closes else 0
    lastd = rows[-1][0]
    try:
        stale = (PRICE_TODAY - dt.date.fromisoformat(lastd[:10])).days > STALE_PRICE_DAYS
    except ValueError:
        stale = True
    px_label = f"Last close we have ({lastd})" if stale else "Last close"
    px_note = (f" &middot; <span class=\"px-stale\">price updates paused; this close is from {lastd}</span>"
               if stale else "")
    lo52 = min(closes[-252:]) if len(closes) > 252 else min(closes)
    hi52 = max(closes[-252:]) if len(closes) > 252 else max(closes)

    dayof = [e["day_of_pct"] for e in EV]
    mean_abs = st.mean(abs(x) for x in dayof)
    med_abs = st.median([abs(x) for x in dayof])
    up = sum(1 for x in dayof if x > 0)
    mean_p5 = st.mean(e["plus5_pct"] for e in EV)

    trs = []
    for e in sorted(EV, key=lambda x: x["trade_date"], reverse=True):
        c = lambda v: "#46d17f" if v >= 0 else "#ff7a72"
        volx = f'{e["vol_x"]:.1f}x' if e.get("vol_x") else "n/a"
        trs.append(
            f'<tr><td class="dt">{e["trade_date"]}</td><td>{e["label"]}</td>'
            f'<td class="num" style="color:{c(e["day_of_pct"])}">{_sg(e["day_of_pct"])}</td>'
            f'<td class="num" style="color:{c(e["plus5_pct"])}">{_sg(e["plus5_pct"])}</td>'
            f'<td class="num">{volx}</td></tr>')

    html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="robots" content="index,follow,max-image-preview:large">
<title>SLS (SELLAS Life Sciences) Deep Dive: REGAL 80th-Event Analysis, Full Event History &amp; Stock Reactions | pdufa.bio</title>
<meta name="description" content="Fact-based deep dive on SELLAS Life Sciences (NASDAQ: SLS): what the REGAL Phase 3 80th event means, the measured pace of event accrual (60 to 78 deaths), every dated catalyst since 2024 with its actual stock reaction, and the documented bull and bear facts. Primary sources cited.">
<link rel="canonical" href="https://www.pdufa.bio/research/sls-deep-dive"><meta name="theme-color" content="#02060d">
<meta property="og:type" content="article"><meta property="og:title" content="SLS Deep Dive: REGAL 80th event, event history and stock reactions"><meta property="og:url" content="https://www.pdufa.bio/research/sls-deep-dive">
<style>*{{box-sizing:border-box}}:root{{--bg:#02060d;--card:#0c1d38;--line:#1a3358;--line2:#294d80;--gold:#e3ba5e;--ink:#f2f6fc;--mut:#a7bcd9;--mut2:#7c93b6;--green:#5fd07a;--red:#ff8f6b}}
html,body{{margin:0;background:var(--bg);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Arial,sans-serif;line-height:1.55}}
a{{color:#6fb6ff;text-decoration:none}}a:hover{{text-decoration:underline}}
.wrap{{max-width:960px;margin:0 auto;padding:24px 18px 70px}}
.top{{display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid var(--line);padding-bottom:12px}}
.brand{{font-weight:800;font-size:19px;color:var(--ink)}}.brand b{{color:var(--gold)}}
.nav a{{color:var(--mut);font-size:13px;margin-left:13px}}
.bc{{font-size:12px;color:var(--mut2);margin:14px 0 6px}}.bc a{{color:var(--mut2)}}
h1{{font-size:31px;line-height:1.15;letter-spacing:-.6px;margin:6px 0 8px}}h1 .g{{color:var(--gold)}}
h2{{font-size:20px;margin:34px 0 8px;letter-spacing:-.3px;border-bottom:1px solid var(--line);padding-bottom:6px}}
h3{{font-size:15px;margin:20px 0 6px;color:var(--gold)}}
p{{color:var(--mut);font-size:15px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:15px;margin:14px 0}}
.kv{{display:flex;justify-content:space-between;gap:12px;padding:8px 0;border-bottom:1px solid var(--line);font-size:14px}}
.kv:last-child{{border-bottom:0}}.kv span{{color:var(--mut)}}.kv b{{text-align:right}}
table{{width:100%;border-collapse:collapse;font-size:13.5px;margin-top:8px}}
th{{text-align:left;color:var(--gold);font-size:12px;text-transform:uppercase;letter-spacing:.4px;padding:8px 6px;border-bottom:1px solid var(--line2)}}
td{{padding:8px 6px;border-bottom:1px solid var(--line);color:var(--mut);vertical-align:top}}
td.dt{{color:var(--ink);white-space:nowrap;font-variant-numeric:tabular-nums}}
td.num{{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}}
.grid2{{display:grid;grid-template-columns:1fr 1fr;gap:14px}}@media(max-width:760px){{.grid2{{grid-template-columns:1fr}}h1{{font-size:25px}}}}
.bull{{border-color:#2f6b45}}.bear{{border-color:#7a3a2b}}
.bull h3{{color:var(--green)}}.bear h3{{color:var(--red)}}
.fact{{font-size:13.5px;color:var(--mut);padding:7px 0;border-bottom:1px solid rgba(255,255,255,.05)}}
.fact:last-child{{border-bottom:0}}
.note{{font-size:12px;color:var(--mut2);line-height:1.6}}
.big{{font-size:27px;font-weight:800;color:var(--ink);letter-spacing:-.5px}}
.stat{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:13px}}
.grid4{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:14px 0}}@media(max-width:760px){{.grid4{{grid-template-columns:1fr 1fr}}}}
.legal{{border-top:1px solid var(--line);margin-top:36px;padding-top:16px;font-size:11.5px;color:#8aa0bf;line-height:1.6}}
ol,ul{{color:var(--mut);font-size:14px}}li{{margin:5px 0}}
</style><link rel="icon" type="image/svg+xml" href="/favicon.svg"></head><body><div class="wrap">
<div class="top"><a class="brand" href="/">pdufa<b>.bio</b></a><div class="nav"><a href="/calendar">Calendar</a><a href="/readouts">Readouts</a><a href="/decisions">Decisions</a><a href="/research">Research</a></div></div>
<div class="bc"><a href="/">Home</a> &rsaquo; <a href="/research">Research</a> &rsaquo; SLS deep dive</div>

<h1>SELLAS Life Sciences <span class="g">(SLS)</span>: the REGAL 80th-event deep dive</h1>
<p>A facts-only reconstruction of what SELLAS has actually disclosed, what the 80th event in the Phase 3 REGAL
trial mechanically triggers, how fast events have accrued, and how the stock has actually reacted to every dated
catalyst since late 2024. Every figure below is either quoted from a primary source (SEC filing or company press
release, linked at the bottom) or computed from daily closing prices with the method stated. There are no
opinions, estimates of success, or price targets on this page.</p>

<div class="grid4">
  <div class="stat"><div class="note">REGAL events (deaths)</div><div class="big">80 / 80</div><div class="note">reached Oct 28, 2026 (78 as of May 11, 2026)</div></div>
  <div class="stat"><div class="note">Cash &amp; equivalents</div><div class="big">$134.7M</div><div class="note">at Sep 30, 2026 (Q3 10-Q) &middot; before the Nov 20 offering, about $161.8M net</div></div>
  <div class="stat"><div class="note">Mean absolute day-of move</div><div class="big">{mean_abs:.1f}%</div><div class="note">{len(EV)} dated events since Nov 2024</div></div>
  <div class="stat"><div class="note">{px_label}</div><div class="big">${last:.2f}</div><div class="note">52w ${lo52:.2f} to ${hi52:.2f} &middot; {lastd}{px_note}</div></div>
</div>

<div class="card">{chart}
<div class="note" style="margin-top:8px">SLS daily closes, {_mon(rows[0][0])} to {_mon(rows[-1][0])} (split-adjusted). Gold dots mark the five
REGAL milestone disclosures: the 60th-event interim-analysis trigger (Dec 10, 2024), the interim analysis passing
(Jan 23, 2025), the IDMC periodic review (Aug 7, 2025), the 72-event disclosure (Dec 29, 2025) and the 78-event
disclosure (May 12, 2026). Hover a dot for the date and close.</div></div>

<h2>What the 80th event actually is</h2>
<p>REGAL (<a href="https://clinicaltrials.gov/study/NCT04229979">NCT04229979</a>) is a Phase 3, randomized,
open-label registrational trial of galinpepimut-S (GPS) as maintenance therapy in adults with acute myeloid
leukemia who reached a second complete remission (CR2) after second-line salvage therapy and are ineligible for
allogeneic stem-cell transplant. Patients are randomized 1:1 to GPS versus investigator's choice of best available
therapy. <b>The primary endpoint is overall survival.</b></p>
<p>Because the endpoint is survival, the trial is <b>event-driven, not calendar-driven</b>: the statistical
analysis plan triggers the final analysis only once <b>80 events (deaths)</b> have occurred across both arms
pooled. Per the company's May 12, 2026 disclosure, reaching the 80th event triggers, in order:</p>
<ol><li>customary database lock;</li>
<li>blinded data review procedures;</li>
<li>statistical analysis;</li>
<li>unblinding;</li>
<li>disclosure of topline results.</li></ol>
<p>Two facts materially shape how the running event count should be read. First, <b>SELLAS states it remains
blinded</b> to all efficacy and survival outcomes; the event counts it has disclosed are pooled totals across both
arms, so they cannot distinguish the GPS arm from the control arm. Second, the company stated that because no
outcomes analyses were performed, the one-time aggregate event-count update <b>did not incur a statistical
penalty</b> and does not affect future analyses.</p>

<h2>How fast events have actually accrued</h2>
<p>SELLAS has disclosed the pooled event count on three dates. The pace below is computed from those disclosed
counts and their stated as-of dates; it is arithmetic on company-reported figures, not a projection model.</p>
<div class="card"><table>
<tr><th>Interval</th><th>Days elapsed</th><th>Events accrued</th><th class="num">Days per event</th></tr>
<tr><td class="dt">Dec 10, 2024 (60) &rarr; Dec 26, 2025 (72)</td><td>381</td><td>12</td><td class="num">31.8</td></tr>
<tr><td class="dt">Dec 26, 2025 (72) &rarr; May 11, 2026 (78)</td><td>136</td><td>6</td><td class="num">22.7</td></tr>
<tr><td class="dt"><b>Overall: 60 &rarr; 78</b></td><td><b>517</b></td><td><b>18</b></td><td class="num"><b>28.7</b></td></tr>
</table>
<div class="note" style="margin-top:10px">Applying each observed pace to the 2 remaining events from the 78-event
as-of date (May 11, 2026) gives arithmetic arrival windows of approximately <b>Jun 25, 2026</b> (recent pace),
<b>Jul 7, 2026</b> (overall pace) and <b>Jul 14, 2026</b> (earlier pace). As of <b>{VERIFIED_TXT}</b>: {DAYS_SINCE} days
after the 78-event as-of date: SELLAS has not announced the 80th event. The company has said it will
announce the 80th event when it occurs.</div></div>
<p>Context from the company's own December 29, 2025 release: after the IDMC's August 2025 recommendation, the
80th event had been <b>expected to occur before year-end 2025</b>. It did not. In that release CEO Angelos Stergiou
stated that survival times "appear longer than expected" and that "every passing month may increase the probability
of a successful study." REGAL steering-committee member Dr. Yair Levy stated that for non-transplant patients in
this setting, standard treatment carries "an expected median overall survival of around eight months."</p>

<h2>Every dated catalyst and its measured stock reaction</h2>
<p>Day-of move is the close on the first trading day on or after the announcement versus the prior close. +5d is
the close five trading sessions later versus that same prior close. Volume is that day's volume divided by its
trailing 30-day average. Computed from split-adjusted daily closes (FMP; Polygon before 2026-11-10).</p>
<div class="card"><table>
<tr><th>Date</th><th>Event</th><th class="num">Day-of</th><th class="num">+5d</th><th class="num">Vol</th></tr>
{"".join(trs)}
</table></div>

<div class="card">
<h3>What the reaction record shows</h3>
<div class="fact">Across {len(EV)} dated events, the <b>mean absolute day-of move was {mean_abs:.1f}%</b> and the median
absolute move was {med_abs:.1f}%. {up} of {len(EV)} ({100*up/len(EV):.0f}%) closed higher on the day.</div>
<div class="fact">The mean signed day-of move was <b>{_sg(st.mean(dayof))}</b>, while the mean move measured five
sessions later was <b>{_sg(mean_p5)}</b>: i.e. on average the five-day drift after these events was larger
and more positive than the day-of reaction.</div>
<div class="fact">Only 4 of {len(EV)} events produced a day-of move of 10% or more in absolute terms; the largest
single-day gain was +16.7% (Dec 29, 2025, the 72-event update) and the largest loss was &minus;17.0% (Jan 28, 2025,
the $25M registered direct offering).</div>
<div class="fact">The two <b>most positive-sounding REGAL headlines closed lower on the day</b>: the 60th-event interim
analysis trigger (Dec 10, 2024) closed &minus;4.6% and fell a further 17.8% by the next session, and the
positive interim-analysis outcome (Jan 23, 2025) closed &minus;13.3% on 17.4x average volume, though it was
+16.7% five sessions later.</div>
<div class="fact">Conversely, the Dec 29, 2025 release disclosing that the 80th event had <b>not</b> arrived on the
prior schedule closed <b>+16.7%</b> on 4.3x volume and was +42.9% five sessions later.</div>
<div class="fact">REGAL/IDMC-related events (n=5) carried a mean absolute day-of move of 7.2% and a mean +5d move of
+16.5%; SLS009 and conference-data events (n=9) carried a smaller mean absolute day-of move of 4.0% and a mean +5d
of +3.1%.</div>
</div>

<h2>Documented facts, grouped</h2>
<p>Both columns contain only statements traceable to a primary source or computed from market data, grouped
without weighting. Neither column is a recommendation, and neither says what the stock will do.</p>
<div class="grid2">
<div class="card bull"><h3>Program strengths on record</h3>
<div class="fact"><b>The 60-event interim analysis was passed.</b> On Jan 23, 2025 SELLAS announced a positive
outcome of the pre-specified interim analysis (futility, efficacy and safety), triggered by 60 events.</div>
<div class="fact"><b>Pooled survival ran ahead of the historical benchmark at that analysis.</b> Pooled median
survival appeared to be at least 13.5 months against an expected ~6 months in a comparable population.</div>
<div class="fact"><b>The IDMC recommended continuation without modification</b> at its August 2025 periodic review,
concluding the risk-benefit profile supported continued evaluation with no safety concerns identified.</div>
<div class="fact"><b>Event accrual has run slower than the company projected</b>, which SELLAS attributes to
survival times appearing longer than expected (pooled, blinded).</div>
<div class="fact"><b>Regulatory designations are in hand:</b> FDA and EMA orphan drug designation for GPS in AML,
plus FDA Fast Track designation in AML.</div>
<div class="fact"><b>REGAL met its primary endpoint</b> (Nov 17, 2026 8-K): median overall survival 24.0 months
with GPS vs 14.7 months with best available therapy, hazard ratio 0.59, two-sided p=0.035, 126 patients randomized.
These are the company's figures; it intends to present the full data at a major medical meeting in mid-2027.</div>
<div class="fact"><b>Balance sheet:</b> $134.7M cash and equivalents at Sep 30, 2026 and no debt disclosed (Q3 10-Q).
After the quarter, the offering that closed Nov 20 raised $172.5M gross, about $161.8M net.</div>
<div class="fact"><b>The $150M ATM was still unused</b> when the Q3 10-Q was filed on Nov 12, 2026: the company states
it has not sold any shares through it to date.</div>
<div class="fact"><b>R&amp;D rose with BLA preparation:</b> Q3 2026 R&amp;D was $7.0M vs $4.2M in Q3 2025, which the
company attributes mainly to manufacturing, clinical and regulatory consulting and trial costs in preparation for a
potential Biologics License Application for GPS. It targets a BLA submission within the first half of 2027 (Dec 28
letter).</div>
<div class="fact"><b>The second asset is generating data.</b> At ASH 2025, SLS009 (tambiciclib) with AZA/VEN showed
a 46% overall response rate across cohorts and 58% in patients with one prior line; median OS of 8.9 months in the
least pre-treated cohort against a stated historical benchmark of ~2.5 months.</div>
<div class="fact"><b>SLS009 in newly diagnosed AML (Phase 2, Group 4, preliminary, Dec 14, 2026):</b> in
TP53-mutated patients, 89% ORR (8 of 9) with SLS009 plus azacitidine/venetoclax vs 40% (4 of 10) with
azacitidine/venetoclax alone; 75% vs 63% across all 39 evaluable. The groups are small and no survival data were
reported; Group 5 (randomized) is enrolling.</div>
</div>
<div class="card bear"><h3>Risks and costs on record</h3>
<div class="fact"><b>The timeline has slipped repeatedly.</b> The 80th event was expected before year-end 2025;
as of {VERIFIED_TXT} it has not been announced, {DAYS_SINCE} days past the 78-event as-of date and beyond all three
arrival windows implied by the company's own disclosed event pace.</div>
<div class="fact"><b>Blinded pooled event counts cannot distinguish the arms.</b> Slower accrual means the pooled
population is living longer; because SELLAS is blinded, the disclosed counts do not indicate whether that is
driven by the GPS arm, the control arm, or both.</div>
<div class="fact"><b>REGAL is open-label.</b> The trial is a 1:1 randomized, open-label comparison of GPS against
investigator's choice of best available therapy, rather than a blinded, placebo-controlled design.</div>
<div class="fact"><b>The share count keeps growing.</b> Shares outstanding grew from 153.1M at Dec 31, 2025 to
203.5M at Sep 30, 2026, mostly from warrant exercises (Q3 10-Q), then 13.3M more were sold at $13.00 in the offering
that closed Nov 20.</div>
<div class="fact"><b>The $150M ATM (unused as of Nov 12) is authorized future dilution</b> on top of that increase.</div>
<div class="fact"><b>Losses are widening.</b> Net loss was $10.1M in Q3 2026 versus $6.8M in Q3 2025 ($28.1M vs
$19.2M for the first nine months); accumulated deficit stood at $303.1M at Sep 30, 2026.</div>
<div class="fact"><b>The interim analysis was a continuation decision, not a success declaration.</b> Passing a
pre-specified futility/efficacy/safety interim means the trial was allowed to continue; it did not establish that
the primary endpoint will be met.</div>
</div>
</div>

<h2>Program facts</h2>
<div class="card">
<div class="kv"><span>Lead asset</span><b>Galinpepimut-S (GPS): WT1-targeting immunotherapeutic</b></div>
<div class="kv"><span>GPS origin</span><b>Licensed from Memorial Sloan Kettering Cancer Center</b></div>
<div class="kv"><span>Pivotal trial</span><b>REGAL, Phase 3, NCT04229979</b></div>
<div class="kv"><span>Population</span><b>AML in CR2/CRp2 after second-line salvage, transplant-ineligible</b></div>
<div class="kv"><span>Design</span><b>1:1 randomized, open-label, GPS maintenance vs best available therapy</b></div>
<div class="kv"><span>Primary endpoint</span><b>Overall survival</b></div>
<div class="kv"><span>Final-analysis trigger</span><b>80 events (deaths), pooled across arms</b></div>
<div class="kv"><span>Events disclosed</span><b>60 (Dec 2024) &rarr; 72 (Dec 26, 2025) &rarr; 78 (May 11, 2026) &rarr; 80 (Oct 28, 2026)</b></div>
<div class="kv"><span>REGAL result</span><b>Met its primary endpoint: median OS 24.0 vs 14.7 months, HR 0.59, two-sided p=0.035 (Nov 17, 2026; company figures)</b></div>
<div class="kv"><span>REGAL next steps</span><b>Full data at a major medical meeting in mid-2027; BLA submission targeted within the first half of 2027 (Dec 28, 2026 letter)</b></div>
<div class="kv"><span>Designations</span><b>FDA + EMA orphan drug (AML); FDA Fast Track (AML)</b></div>
<div class="kv"><span>Second asset</span><b>SLS009 (tambiciclib): selective CDK9 inhibitor</b></div>
<div class="kv"><span>SLS009 newly diagnosed AML</span><b>Phase 2: Group 4 preliminary data reported Dec 14, 2026; Group 5 (randomized) enrolling</b></div>
<div class="kv"><span>Q3 2026 net loss</span><b>$10.1M ($0.05/share)</b></div>
<div class="kv"><span>Cash at Sep 30, 2026</span><b>$134.7M; the Nov 20 offering then raised $172.5M gross, about $161.8M net</b></div>
</div>

<h2>Primary sources</h2>
<ul>
<li><a href="https://www.sec.gov/Archives/edgar/data/1390478/000110465926140812/tm2632741d1_ex99-1.htm">SEC 8-K Exhibit 99.1: shareholder letter (Dec 28, 2026)</a>: full REGAL data at a major medical meeting in mid-2027; BLA submission targeted within the first half of 2027.</li>
<li><a href="https://www.globenewswire.com/news-release/2026/12/14/3420712/0/en/index.html">SELLAS: SLS009 Group 4 preliminary Phase 2 data (Dec 14, 2026)</a>: 89% ORR (8/9) vs 40% (4/10) in TP53-mutated newly diagnosed AML.</li>
<li><a href="https://ir.sellaslifesciences.com/news/News-Details/2026/SELLAS-Life-Sciences-Announces-Closing-of-Underwritten-Public-Offering-and-Full-Exercise-of-the-Underwriters-Option-to-Purchase-Additional-Shares/default.aspx">SELLAS: offering closed (Nov 20, 2026)</a>: 13,269,231 shares at $13.00, $172.5M gross.</li>
<li><a href="https://www.sec.gov/Archives/edgar/data/1390478/000110465926130331/tm2630303d1_8k.htm">SEC Form 8-K, filed Nov 20, 2026</a>: underwriting agreement; about $161.8M net with the underwriters' option.</li>
<li><a href="https://www.sec.gov/Archives/edgar/data/1390478/000110465926128825/tm2629947d1_ex99-1.htm">SEC 8-K Exhibit 99.1: REGAL topline (Nov 17, 2026)</a>: median OS 24.0 vs 14.7 months, HR 0.59, p=0.035; 126 patients randomized.</li>
<li><a href="https://www.sec.gov/Archives/edgar/data/1390478/000139047826000020/sls-20260930.htm">SEC Form 10-Q for the quarter ended Sep 30, 2026 (filed Nov 12, 2026)</a>: $134.7M cash; shares; Q3 and nine-month losses; accumulated deficit $303.1M; ATM unused.</li>
<li><a href="https://www.sec.gov/Archives/edgar/data/1390478/000139047826000021/sls-202611128xkexhibit991.htm">SEC 8-K Exhibit 99.1: Q3 2026 results (Nov 12, 2026)</a>: R&amp;D $7.0M vs $4.2M; BLA preparation.</li>
<li><a href="https://www.sec.gov/Archives/edgar/data/1390478/000139047826000009/sls-202605128xkexhibit991.htm">SEC Form 8-K Exhibit 99.1: SELLAS Q1 2026 results (May 12, 2026)</a>: 78 events as of May 11, 2026; 80th-event trigger sequence; $107.1M cash; Q1 financials; SLS009 Q4 2026 topline.</li>
<li><a href="https://ir.sellaslifesciences.com/news/News-Details/2025/SELLAS-Life-Sciences-Provides-Update-on-Pivotal-Phase-3-REGAL-Trial-of-Galinpepimut-S-GPS-in-Acute-Myeloid-Leukemia-AML/default.aspx">SELLAS: REGAL trial update (Dec 29, 2025)</a>: 72 events as of Dec 26, 2025; no statistical penalty; management and steering-committee quotes.</li>
<li><a href="https://ir.sellaslifesciences.com/news/News-Details/2025/SELLAS-Life-Sciences-Announces-Independent-Data-Monitoring-Committee-Periodic-Review-and-Positive-Recommendation-to-Continue-Pivotal-Phase-3-REGAL-Trial-of-GPS-in-AML-Without-Modification/default.aspx">SELLAS, IDMC periodic review, continue without modification (Aug 7, 2025)</a></li>
<li><a href="https://ir.sellaslifesciences.com/news/News-Details/2025/SELLAS-Life-Sciences-Presents-Positive-Phase-2-Data-of-SLS009-in-Combination-with-AZAVEN-in-RelapsedRefractory-AML-MR-at-ASH-2025/default.aspx">SELLAS, ASH 2025 Phase 2 SLS009 data (Dec 7, 2025)</a>, 46% ORR, 58% in one prior line, mOS 8.9 months.</li>
<li><a href="https://clinicaltrials.gov/study/NCT04229979">ClinicalTrials.gov: REGAL (NCT04229979)</a>: design, population, endpoint.</li>
<li><a href="https://ir.sellaslifesciences.com/news/default.aspx">SELLAS investor news archive</a>: full dated press-release history.</li>
</ul>
<p class="note">Stock reaction figures on this page are computed by pdufa.bio from split-adjusted daily
closing prices. Daily closes understate intraday ranges. Event dates are announcement dates; where an announcement
fell on a non-trading day, the first following trading session is used.</p>

<div class="legal"><a href="/about" style="color:#8aa0bf">About</a> &middot; <a href="/corrections" style="color:#8aa0bf">Corrections</a> &middot; <a href="/methodology" style="color:#8aa0bf">Methodology</a><br><br>
<b>Not affiliated with or endorsed by the FDA, SELLAS Life Sciences, or any company mentioned.</b> pdufa.bio is an
independent service. <b>Informational and educational only. Not investment advice.</b> This page contains
factual statements and historical price statistics only; it makes no forecast and no recommendation. Clinical-trial
timelines, event-driven readout dates and interim results can change. Verify every figure against primary FDA, SEC
and company filings before acting. Page compiled {TODAY.isoformat()}. &copy; {COPYRIGHT_YEAR} pdufa.bio</div>
</div><script src="/cmdk.js" defer></script></body></html>"""

    from sls_resolution import resolve  # announcements since the absence claims were written
    html = resolve(html, "deepdive")
    os.makedirs(OUTDIR, exist_ok=True)
    open(os.path.join(OUTDIR, "index.html"), "w", encoding="utf-8").write(html)
    print(f"wrote {os.path.relpath(os.path.join(OUTDIR, 'index.html'), SITE)}  ({len(html)} bytes, "
          f"{len(EV)} events, chart={'yes' if chart else 'no'})")


if __name__ == "__main__":
    import sys
    if "--mark-stale" in sys.argv:
        mark_existing_page_stale()   # CI, no condition, no network: see build_sls_hub.py
    else:
        main()
