# -*- coding: utf-8 -*-
"""build_sls_hub.py -- the canonical SLS (SELLAS Life Sciences) hub at /sls.

Facts only, every claim traceable to a primary source (SEC filing / company release) or computed
here from market data with the method stated. No opinions, no targets, no recommendation.

The hub answers the three questions the biotech community is actually asking:
  1. Where does the REGAL 80th event stand, and what does reaching it mechanically trigger?
  2. What did the June 24 2026 executive-agreement amendment ACTUALLY say (vs. what it was read as)?
  3. Has "company amends change-of-control terms" historically preceded a buyout?
"""
import json, os, re, time
import datetime as dt
import urllib.request, urllib.error
from copyright_year import COPYRIGHT_YEAR   # footer year = build's Eastern year (2027-01-01)

HERE = os.path.dirname(os.path.abspath(__file__))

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
OUTDIR = os.path.join(SITE, "sls")
TODAY = _verified_through()
BASE78 = dt.date(2026, 5, 11)          # as-of date of the 78-event disclosure
DAYS_SINCE = (TODAY - BASE78).days
PXDATE = ''
STALE_PRICE_DAYS = 6   # same limit as tests/test_sls_activity.py MAX_PRICE_AGE
# Price age is measured against the calendar, not TODAY (TODAY is the EDGAR verified-through date).
def _eastern_today():
    try:
        from zoneinfo import ZoneInfo
        return dt.datetime.now(ZoneInfo("America/New_York")).date()   # Rule 1: market dates are Eastern
    except Exception:
        return dt.date.today()


PRICE_TODAY = _eastern_today()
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


def chart(rows, marks):
    if len(rows) < 3:
        return ""
    W, H, PAD = 900, 250, 28
    ds = [d for d, c in rows]; cs = [c for d, c in rows]
    lo, hi = min(cs), max(cs); rng = (hi - lo) or 1; n = len(cs)
    X = lambda i: PAD + i * (W - 2 * PAD) / (n - 1)
    Y = lambda c: H - PAD - (c - lo) / rng * (H - 2 * PAD)
    pts = " ".join(f"{X(i):.1f},{Y(c):.1f}" for i, c in enumerate(cs))
    idx = {d: i for i, d in enumerate(ds)}
    p = [f'<svg viewBox="0 0 {W} {H}" width="100%" style="max-width:{W}px;display:block">',
         f'<line x1="{PAD}" y1="{H-PAD}" x2="{W-PAD}" y2="{H-PAD}" stroke="#1e3a63"/>',
         f'<polyline points="{pts}" fill="none" stroke="#6fb6ff" stroke-width="1.8"/>']
    for md, lbl, col in marks:
        i = idx.get(md) or next((j for j, d in enumerate(ds) if d >= md), None)
        if i is None:
            continue
        p.append(f'<line x1="{X(i):.1f}" y1="{PAD}" x2="{X(i):.1f}" y2="{H-PAD}" stroke="{col}" '
                 f'stroke-width="1" stroke-dasharray="3 3" opacity=".55"/>')
        p.append(f'<circle cx="{X(i):.1f}" cy="{Y(cs[i]):.1f}" r="4.5" fill="{col}" stroke="#02060d" '
                 f'stroke-width="1"><title>{lbl} ({ds[i]}) ${cs[i]:.2f}</title></circle>')
    for f in (0, .25, .5, .75, 1):
        v = lo + rng * f
        p.append(f'<text x="3" y="{Y(v)+4:.1f}" font-size="10" fill="#7c93b6">${v:.0f}</text>')
    for i in (0, n // 3, 2 * n // 3, n - 1):
        p.append(f'<text x="{X(i):.1f}" y="{H-9}" font-size="10" fill="#7c93b6" text-anchor="middle">{ds[i][:7]}</text>')
    p.append("</svg>")
    return "".join(p)


NAV = ('<nav><a href="/calendar">Calendar</a><a href="/conferences">Conferences</a>'
       '<a href="/adcomm">AdComm</a><a href="/decisions">Decisions</a>'
       '<a href="/runup-by-year">Run-up</a><a href="/readouts">Readouts</a>'
       '<a href="/screener">Screener</a><a href="/sls" style="color:#46d17f;font-weight:700">SLS</a>'
       '<a class="pro" href="/pricing" style="color:var(--gold)">Pro</a></nav>')


def activity_log():
    """Everything sls_daily.py has recorded, newest first. Primary sources only: SEC filings and
    SELLAS's own press releases, with executive quotes lifted verbatim."""
    f = os.path.join(HERE, "_sls_activity.json")
    if not os.path.exists(f):
        return [], {}
    try:
        d = json.load(open(f, encoding="utf-8"))
    except Exception:
        return [], {}
    ev = sorted(d.get("events", []), key=lambda e: e.get("date", ""), reverse=True)
    return ev, d.get("price", {})


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


ROUTINE = {"4", "3", "5", "S-8", "SCHEDULE 13G", "SCHEDULE 13G/A", "SCHEDULE 13D/A",
           "ARS", "DEFA14A", "DEF 14A", "S-3ASR", "EFFECT", "424B5", "424B3", "CERT", "8-A12B"}


def activity_html(events, limit=12):
    """Material filings and company press releases. Form 4s, S-8s and 13Gs are real filings but
    they are not news, and letting them head the list buries the 8-K that matters."""
    if not events:
        return ""
    shown = [e for e in events if e.get("material") or e.get("kind") == "press_release"]
    routine = [e for e in events if e not in shown]
    out = []
    for e in shown[:limit]:
        badge = ("<span class='pill mat'>SEC filing</span>" if e.get("kind") == "filing"
                 else "<span class='pill pr'>Press release</span>")
        form = esc(e.get("form", ""))
        exh = e.get("exhibits") or []
        exh_s = (" &middot; " + ", ".join(esc(x) for x in exh)) if exh else ""
        quotes = "".join(
            f"<div class='quote'>&ldquo;{esc(q['quote'])}&rdquo;"
            f"<div class='qby'>{esc(q['speaker'])}"
            f"{', ' + esc(q['role']) if q.get('role') else ''}</div></div>"
            for q in (e.get("quotes") or []))
        out.append(
            f"<div class='act'><div class='actd'>{esc(e.get('date',''))}</div>"
            f"<div class='actb'>{badge}<span class='actf'>{form}{exh_s}</span>"
            f"<div class='actt'><a href='{esc(e.get('url',''))}' rel='nofollow'>"
            f"{esc((e.get('title') or form)[:150])}</a></div>{quotes}</div></div>")
    if routine:
        out.append(f"<div class='act'><div class='actd'>&nbsp;</div><div class='actb'>"
                   f"<span class='actf'>Plus {len(routine)} routine filing(s) in this period "
                   f"(Form 4, S-8, 13G and similar). See the full list on "
                   f"<a href='https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=0001390478"
                   f"&type=&dateb=&owner=include&count=40' rel='nofollow'>EDGAR</a>.</span></div></div>")
    return "".join(out)


_CLOSE_STAT = re.compile(r'(<div class="note">)Last close(</div><div class="big">\$[0-9.,]+.*?</div>'
                         r'<div class="note">[^<]*?(\d{4}-\d{2}-\d{2}))', re.S)


def mark_existing_page_stale():
    """When no closes came back, the page already built stays, but a close in it older than the freshness
    limit gets the same 'paused' label a fresh build would give it, and the market value line names the
    close it uses. Only labels and notes change; every number stays exactly as it was built. Idempotent."""
    f = os.path.join(OUTDIR, "index.html")
    try:
        html = open(f, encoding="utf-8").read()
    except Exception:
        return
    orig = html
    m = _CLOSE_STAT.search(html)
    if m and "px-stale" not in html:
        try:
            age = (PRICE_TODAY - dt.date.fromisoformat(m.group(3))).days
        except ValueError:
            age = 0
        if age > STALE_PRICE_DAYS:
            d, i, j = m.group(3), m.end(), html.find("</div>", m.end())
            if j > 0:
                html = (html[:m.start()] + m.group(1) + f"Last close we have ({d})" + m.group(2) + html[i:j]
                        + f" &middot; <span class=\"px-stale\">price updates paused; this close is from {d}</span>"
                        + html[j:])
                print(f"  SLS hub: close dated {d} ({age} days old) marked as paused on the kept page")
    k = re.search(r"Last close we have \((\d{4}-\d{2}-\d{2})\)", html)
    if k:
        d = k.group(1)
        html = re.sub(r'(<div class="note">Market value at last close</div><div class="big">[^<]*</div>'
                      r'<div class="note">[^<]*?&times; \$[0-9.,]+)(</div>)',
                      lambda x: x.group(1) + f" close of {d}" + x.group(2), html, count=1)
    if html != orig:
        open(f, "w", encoding="utf-8").write(html)


def main():
    key = load_key()
    events, px = activity_log()
    globals()['PXDATE'] = px.get('as_of') or TODAY.isoformat()
    act = activity_html(events)
    # 2027-01-02: the feed said "Updated daily" while the page sat frozen on a Nov 4 item. It now states the
    # newest item it shows and the day the collector last ran, so a stale feed reads as stale.
    NEWEST = max((e.get("date", "") for e in events
                  if e.get("material") or e.get("kind") == "press_release"), default="")
    try:
        LAST_RUN = json.load(open(os.path.join(HERE, "_sls_activity.json"), encoding="utf-8")).get("last_run") or PXDATE
    except Exception:
        LAST_RUN = PXDATE
    rows = daily("SLS", "2024-10-01", TODAY.isoformat(), key)
    if not rows:
        # 2026-12-10: FMP refused every call (plan data cap). Without closes the chart, the trailing-year
        # move and the market value can't be computed, and the only price left is an older one in the
        # activity log. Keep the page already built (it dates its own close), as build_sls_deepdive does.
        print("::warning::SLS hub: no closes this run (price source refused or down); page left unchanged")
        mark_existing_page_stale()
        return
    last = rows[-1][1] if rows else 0
    lastd = rows[-1][0] if rows else ""
    w52 = [c for d, c in rows if d >= (TODAY - dt.timedelta(days=365)).isoformat()]
    lo52, hi52 = (min(w52), max(w52)) if w52 else (0, 0)
    marks = [("2024-12-10", "60th event: interim analysis triggered", "#e3ba5e"),
             ("2025-01-23", "Interim analysis passed", "#e3ba5e"),
             ("2025-08-07", "IDMC: continue without modification", "#e3ba5e"),
             ("2025-12-29", "72 events disclosed", "#e3ba5e"),
             ("2026-05-12", "78 events disclosed", "#e3ba5e"),
             ("2026-06-25", "Exec change-of-control amendment", "#46d17f")]
    ch = chart(rows, marks)

    # Price detail comes from the daily collector when it has run; the page must not invent a
    # day-move it did not measure, so every piece is conditional on the value existing.
    # 2026-12-10: only when it is at least as new as the chart's own last close; an older log price must not
    # replace a newer close the chart just drew.
    use_px = bool(px.get("close")) and str(px.get("as_of", "")) >= str(lastd)
    if not use_px:
        px = {}   # its day-move and volume belong to its own older day, not to the chart's last close
    if use_px:
        last, lastd = px["close"], px.get("as_of", lastd)
        if px.get("low_52w"):
            lo52, hi52 = px["low_52w"], px["high_52w"]
    # A close older than the test's freshness limit is shown with its date and said to be paused, never as
    # today's: the page says "Updated daily" about the filings feed, and a reader must not take a weeks-old
    # close for the current one.
    try:
        px_age = (PRICE_TODAY - dt.date.fromisoformat(str(lastd)[:10])).days
    except Exception:
        px_age = 0
    stale = px_age > STALE_PRICE_DAYS
    px_label = f"Last close we have ({lastd})" if stale else "Last close"
    px_note = (f" &middot; <span class=\"px-stale\">price updates paused; this close is from {lastd}</span>"
               if stale else "")
    mv_date = f" close of {lastd}" if stale else ""
    chg = px.get("change_pct")
    px_chg = (f" <span style=\"font-size:15px;color:{'#46d17f' if chg >= 0 else '#ff8f6b'}\">"
              f"{'0.0%' if round(chg, 1) == 0 else format(chg, '+.1f') + '%'}</span>") if chg is not None else ""
    # Trailing-year move, COMPUTED from the same closes the chart draws (the old page carried
    # a hand-typed "503%" that aged a little every day). Year-ago close = the first close on or
    # after today-365d.
    yr_ago = [c for d, c in rows if d >= (TODAY - dt.timedelta(days=365)).isoformat()]
    yr_pct = ((last / yr_ago[0]) - 1) * 100 if (yr_ago and yr_ago[0]) else None
    yr_txt = (f"having risen roughly {yr_pct:,.0f}% over the trailing year" if yr_pct is not None and yr_pct >= 0
              else f"having fallen roughly {abs(yr_pct):,.0f}% over the trailing year" if yr_pct is not None
              else "")
    # Market value at the last close on the last SOURCED share count. Q3 10-Q cover: 203,859,151
    # shares at Nov 11, 2026; the offering that closed Nov 20 added 13,269,231 (SELLAS release). A close
    # from before Nov 20 uses the cover count alone. Stated as such: the product is arithmetic, not a
    # data-vendor field.
    if str(lastd)[:10] >= "2026-11-20":
        SHARES_OUT = 203_859_151 + 13_269_231
        SHARES_ASOF = "203,859,151 on the Q3 10-Q cover, Nov 11, 2026, plus 13,269,231 sold in the Nov 20 offering"
    else:
        SHARES_OUT = 203_859_151
        SHARES_ASOF = "Q3 10-Q cover, Nov 11, 2026"
    mcap = last * SHARES_OUT if last else 0
    chart_from = rows[0][0][:7] if rows else ""
    chart_to = rows[-1][0][:7] if rows else ""
    MON = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    def _my(ym):
        return f"{MON[int(ym[5:7])]} {ym[:4]}" if ym else ""
    chart_span = f"{_my(chart_from)} to {_my(chart_to)}"
    px_vol = ""
    if px.get("volume"):
        rv = px.get("rel_volume")
        px_vol = (f"<br>vol {px['volume']:,}"
                  + (f" ({rv:.2f}x 20d avg)" if rv else ""))
    act_block = ""
    if act:
        act_block = (
            '<h2>Latest activity</h2>'
            '<p>Every SEC filing and company press release recorded, newest first, with executive quotes '
            'taken verbatim from the source document. Nothing here is a third-party '
            'report: each item links to the filing or the release it came from.</p>'
            f'<div class="card acts">{act}</div>'
            f'<div class="note" style="margin-top:-4px">Sources: SEC EDGAR (CIK 1390478) and the '
            f'SELLAS investor newsroom. Newest item {NEWEST}; last collected {LAST_RUN}.</div>')

    html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="robots" content="index,follow,max-image-preview:large">
<title>SLS (SELLAS Life Sciences) Tracker: REGAL Status &amp; Every Catalyst | pdufa.bio</title>
<meta name="description" content="SELLAS Life Sciences (NASDAQ: SLS) tracker: REGAL topline and 80th-event record, the executive change-of-control amendment in the company's own words, and every dated catalyst with its measured stock reaction. Primary sources only.">
<link rel="canonical" href="https://www.pdufa.bio/sls"><meta name="theme-color" content="#060b14">
<meta property="og:type" content="article"><meta property="og:title" content="SLS Tracker: REGAL 80th event + the change-of-control amendment, in facts"><meta property="og:url" content="https://www.pdufa.bio/sls">
<style>*{{box-sizing:border-box;-webkit-tap-highlight-color:transparent}}
:root{{--bg:#060b14;--card:#0e1c33;--cardh:#132745;--line:#1e3a63;--line2:#294d80;--gold:#f0c86a;--ink:#eef4fc;--mut:#9db3d4;--mut2:#7c93b6;--green:#46d17f;--red:#ff8f6b}}
html,body{{margin:0;background:var(--bg);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;line-height:1.58;-webkit-font-smoothing:antialiased}}
a{{color:#6fb6ff;text-decoration:none}}a:hover{{text-decoration:underline}}
header.site{{position:sticky;top:0;z-index:20;backdrop-filter:blur(10px);background:rgba(6,11,20,.85);border-bottom:1px solid var(--line)}}
.hd{{max-width:1080px;margin:0 auto;padding:12px 22px;display:flex;align-items:center;justify-content:space-between;gap:16px}}
.hd .brand{{font-size:20px;font-weight:800;letter-spacing:-.4px;color:var(--ink)}}.hd .brand b{{color:var(--gold)}}
.hd nav{{display:flex;gap:2px;flex-wrap:wrap}}.hd nav a{{font-size:13.5px;color:var(--mut);padding:7px 10px;border-radius:8px}}.hd nav a:hover{{color:var(--ink);background:var(--card);text-decoration:none}}
.wrap{{max-width:1080px;margin:0 auto;padding:22px 22px 70px}}
.bc{{font-size:12px;color:var(--mut2);margin:2px 0 10px}}.bc a{{color:var(--mut2)}}
h1{{font-size:33px;line-height:1.13;font-weight:800;letter-spacing:-.7px;margin:6px 0 8px}}h1 .g{{color:var(--gold)}}
h2{{font-size:21px;margin:36px 0 8px;letter-spacing:-.3px;border-bottom:1px solid var(--line);padding-bottom:7px}}
h3{{font-size:15px;margin:20px 0 6px;color:var(--gold)}}
p{{color:var(--mut);font-size:15px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:15px;margin:14px 0}}
.kv{{display:flex;justify-content:space-between;gap:12px;padding:8px 0;border-bottom:1px solid var(--line);font-size:14px}}.kv:last-child{{border-bottom:0}}.kv span{{color:var(--mut)}}.kv b{{text-align:right}}
table{{width:100%;border-collapse:collapse;font-size:13.5px;margin-top:8px}}
th{{text-align:left;color:var(--gold);font-size:11.5px;text-transform:uppercase;letter-spacing:.4px;padding:8px 6px;border-bottom:1px solid var(--line2)}}
td{{padding:8px 6px;border-bottom:1px solid var(--line);color:var(--mut);vertical-align:top}}
td.dt{{color:var(--ink);white-space:nowrap;font-variant-numeric:tabular-nums}}
td.num{{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}}
.grid4{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:14px 0}}
.grid2{{display:grid;grid-template-columns:1fr 1fr;gap:14px}}
@media(max-width:820px){{.grid4{{grid-template-columns:1fr 1fr}}.grid2{{grid-template-columns:1fr}}h1{{font-size:26px}}.hd nav{{display:none}}}}
.stat{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:13px}}
.big{{font-size:27px;font-weight:800;color:var(--ink);letter-spacing:-.5px}}
.note{{font-size:12px;color:var(--mut2);line-height:1.6}}
.fact{{font-size:13.5px;color:var(--mut);padding:8px 0;border-bottom:1px solid rgba(255,255,255,.05)}}.fact:last-child{{border-bottom:0}}
.bull{{border-color:#2f6b45}}.bear{{border-color:#7a3a2b}}.bull h3{{color:var(--green)}}.bear h3{{color:var(--red)}}
.quote{{border-left:3px solid var(--gold);padding:8px 0 8px 14px;margin:12px 0;color:var(--ink);font-size:14.5px;background:rgba(240,200,106,.05)}}
.myth{{background:#081426;border:1px solid var(--line2);border-radius:10px;padding:13px 15px;margin:10px 0}}
.myth .r{{color:var(--red);font-weight:800;font-size:13px;text-transform:uppercase;letter-spacing:.4px}}
.myth .f{{color:var(--green);font-weight:800;font-size:13px;text-transform:uppercase;letter-spacing:.4px;margin-top:8px}}
.acts{{padding:4px 14px}}
.act{{display:flex;gap:14px;padding:12px 0;border-bottom:1px solid var(--line)}}
.act:last-child{{border-bottom:0}}
.actd{{flex:0 0 84px;color:var(--mut2);font-size:12.5px;font-variant-numeric:tabular-nums;padding-top:2px}}
.actb{{flex:1;min-width:0}}
.pill{{display:inline-block;font-size:10.5px;font-weight:700;letter-spacing:.3px;padding:2px 7px;border-radius:20px;margin-right:8px;text-transform:uppercase}}
.pill.mat{{background:rgba(111,182,255,.13);color:#6fb6ff;border:1px solid #24507f}}
.pill.pr{{background:rgba(70,209,127,.13);color:#46d17f;border:1px solid #2f6b45}}
.actf{{font-size:11.5px;color:var(--mut2)}}
.actt{{margin-top:5px;font-size:14.5px;line-height:1.45}}
.actt a{{color:var(--ink)}}
.quote{{margin:9px 0 0;padding:9px 12px;border-left:2px solid var(--gold);background:rgba(240,200,106,.05);font-size:13.5px;color:var(--mut);line-height:1.55}}
.qby{{margin-top:5px;font-size:12px;color:var(--mut2)}}
.legal{{border-top:1px solid var(--line);margin-top:38px;padding-top:16px;font-size:11.5px;color:#8aa0bf;line-height:1.6}}
ol,ul{{color:var(--mut);font-size:14px}}li{{margin:5px 0}}
.pill{{display:inline-block;font-size:11.5px;font-weight:800;padding:3px 9px;border-radius:20px;background:rgba(70,209,127,.14);color:var(--green);border:1px solid #2f6b45}}
</style><link rel="icon" type="image/svg+xml" href="/favicon.svg"></head><body>
<header class="site"><div class="hd"><a class="brand" href="/">pdufa<b>.bio</b></a>{NAV}</div></header>
<main class="wrap">
<div class="bc"><a href="/">Home</a> &rsaquo; SLS tracker</div>
<h1>SELLAS Life Sciences <span class="g">(SLS)</span>: the facts, tracked</h1>
<p>SELLAS is at a rare juncture: a Phase 3 survival trial sitting two deaths from its final analysis, and an
executive-compensation filing that a large part of the retail market read as merger preparation. Both are
knowable from primary documents. This page states exactly what has been filed and disclosed: the
REGAL event mechanics, the full text and terms of the June 24 2026 amendment, whether such amendments have
historically preceded buyouts, and how the stock has actually reacted to every dated catalyst. There are no
forecasts, price targets, or recommendations anywhere on this page.</p>

<div class="grid4">
  <div class="stat"><div class="note">REGAL events (deaths)</div><div class="big">78 / 80</div><div class="note">as of May 11, 2026 &middot; {DAYS_SINCE}d ago</div></div>
  <div class="stat"><div class="note">80th event announced?</div><div class="big" style="color:var(--gold)">Not yet</div><div class="note">company says it will announce it</div></div>
  <div class="stat"><div class="note">Cash &amp; equivalents</div><div class="big">$134.7M</div><div class="note">Sep 30, 2026 (Q3 10-Q; was $71.8M at YE2025) &middot; does not include the Nov 20 offering (about $161.8M net, after this date)</div></div>
  <div class="stat"><div class="note">{px_label}</div><div class="big">${last:.2f}{px_chg}</div><div class="note">52w closes ${lo52:.2f} to ${hi52:.2f} &middot; {lastd}{px_vol}{px_note}</div></div>
</div>
<div class="grid4">
  <div class="stat"><div class="note">Market value at last close</div><div class="big">${mcap/1e9:.2f}B</div><div class="note">{SHARES_OUT:,} shares ({SHARES_ASOF}) &times; ${last:.2f}{mv_date}</div></div>
  <div class="stat"><div class="note">Q3 2026 net loss</div><div class="big">$10.1M</div><div class="note">vs $6.8M in Q3 2025 &middot; R&amp;D $7.0M (BLA prep)</div></div>
  <div class="stat"><div class="note">Next company-guided milestone</div><div class="big" style="font-size:20px">GPS BLA, 1H 2027</div><div class="note">target in the Dec 28, 2026 letter &middot; full REGAL data at a mid-2027 meeting &middot; J.P. Morgan talk Jan 13, 12:45 PM ET</div></div>
  <div class="stat"><div class="note">Arbitration vs 3D Medicines</div><div class="big" style="font-size:20px;color:#ff8f6b">Claims dismissed</div><div class="note">Jul 24, 2026 &middot; ~$1.0M costs to SELLAS &middot; licence continues</div></div>
</div>

<div class="card">{ch}
<div class="note" style="margin-top:9px">SLS daily closes, {chart_span} (FMP, split-adjusted). Gold markers = REGAL
milestone disclosures. Green marker = the June 24 2026 executive change-of-control amendment. Hover any marker for the date and close.</div></div>

{act_block}

<h2>1. The 80th event: what it is and where it stands</h2>
<p>REGAL (<a href="https://clinicaltrials.gov/study/NCT04229979">NCT04229979</a>) is a Phase 3, randomized,
open-label registrational trial of galinpepimut-S (GPS) as maintenance therapy in adults with AML in second
complete remission (CR2) after second-line salvage, who are ineligible for allogeneic stem-cell transplant.
Patients are randomized 1:1 to GPS versus investigator's choice of best available therapy, and the
<b>primary endpoint is overall survival</b>.</p>
<p>Because the endpoint is survival, the trial is <b>event-driven, not calendar-driven</b>: the statistical
analysis plan triggers the final analysis only once <b>80 events (deaths)</b> have occurred across both arms
pooled. Per the company's May 12, 2026 disclosure, reaching the 80th event triggers, in order: database lock
&rarr; blinded data review &rarr; statistical analysis &rarr; unblinding &rarr; disclosure of topline results.</p>
<p>Two facts govern how the running count should be read. <b>SELLAS states it remains blinded</b> to all
efficacy and survival outcomes, so the disclosed counts are pooled totals that cannot distinguish the GPS arm
from the control arm. And the company stated that because no outcomes analyses were performed, the one-time
aggregate update <b>incurred no statistical penalty</b>.</p>

<h3>Measured pace of event accrual</h3>
<div class="card"><table>
<tr><th>Interval</th><th class="num">Days</th><th class="num">Events</th><th class="num">Days per event</th></tr>
<tr><td class="dt">Dec 10, 2024 (60) &rarr; Dec 26, 2025 (72)</td><td class="num">381</td><td class="num">12</td><td class="num">31.8</td></tr>
<tr><td class="dt">Dec 26, 2025 (72) &rarr; May 11, 2026 (78)</td><td class="num">136</td><td class="num">6</td><td class="num">22.7</td></tr>
<tr><td class="dt"><b>Overall: 60 &rarr; 78</b></td><td class="num"><b>517</b></td><td class="num"><b>18</b></td><td class="num"><b>28.7</b></td></tr>
</table>
<div class="note" style="margin-top:10px">Applying each observed pace to the 2 remaining events from the 78-event as-of date
(May 11, 2026) implies arrival around <b>Jun 25</b>, <b>Jul 7</b> and <b>Jul 14, 2026</b> respectively. As of
<b>{VERIFIED_TXT}</b>, <b>{DAYS_SINCE} days</b> after that as-of date: the 80th event has not been announced. This is
arithmetic on company-disclosed counts, not a projection model.</div></div>
<p>Context in the company's own words. After the IDMC's August 2025 recommendation, the 80th event had been
expected before year-end 2025; it did not occur. In the December 29, 2025 release CEO Angelos Stergiou stated
that survival times "appear longer than expected," and REGAL steering-committee member Dr. Yair Levy stated that
for non-transplant patients in this setting standard treatment carries "an expected median overall survival of
around eight months."</p>

<h2>2. The June 24, 2026 amendment: what it actually says</h2>
<p>On June 25, 2026 SELLAS shares rose roughly 15% and hit a 52-week high, on volume near double the 65-day
average. Widely-read coverage attributed the move substantially to a Form 8-K filed that week amending
executive severance terms, which was interpreted as preparation for a sale. Here is the filing itself.</p>
<p>The 8-K was filed under <b>Item 5.02(e): Compensatory Arrangements of Certain Officers</b>, covering three
agreements: an amendment to CEO Dr. Angelos Stergiou's employment agreement, and amended-and-restated severance
and change-of-control letter agreements with CFO John Burns and Chief Development Officer Dr. Dragan Cicic.</p>

<div class="quote">"The Agreements were approved by the Board of Directors&hellip; upon recommendation of the
Compensation Committee of the Board, <b>following a review with the Company's independent compensation
consulting firm of certain market and competitive practices relating to executive severance agreements</b>."
<div class="note" style="margin-top:6px">, SELLAS Form 8-K, filed June 24, 2026 (Item 5.02(e))</div></div>

<h3>The actual terms</h3>
<div class="card">
<div class="kv"><span>CEO (Stergiou): what changed</span><b>Only that certain change-of-control severance payments are paid as a <u>lump sum</u></b></div>
<div class="kv"><span>CEO: everything else</span><b>"The terms&hellip; remain unchanged in all other respects"</b></div>
<div class="kv"><span>CFO/CDO: non-CoC severance</span><b>9 months base salary + pro-rata target bonus + 9 months COBRA</b></div>
<div class="kv"><span>CFO/CDO: CoC severance</span><b>Lump sum = 15 months base salary; lump sum = target bonus; 18 months COBRA; full acceleration of unvested equity</b></div>
<div class="kv"><span>Change-of-Control Period</span><b>1 month before &rarr; 12 months after a change of control</b></div>
<div class="kv"><span>Trigger structure</span><b style="color:var(--green)">DOUBLE trigger: requires a change of control <u>AND</u> termination without Cause / resignation for Good Reason</b></div>
<div class="kv"><span>Conditioned on</span><b>Effective separation and general release agreement</b></div>
</div>

<h3>Five things the filing shows that the popular reading skipped</h3>
<div class="myth">
<div class="r">Read as</div>"They're locking in golden parachutes because a buyer is at the table."
<div class="f">What the document says</div>The benefits are <b>double-trigger</b>: a change of control alone pays nothing. An
executive must also be terminated without Cause or resign for Good Reason inside the window. Single-trigger
(vesting on the deal alone) is the structure that pays out on simply completing a sale. Double-trigger is also
the <b>majority market structure</b>, not an unusual one: Meridian Compensation Partners' 2023 study of
change-in-control severance arrangements found <b>91% of companies vest time-based equity on a double trigger</b>
: i.e. a qualifying termination following a change of control. SELLAS adopted the prevailing structure.
</div>
<div class="myth">
<div class="r">Read as</div>"A sudden, unexplained restructuring of executive contracts."
<div class="f">What the document says</div>The filing states its own rationale: Compensation Committee recommendation to the
Board, <b>following review with an independent compensation consulting firm of market and competitive practices</b>.
That is the standard description of routine benchmarking, and it is stated on the face of the filing.
</div>
<div class="myth">
<div class="r">Read as</div>"Massive payouts were added."
<div class="f">What the document says</div>The change-of-control cash benefit for the CFO and CDO is <b>15 months of
base salary</b> (1.25&times;) plus target bonus, with COBRA for up to 18 months. For scale, Meridian's 2023 study
found a <b>3&times; cash multiple is the plurality practice for CEOs (47%)</b>, with 2&times; also common. We note
explicitly that this is <b>not a like-for-like comparison</b>: that benchmark is for chief executives, while
the 15-month figure here applies to a CFO and a CDO, and non-CEO officers customarily carry lower multiples than
the CEO. The defensible statement is the narrow one: these are the disclosed terms, and they are cash multiples
of roughly one year's salary rather than multi-year packages.
</div>
<div class="myth">
<div class="r">Read as</div>"The CEO's package was overhauled."
<div class="f">What the document says</div>For the CEO the <b>only</b> change is the <b>form of payment</b>: certain
change-of-control severance is now paid as a lump sum rather than over time. The filing states the agreement is
otherwise unchanged. Converting instalments to a lump sum is a common administrative/tax-timing change.
</div>
<div class="myth">
<div class="r">Read as</div>"This is a merger-related filing."
<div class="f">What the document says</div>On the 8-K cover page, the boxes for <b>written communications under Rule 425</b>,
<b>soliciting material under Rule 14a-12</b>, and <b>pre-commencement tender-offer communications under Rules 14d-2(b)
and 13e-4(c)</b> are all <b>unchecked</b>. Those are the boxes a filer checks when a communication relates to a
merger or tender offer.
</div>
<p class="note">None of the above establishes that a transaction is <i>not</i> occurring. Companies do amend
compensation ahead of deals, and boards are not required to disclose negotiations. It establishes only what this
particular document does and does not say, and this document describes benchmarking with a double-trigger structure.</p>

<h2>3. Has this pattern historically preceded a buyout?</h2>
<p>The inference "change-of-control amendment &rarr; imminent acquisition" is testable. We searched SEC EDGAR
full-text for 8-K filings containing comparable change-of-control severance language over the trailing 12 months
(Aug 1, 2025 to Aug 1, 2026, a fixed 12-month window, not a rolling one), kept filers in pharma/biotech SIC codes (2834, 2836, 8731), deduplicated to one
row per company, and then checked whether each ticker still trades independently today.</p>
<div class="card"><table>
<tr><th>Company</th><th>Ticker</th><th>Comparable CoC 8-K filed</th><th>Status as of {VERIFIED_TXT}</th></tr>
<tr><td>Ardelyx, Inc.</td><td class="dt">ARDX</td><td class="dt">2025-08-04</td><td>Still trading independently</td></tr>
<tr><td>Stoke Therapeutics, Inc.</td><td class="dt">STOK</td><td class="dt">2025-10-06</td><td>Still trading independently</td></tr>
<tr><td>Xenon Pharmaceuticals Inc.</td><td class="dt">XENE</td><td class="dt">2025-12-01</td><td>Still trading independently</td></tr>
<tr><td>Imunon, Inc.</td><td class="dt">IMNN</td><td class="dt">2026-05-04</td><td>Still trading independently</td></tr>
<tr><td>SELLAS Life Sciences Group, Inc.</td><td class="dt">SLS</td><td class="dt">2026-06-25</td><td>Still trading independently</td></tr>
</table>
<div class="note" style="margin-top:10px"><b>Result: of the 5 comparable biotech/pharma filers identified in the window,
0 have been acquired or taken private as of {VERIFIED_TXT}.</b></div></div>
<p class="note"><b>Stated limits of this measurement.</b> EDGAR full-text search matches exact phrases in the filing
body, and many companies describe these arrangements in other words or incorporate them by reference to an exhibit;
this search therefore <b>undercounts</b> the true population, and 5 is a small sample rather than a census. The
"still trading" check is also a proxy; a ticker can stop quoting for reasons other than acquisition
(bankruptcy, reverse merger, ticker change, delisting). Treat this as a directional check on a popular inference,
not a precise base rate. Readers can reproduce it: the filings are public and the tickers are named above.</p>
<p>The academic literature addresses a related but distinct question. Studies of <i>golden parachutes</i> find that
firms whose executives hold such arrangements are associated with a <b>greater likelihood of acquisition</b> and a
<b>lower acquisition premium</b>, and that adoption is generally received as a negative event, more so for more
generous agreements. Note the distinction that matters here: that research concerns <b>having</b> change-of-control
protection, not <b>amending its payment mechanics</b>, and it describes population-level associations rather than
a signal about any single company.</p>

<h2>4. Every dated catalyst and its measured stock reaction</h2>
<p>Day-of move is the close on the first trading day on or after the announcement versus the prior close; +5d is
five sessions later versus that same prior close. Computed from FMP split-adjusted daily closes. The full
21-event table, including volume multiples, is in the companion study.</p>
<div class="card">
<div class="fact">Across 21 dated events since Nov 2024, the <b>mean absolute day-of move was 6.1%</b>; only <b>8 of 21 (38%)</b> closed higher on the day.</div>
<div class="fact">Mean signed day-of move was <b>&minus;1.1%</b>, while the mean move five sessions later was <b>+9.5%</b>; the drift after these events was consistently larger and more positive than the day-of reaction.</div>
<div class="fact">The two most positive-sounding REGAL headlines were sold on the day: the 60th-event interim-analysis trigger (Dec 10, 2024) closed <b>&minus;4.6%</b> and fell a further 17.8% the next session; the positive interim-analysis outcome (Jan 23, 2025) closed <b>&minus;13.3%</b> on <b>17.4&times;</b> average volume: then was +16.7% five sessions later.</div>
<div class="fact">The Dec 29, 2025 release disclosing that the 80th event had <b>not</b> arrived on schedule closed <b>+16.7%</b> on 4.3&times; volume, and was <b>+42.9%</b> five sessions later.</div>
<div class="fact">REGAL/IDMC events (n=5) averaged a 7.2% absolute day-of move and <b>+16.5%</b> at +5d; SLS009 and conference-data events (n=9) averaged 4.0% day-of and +3.1% at +5d.</div>
<div style="margin-top:12px"><a href="/research/sls-deep-dive" style="font-weight:700">Full event-by-event table with volume multiples &rarr;</a></div>
</div>

<h2>5. Documented bull and bear facts</h2>
<p>Both columns contain only statements traceable to a primary source or computed from market data, presented
without weighting. Neither column is a recommendation.</p>
<div class="grid2">
<div class="card bull"><h3>Cited by the bull case</h3>
<div class="fact">The pre-specified <b>60-event interim analysis was passed</b> (futility, efficacy, safety): announced Jan 23, 2025.</div>
<div class="fact">At that analysis, <b>pooled median survival appeared to be at least 13.5 months</b> against an expected ~6 months in a comparable population.</div>
<div class="fact">The <b>IDMC recommended continuation without modification</b> in August 2025, with no safety concerns identified.</div>
<div class="fact"><b>Event accrual has run slower than projected</b>, which the company attributes to survival times appearing longer than expected (pooled, blinded).</div>
<div class="fact"><b>FDA and EMA orphan drug designation</b> for GPS in AML, plus <b>FDA Fast Track</b> in AML.</div>
<div class="fact"><b>$134.7M cash</b> at Sep 30, 2026 (Q3 10-Q), up from $71.8M at year-end 2025; no debt disclosed. The 10-Q states cash is expected to fund current planned operations <b>for at least the next twelve months</b> from its issuance. After the quarter, the Nov 20 offering raised <b>$172.5M gross, about $161.8M net</b>.</div>
<div class="fact"><b>Before November, the 2026 cash came from warrant holders</b>: $85.1M received in the first nine months of 2026 from the exercise of 50.4M warrants at a weighted-average $1.69 per share (Q3 10-Q). 8.1M warrants remained outstanding at Sep 30.</div>
<div class="fact">The <b>$150M ATM was still unused</b> when the Q3 10-Q was filed on Nov 12, 2026; it states the company has not sold any shares through it to date.</div>
<div class="fact">Q3 2026 R&amp;D rose to $7.0M from $4.2M, attributed mainly to manufacturing, clinical and regulatory consulting and trial costs in <b>preparation for a potential BLA</b> for GPS following the final analysis (Nov 12, 2026 release).</div>
<div class="fact"><b>The Greater China licence survives the arbitration.</b> Per the Jul 27, 2026 8-K, 3D Medicines said it will continue developing GPS in its territory under the exclusive licence, under which <b>$191.5M in potential future milestone payments</b> remained as of Mar 31, 2026.</div>
<div class="fact">SLS009 at ASH 2025: <b>46% ORR</b> across cohorts, 58% in patients with one prior line, median OS 8.9 months in the least pre-treated cohort vs a stated ~2.5-month historical benchmark.</div>
<div class="fact">SLS009 in newly diagnosed AML (Phase 2, Group 4, preliminary, Dec 14, 2026 release): in TP53-mutated patients, <b>89% ORR (8 of 9)</b> with SLS009 plus azacitidine/venetoclax vs 40% (4 of 10) with azacitidine/venetoclax alone; 75% vs 63% across all 39 evaluable. The groups are small and no survival data were reported; Group 5 is enrolling.</div>
</div>
<div class="card bear"><h3>Cited by the bear case</h3>
<div class="fact"><b>The timeline has slipped repeatedly.</b> The 80th event was expected before year-end 2025; as of {VERIFIED_TXT} it is unannounced, {DAYS_SINCE} days past the 78-event as-of date and beyond all three windows implied by the company's own disclosed pace.</div>
<div class="fact"><b>Blinded pooled counts cannot distinguish the arms.</b> Longer pooled survival could reflect the control arm, the GPS arm, or both; SELLAS is blinded and cannot say.</div>
<div class="fact"><b>REGAL is open-label</b>, a 1:1 randomized comparison against investigator's choice, not a blinded placebo-controlled design.</div>
<div class="fact"><b>The share count keeps growing</b>: shares outstanding 153.1M at Dec 31, 2025 to <b>203.5M at Sep 30, 2026</b>, mostly from warrant exercises (Q3 10-Q), then 13.3M more sold at $13.00 in the offering that closed Nov 20.</div>
<div class="fact">The <b>$150M ATM</b> (unused as of Nov 12) is authorized future dilution on top of that increase, and 33.7M further shares were reserved for warrants, options, RSUs and plan issuance at Sep 30 (Q3 10-Q).</div>
<div class="fact"><b>Losses are widening</b>: net loss $10.1M in Q3 2026 vs $6.8M in Q3 2025 ($28.1M vs $19.2M for the first nine months); accumulated deficit $303.1M at Sep 30, 2026.</div>
<div class="fact"><b>The 3D Medicines arbitration was lost.</b> On Jul 24, 2026 the sole HKIAC arbitrator dismissed SELLAS's claims (which sought, among other things, $13.0M of disputed milestone payments) and allocated roughly $1.0M of 3D Medicines' legal and administrative costs to SELLAS, taken as a Q2 charge (Jul 27, 2026 8-K; Q2 10-Q note 5).</div>
<div class="fact"><b>The interim analysis was a continuation decision, not a success declaration</b>: it permitted the trial to continue; it did not establish the primary endpoint will be met.</div>
<div class="fact"><b>Positive REGAL headlines have historically been sold</b> (see the reaction record above).</div>
<div class="fact"><b>Part of the mid-2026 move was not clinical</b>, coverage attributed the June 25 surge substantially to the change-of-control amendment being read as merger preparation, and to retail/WallStreetBets momentum.</div>
<div class="fact"><b>Expectations are elevated</b>: the stock closed at ${last:.2f} on {lastd} against a 52-week range of ${lo52:.2f}: ${hi52:.2f}, {yr_txt}.</div>
</div>
</div>

<h2>Program reference</h2>
<div class="card">
<div class="kv"><span>Lead asset</span><b>Galinpepimut-S (GPS): WT1-targeting immunotherapeutic</b></div>
<div class="kv"><span>GPS origin</span><b>Licensed from Memorial Sloan Kettering Cancer Center</b></div>
<div class="kv"><span>Pivotal trial</span><b>REGAL, Phase 3, NCT04229979</b></div>
<div class="kv"><span>Population</span><b>AML in CR2/CRp2 after second-line salvage, transplant-ineligible</b></div>
<div class="kv"><span>Design / endpoint</span><b>1:1 randomized, open-label, GPS vs best available therapy / overall survival</b></div>
<div class="kv"><span>Final-analysis trigger</span><b>80 events (deaths), pooled across arms</b></div>
<div class="kv"><span>Events disclosed</span><b>60 (Dec 2024) &rarr; 72 (Dec 26, 2025) &rarr; 78 (May 11, 2026)</b></div>
<div class="kv"><span>Second asset</span><b>SLS009 (tambiciclib): selective CDK9 inhibitor</b></div>
<div class="kv"><span>REGAL next steps</span><b>Full data at a major medical meeting in mid-2027; BLA submission targeted within the first half of 2027 (Dec 28, 2026 letter)</b></div>
<div class="kv"><span>SLS009 newly diagnosed AML</span><b>Group 4 preliminary data reported Dec 14, 2026; Group 5 (randomized) enrolling</b></div>
<div class="kv"><span>SLS009 conference</span><b>Three PRECLINICAL posters (PDAC, with Univ. of Wisconsin) at the AACR Conference on Pancreatic Cancer, Sep 25 to 28, 2026, San Diego. Preclinical data, not a clinical readout; the clinical-readout conference statistics on this site do not apply to it.</b></div>
</div>

<h2>Primary sources</h2>
<ul>
<li><a href="https://www.sec.gov/Archives/edgar/data/1390478/000110465926140812/tm2632741d1_ex99-1.htm">SEC 8-K Exhibit 99.1: shareholder letter (Dec 28, 2026)</a>: full REGAL data at a major medical meeting in mid-2027; BLA submission targeted within the first half of 2027; offering proceeds.</li>
<li><a href="https://www.globenewswire.com/news-release/2026/12/14/3420712/0/en/index.html">SELLAS: SLS009 Group 4 preliminary Phase 2 data (Dec 14, 2026)</a>: 89% response rate (8/9) with SLS009 added vs 40% (4/10) on aza/ven alone, among evaluable newly diagnosed patients with TP53-mutated AML.</li>
<li><a href="https://ir.sellaslifesciences.com/news/News-Details/2026/SELLAS-Life-Sciences-to-Present-at-the-45th-Annual-J-P--Morgan-Healthcare-Conference/default.aspx">SELLAS: J.P. Morgan Healthcare Conference presentation (Dec 7, 2026)</a>: Jan 13, 2027, 12:45 PM ET.</li>
<li><a href="https://ir.sellaslifesciences.com/news/News-Details/2026/SELLAS-Life-Sciences-Announces-Closing-of-Underwritten-Public-Offering-and-Full-Exercise-of-the-Underwriters-Option-to-Purchase-Additional-Shares/default.aspx">SELLAS: offering closed (Nov 20, 2026)</a>: 13,269,231 shares at $13.00, $172.5M gross, underwriters' option exercised in full.</li>
<li><a href="https://www.sec.gov/Archives/edgar/data/1390478/000110465926130331/tm2630303d1_8k.htm">SEC Form 8-K, filed Nov 20, 2026 (Items 1.01, 8.01)</a>: underwriting agreement, 11,538,462 shares at $13.00 plus a 1,730,769-share option; about $161.8M net with the option.</li>
<li><a href="https://www.sec.gov/Archives/edgar/data/1390478/000110465926128825/tm2629947d1_ex99-1.htm">SEC 8-K Exhibit 99.1: REGAL topline (Nov 17, 2026)</a>: median OS 24.0 vs 14.7 months, HR 0.59, p=0.035; BLA preparation for the first half of 2027.</li>
<li><a href="https://www.sec.gov/Archives/edgar/data/1390478/000139047826000020/sls-20260930.htm">SEC Form 10-Q for the quarter ended Sep 30, 2026 (filed Nov 12, 2026)</a>: $134.7M cash; 203,859,151 shares on the cover (Nov 11); $85.1M from 50.4M warrant exercises in nine months; 2026 ATM unused; twelve-month funding statement; accumulated deficit $303.1M.</li>
<li><a href="https://www.sec.gov/Archives/edgar/data/1390478/000139047826000021/sls-202611128xkexhibit991.htm">SEC 8-K Exhibit 99.1: Q3 2026 results (Nov 12, 2026)</a>: R&amp;D $7.0M vs $4.2M; BLA preparation.</li>
<li><a href="https://www.sec.gov/Archives/edgar/data/1390478/000110465926077556/tm2618927d1_8k.htm">SEC Form 8-K, filed June 24, 2026 (Item 5.02(e))</a>: the executive change-of-control amendments, in full.</li>
<li><a href="https://www.sec.gov/Archives/edgar/data/1390478/000110465926077556/tm2618927d1_ex10-1.htm">Exhibit 10.1</a> &middot; <a href="https://www.sec.gov/Archives/edgar/data/1390478/000110465926077556/tm2618927d1_ex10-2.htm">Exhibit 10.2</a>: the underlying agreements.</li>
<li><a href="https://www.sec.gov/Archives/edgar/data/1390478/000139047826000013/sls-202608118xkexhibit991.htm">SEC 8-K Exhibit 99.1: Q2 2026 results (Aug 11, 2026)</a>: Q4 2026 topline guidance re-confirmed for SLS009 Phase 2 (28 enrolled) and REGAL final analysis following the 80th event; $138.3M cash at Jun 30.</li>
<li><a href="https://www.sec.gov/Archives/edgar/data/1390478/000139047826000012/sls-20260630.htm">SEC Form 10-Q for the quarter ended June 30, 2026 (filed Aug 11, 2026)</a>: 201,918,874 shares outstanding; $82.9M from 48.8M warrant exercises in H1; 2026 ATM unused; twelve-month funding statement; accumulated deficit $293.0M; arbitration note (note 5).</li>
<li><a href="https://www.sec.gov/Archives/edgar/data/1390478/000110465926087110/tm2621415d1_8k.htm">SEC Form 8-K, filed July 27, 2026 (Items 2.02, 8.01)</a>: the HKIAC arbitrator's July 24 decision dismissing SELLAS's claims against 3D Medicines, ~$1.0M of costs allocated to SELLAS, and 3D Medicines' statement that GPS development in Greater China continues under the licence ($191.5M potential milestones remaining as of Mar 31, 2026).</li>
<li><a href="https://www.globenewswire.com/news-release/2026/09/02/3355136/0/en/sellas-life-sciences-to-present-preclinical-data-on-sls009-in-pancreatic-ductal-adenocarcinoma-at-the-2026-aacr-conference-on-pancreatic-cancer.html">SELLAS: SLS009 preclinical PDAC posters at the AACR Conference on Pancreatic Cancer (Sep 2, 2026)</a></li>
<li><a href="https://www.sec.gov/Archives/edgar/data/1390478/000139047826000009/sls-202605128xkexhibit991.htm">SEC 8-K Exhibit 99.1: Q1 2026 results (May 12, 2026)</a>: 78 events as of May 11; 80th-event trigger sequence.</li>
<li><a href="https://ir.sellaslifesciences.com/news/News-Details/2025/SELLAS-Life-Sciences-Provides-Update-on-Pivotal-Phase-3-REGAL-Trial-of-Galinpepimut-S-GPS-in-Acute-Myeloid-Leukemia-AML/default.aspx">SELLAS: REGAL update (Dec 29, 2025)</a>: 72 events as of Dec 26, 2025; no statistical penalty.</li>
<li><a href="https://ir.sellaslifesciences.com/news/News-Details/2025/SELLAS-Life-Sciences-Announces-Independent-Data-Monitoring-Committee-Periodic-Review-and-Positive-Recommendation-to-Continue-Pivotal-Phase-3-REGAL-Trial-of-GPS-in-AML-Without-Modification/default.aspx">SELLAS: IDMC periodic review (Aug 7, 2025)</a></li>
<li><a href="https://clinicaltrials.gov/study/NCT04229979">ClinicalTrials.gov: REGAL (NCT04229979)</a></li>
<li><a href="https://www.meridiancp.com/app/uploads/2024/01/Meridian_2023-Study-of-CIC-Severance-Arrangements-1.pdf">Meridian Compensation Partners: 2023 Study of Change-in-Control Severance Arrangements</a>, market prevalence of double-trigger vesting (91%) and CEO cash multiples.</li>
<li><a href="/research/sls-deep-dive">pdufa.bio: SLS event-reaction study</a> (full 21-event table)</li>
</ul>
<p class="note">Stock-reaction figures are computed by pdufa.bio from FMP split-adjusted daily closes; daily closes
understate intraday ranges. Where an announcement fell on a non-trading day, the first following session is used.
Page compiled {TODAY.isoformat()} and updated as new filings are published.</p>

<div class="legal"><a href="/about" style="color:#8aa0bf">About</a> &middot; <a href="/corrections" style="color:#8aa0bf">Corrections</a> &middot; <a href="/methodology" style="color:#8aa0bf">Methodology</a><br><br>
<b>Not affiliated with or endorsed by the FDA, SELLAS Life Sciences, or any company mentioned.</b> pdufa.bio is an
independent service. <b>Informational and educational only. Not investment advice.</b> This page contains factual
statements, filed document text, and historical price statistics only; it makes no forecast and no recommendation
about any security. Event-driven readout timing, interim results and corporate transactions are inherently uncertain.
Verify every figure against primary FDA, SEC and company filings before acting. &copy; {COPYRIGHT_YEAR} pdufa.bio</div>
</main><script src="/cmdk.js" defer></script></body></html>"""

    from sls_resolution import resolve  # announcements since the absence claims were written
    html = resolve(html, "hub")
    os.makedirs(OUTDIR, exist_ok=True)
    open(os.path.join(OUTDIR, "index.html"), "w", encoding="utf-8").write(html)
    print(f"wrote sls/index.html ({len(html)} bytes, chart={'yes' if ch else 'no'}, "
          f"days since 78-event as-of = {DAYS_SINCE})")


if __name__ == "__main__":
    import sys
    if "--mark-stale" in sys.argv:
        # Runs in CI with no condition and no network: whatever produced the page, a close older than
        # the limit never reaches the site labeled as the current one.
        mark_existing_page_stale()
    else:
        main()
