# -*- coding: utf-8 -*-
"""build_readout_results.py -- keep /readouts current AND auto-log readout stock reactions.

Two jobs, run every day by the autonomous engine:

 1) PRUNE: drop month / quarter / half-year sections whose window is already in the past (so June &
    July stop showing once we're past them). Pure date logic on the section labels -- format-agnostic.

 2) LOG (hybrid): for every readout whose estimated window has elapsed, auto-log the stock's move over
    that window from Polygon daily closes and render a "Recently reported" results block at the top of
    the page. Readouts are ESTIMATED month windows, not confirmed dated events, so this is explicitly
    labelled the market's move over the window -- NOT a claim the trial read out that day or succeeded.
    A confirmed exact date + outcome (added via the review sweep) later upgrades an entry to a precise
    day-of reaction; nothing here is invented.

Idempotent: the results block is delimited by <!--/readout-results--> and replaced in place.

    python build_readout_results.py [--dry-run]
"""
import argparse, json, os, re, time
import datetime as dt
import urllib.request, urllib.error
import sys as _tsys
_tsys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from readout_tip import is_tip, LABEL as TIP_LABEL  # noqa: E402
from readout_interim import interim as _interim  # noqa: E402

SITE = "pdufa_site_src"
PAGE = os.path.join(SITE, "readouts", "index.html")
DATASET = os.path.join(SITE, "api", "v1", "dataset.mjs")
HERE = os.path.dirname(os.path.abspath(__file__))
TODAY = dt.date.today()
MON = {m: i for i, m in enumerate(
    ["January", "February", "March", "April", "May", "June", "July", "August",
     "September", "October", "November", "December"], 1)}
MON3 = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
BLOCK = re.compile(r'<div class="mhead">([^<]+)</div><div class="grid">.*?(?=<div class="mhead">|<div class="note"|$)', re.S)


def load_key():
    for p in (os.path.join(HERE, "Odin Perfection", ".env_master"), os.path.join(HERE, ".env")):
        if os.path.exists(p):
            for line in open(p, encoding="utf-8", errors="ignore"):
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    return os.environ.get("FMP_API_KEY")   # 2026-11-13: prices come from price_source (FMP)


def poly_daily(key, t, start, end):
    import price_source  # 2026-11-10: FMP primary, Polygon fallback (audit 11-09 §4); key no longer required
    return [c for _, c in price_source.closes(t, start, end)]


def poly_daily_dated(key, t, start, end):
    """(iso_date, close) pairs. The AMLX lesson (2026-08-18): a readout confirmed the morning it
    prints has NO final close yet -- the manual entry can't carry day_close at write time. So the
    renderer self-heals: when prices are absent it fetches them at build time, and until the day's
    bar exists it renders 'close pending' instead of inventing a number. Polygon daily bar
    timestamps are UTC ms at the ET-midnight bar start, so the UTC calendar date IS the trading
    date (see RULE 1 -- timezone traps)."""
    import price_source  # 2026-11-10: FMP primary (dates are Eastern trading dates), Polygon fallback
    return price_source.closes(t, start, end)


def _day_bar_final(iso_day):
    """Is the daily bar for iso_day a FINISHED bar? True once ET is past the 16:00 close (16:10
    for settlement slack) or the day has passed in ET. zoneinfo first; DST-approximate fallback
    if the IANA db is missing on Windows."""
    try:
        from zoneinfo import ZoneInfo
        now_et = dt.datetime.now(ZoneInfo("America/New_York"))
    except Exception:
        u = dt.datetime.now(dt.timezone.utc)
        now_et = u - dt.timedelta(hours=4 if 3 <= u.month <= 11 else 5)
    if iso_day < now_et.date().isoformat():
        return True
    return iso_day == now_et.date().isoformat() and \
        (now_et.hour, now_et.minute) >= (16, 10)


def _today_et():
    """Today's date in ET (RULE 1: this machine is Pacific)."""
    try:
        from zoneinfo import ZoneInfo
        return dt.datetime.now(ZoneInfo("America/New_York")).date().isoformat()
    except Exception:
        u = dt.datetime.now(dt.timezone.utc)
        return (u - dt.timedelta(hours=4 if 3 <= u.month <= 11 else 5)).date().isoformat()


def label_is_past(label):
    """True if a section label ('June 2026', 'Q2 2026 (est.)', 'H1 2026 (est.)') is fully in the past."""
    s = label.replace("(est.)", "").strip()
    m = re.match(r'^([A-Za-z]+)\s+(\d{4})$', s)
    if m and m.group(1) in MON:
        y, mo = int(m.group(2)), MON[m.group(1)]
        return (y, mo) < (TODAY.year, TODAY.month)
    m = re.match(r'^Q([1-4])\s+(\d{4})$', s)
    if m:
        y, endm = int(m.group(2)), int(m.group(1)) * 3
        return (y, endm) < (TODAY.year, TODAY.month)
    m = re.match(r'^H([12])\s+(\d{4})$', s)
    if m:
        y, endm = int(m.group(2)), int(m.group(1)) * 6
        return (y, endm) < (TODAY.year, TODAY.month)
    return False


def prune(html):
    dropped = []
    def repl(m):
        if label_is_past(m.group(1)):
            dropped.append(m.group(1).strip()); return ""
        return m.group(0)
    return BLOCK.sub(repl, html), dropped


def load_past_readouts():
    src = open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    arr, _ = json.JSONDecoder().raw_decode(src[src.find("["):])
    cur = TODAY.strftime("%Y-%m")
    out = []
    for r in arr:
        if r.get("type") != "Readout" or not r.get("t"):
            continue
        # THE EVENT DATE IS TRUTH, never the legacy dm month (audit 09-04: TYRA's row
        # was corrected to 2027 but a fossil dm=2026-08 kept rendering "Aug 2026" with
        # a -8% move -- a measured market reaction attached to an event that has not
        # happened). And a Reported row belongs in the confirmed section with its
        # outcome in words, never as an anonymous window move.
        if str(r.get("st", "")) == "Reported":
            continue
        ym = str(r.get("d") or "")[:7]
        if not re.match(r'^\d{4}-\d{2}$', ym):
            ym = str(r.get("dm") or "")
        if not re.match(r'^\d{4}-\d{2}$', ym) or ym >= cur:
            continue  # only fully-elapsed month windows
        d = r.get("_d") or {}
        out.append({"id": r.get("id"), "t": r["t"], "ym": ym,
                    "name": r.get("name") or r["t"], "url": r.get("url") or "",
                    "resolution": d.get("resolution") or {}, "registry": d.get("registry") or {},
                    "dp": r.get("dp") or "", "gw": str(d.get("guided_window") or ""),
                    "interim": _interim(d, r)})
    out.sort(key=lambda x: x["ym"], reverse=True)
    return out


def spark_label(text):
    """Design red team 2026-11-18 (change 12): a sparkline showed up or down by colour alone and said nothing to a screen
    reader. Each one is now an image with a name and a tooltip that state the move in words."""
    return f' role="img" aria-label="{text}"', f"<title>{text}</title>"


def move_words(pct):
    if pct is None or pct != pct or pct in (float("inf"), float("-inf")):   # None, NaN or infinite: no move
        return "change not available"
    r = round(pct)
    return "flat" if r == 0 else f"{'up' if r > 0 else 'down'} {abs(r)}%"


def spark(closes):
    cs = closes[-46:] if len(closes) > 46 else closes
    if len(cs) < 2:
        return "", None
    lo, hi = min(cs), max(cs); rng = (hi - lo) or 1.0; n = len(cs)
    pts = " ".join(f"{round(i*72/(n-1),1)},{round(19-(c-lo)/rng*18,1)}" for i, c in enumerate(cs))
    move = (cs[-1] / cs[0] - 1) * 100.0 if cs[0] else None
    color = "#46d17f" if (move is None or move >= 0) else "#ff7a72"
    attr, title = spark_label(f"Share price over {n} trading days around the readout: {move_words(move)}")
    svg = (f'<svg width="72" height="20" viewBox="0 0 72 20" style="flex:0 0 auto"{attr}>{title}'
           f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="1.4"/></svg>')
    return svg, move


def window_bounds(ym, first_ym=None):
    """Price window around a readout window: from 6 days before its first month to 6 days after its last month (ym)."""
    y, m = int(ym[:4]), int(ym[5:7])
    fy, fm = (int(first_ym[:4]), int(first_ym[5:7])) if first_ym else (y, m)
    start = dt.date(fy, fm, 1)
    end = (dt.date(y + (m == 12), (m % 12) + 1, 1) - dt.timedelta(days=1))
    return (start - dt.timedelta(days=6)).isoformat(), min(end + dt.timedelta(days=6), TODAY).isoformat()


def window_span(r):
    """(label, first month) of a passed readout window, at the precision the company gave it.

    2026-12-31 (year-turn check): from Jan 1, 2027 every company-guided "Q4 2026", "second half of 2026" or "2026"
    readout joins the passed list, keyed on its window's last month. The list printed each one as "Dec 2026", a month
    the company never named (CRISPR's "second half of 2026" CTX611 update, REGENXBIO's "Q4 2026" topline). A guided
    quarter, half or year window now prints as the company stated it, and its price move spans the whole window. The
    label is used only when the window's last month is the row's own month, so the row stays where it was listed."""
    ym, gw, dp = r["ym"], str(r.get("gw") or ""), r.get("dp")
    month = f"{MON3[int(ym[5:7]) - 1]} {ym[:4]}"
    q = re.match(r"^(\d{4})-Q([1-4])$", gw)
    h = re.match(r"^(\d{4})-H([12])$", gw)
    y = re.match(r"^(\d{4})$", gw)
    if dp in ("quarter", "year") and q and f"{q.group(1)}-{int(q.group(2)) * 3:02d}" == ym:
        return f"Q{q.group(2)} {q.group(1)}", f"{q.group(1)}-{int(q.group(2)) * 3 - 2:02d}"
    if dp in ("quarter", "year") and h and f"{h.group(1)}-{int(h.group(2)) * 6:02d}" == ym:
        return f"H{h.group(2)} {h.group(1)}", f"{h.group(1)}-{int(h.group(2)) * 6 - 5:02d}"
    if dp == "year" and y and f"{y.group(1)}-12" == ym:
        return y.group(1), f"{y.group(1)}-01"
    return month, ym


def _human_day(iso):
    """2026-01-08 -> Jan 8, 2026."""
    y, m, d = int(iso[:4]), int(iso[5:7]), int(iso[8:10])
    return f"{dt.date(y, m, d):%b} {d}, {y}"


def esc(s):
    return str(s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


MANUAL = os.path.join(HERE, "readout_reported_manual.json")


def load_confirmed():
    """Human-confirmed outcomes with a primary source -- the upgrade path this module's docstring
    promised ('a confirmed exact date + outcome later upgrades an entry') but which never had a
    store until ABCL635 reported early inside its guided Q3 window and needed one."""
    try:
        return json.load(open(MANUAL, encoding="utf-8")).get("reported", [])
    except Exception:
        return []


def build_section(readouts, key, limit):
    confirmed = load_confirmed()
    conf_ids = {c.get("id") for c in confirmed}
    # A confirmed entry replaces its own auto-logged window move; showing both would double-count.
    readouts = [r for r in readouts if r.get("id") not in conf_ids]

    crows = []
    for c in confirmed:
        mv = c.get("day_move_pct")
        d = str(c.get("reported_date") or "")
        rday = d        # the session whose close is the reaction (d, or the next session after a non-trading day)
        pc = None
        if mv is None and d:
            # self-healing: entry written before the close (or without prices) -- compute from
            # Polygon at build time; render honestly as pending until the day's bar exists.
            pc, dc = c.get("prior_close"), c.get("day_close")
            if c.get("released_after_close"):
                rday = "next"           # resolved to a dated session below once bars are read
            if key:
                start = (dt.date.fromisoformat(d) - dt.timedelta(days=9)).isoformat()
                # 2026-11-29 (live check): a release dated a Saturday or Sunday (MLYS Nov 8, ZYME Oct 24,
                # ALNY Nov 8) has no bar on its own date, so it said "reported today ... close pending" for
                # weeks. Its reaction is the first session after the release: fetch a few days past d.
                end = (dt.date.fromisoformat(d) + dt.timedelta(days=5)).isoformat()
                bars = poly_daily_dated(key, c.get("t", ""), start, end)
                # 2026-12-24 (red team, Incyte and Vertex Dec 21, released 4:30 and 4:02 PM EST): a release put out
                # after the 4:00 PM ET close moves the NEXT session. Its prior close is the release day's own close.
                ac = bool(c.get("released_after_close"))
                pcs = [cl for bd, cl in bars if (bd <= d if ac else bd < d)]
                if pcs:
                    pc = pcs[-1]
                if ac:
                    nxt = [bd for bd, _ in bars if bd > d]
                    rday = nxt[0] if nxt else "next"
                elif not any(bd == d for bd, _ in bars) and _day_bar_final(d):
                    nxt = [bd for bd, _ in bars if bd > d]
                    if nxt:
                        rday = nxt[0]
                dcs = [cl for bd, cl in bars if bd == rday]
                # Polygon returns TODAY'S IN-PROGRESS bar while the market is open -- on first
                # run this rendered an intraday +55.2% for AMLX under a label that says "close
                # reaction". Only accept the reported-day bar as final once the ET clock is past
                # the close (or the day is over). RULE 1: this machine is Pacific; decide in ET.
                if dcs and _day_bar_final(rday):
                    dc = dcs[-1]
            if pc and dc:
                mv = (dc / pc - 1) * 100.0
        # a weekend is named as such; a weekday with no bar (a holiday, a halt or a feed gap) is not called one
        why = ("released after the 4:00 PM ET close" if c.get("released_after_close")
               else "released on a weekend" if d and dt.date.fromisoformat(d).weekday() >= 5
               else "no session bar on the release date")
        oc = str(c.get("outcome", "")).lower()
        col = ("#46d17f" if (mv if mv is not None else (1 if oc == "positive" else -1)) >= 0
               else "#ff7a72")
        badge = ("&#10003; positive" if oc == "positive"
                 else "&#10007; negative" if oc == "negative" else esc(oc))
        stale = bool(d) and d < (dt.date.fromisoformat(_today_et()) - dt.timedelta(days=4)).isoformat()
        if mv is None and stale and (rday == d or not pc):
            # no close found and the release is more than a long weekend old: say so, never "reported
            # today". Within 4 days (a Sunday release on Monday morning, before any Monday bar) it stays
            # "close pending".
            tail = ('<div style="margin-left:auto;color:#7c93b6;font-size:12px">no price data</div>')
            sub = "no close found for the reaction session"
        elif mv is None:
            tail = ('<div style="margin-left:auto;color:#7c93b6;font-size:12px">close pending</div>')
            if rday == "next":
                sub = f"{why}; the next session's close is logged once its bar is final"
            elif rday != d:
                sub = f"{why}; the {esc(rday)} close is logged after the market close"
            elif d == _today_et():
                sub = "reported today; day-of close is logged after the market close"
            else:
                sub = "the reaction close is logged once the session's bar is final"
        else:
            tail = (f'<div style="margin-left:auto;font-weight:800;color:{col}">'
                    f'{"0.0" if round(mv, 1) == 0 else f"{mv:+.1f}"}%</div>')  # no signed zero (2026-12-25)
            sub = ("day-of close reaction, confirmed against the company release" if rday == d
                   else f"{why}; reaction is the {esc(rday)} close")
        crows.append(
            f'<a class="row" href="{esc(c.get("source_url") or "#")}" rel="nofollow" '
            f'style="display:flex;align-items:center;gap:12px;border-left:3px solid {col};'
            f'padding-left:9px">'
            f'<div style="min-width:150px"><div class="t">{esc(c.get("t",""))} &middot; '
            f'{esc(d)} <span style="color:{col};font-weight:700">{badge}</span></div>'
            f'<div class="d">{esc(c.get("drug",""))[:34]} &middot; {sub}</div></div>'
            f'{tail}</a>')

    rows = []
    for r in readouts[:limit]:
        win, first = window_span(r)
        s, e = window_bounds(r["ym"], first)
        svg, move = spark(poly_daily(key, r["t"], s, e))
        if move is None or move != move:
            mv = '<div style="margin-left:auto;color:#7c93b6;font-size:12px">no price data</div>'
        else:
            col = "#46d17f" if move >= 0 else "#ff7a72"
            mv = (f'<div style="margin-left:auto;font-weight:800;color:{col}">'
                  f'{"0" if round(move) == 0 else f"{move:+.0f}"}%</div>')
        href = esc(r["url"] or "#")
        # Audit 2026-10-11 section 2c: each passed window states what we found and when we looked.
        res, reg = r.get("resolution") or {}, r.get("registry") or {}
        ros = str(reg.get("overall_status") or "").upper()
        if res.get("state") == "sponsor_release" and res.get("date"):
            kind = "Company-posted presentation" if res.get("kind") == "presentation" else "Sponsor release"
            if res.get("kind") == "publication":  # 2026-12-31: a journal paper is not a company release (Alumis)
                kind = "Published paper"
            if is_tip(res):  # 2026-12-20: a trial-in-progress poster gives the study design only
                kind = TIP_LABEL + ", company release"
            found = (f'<span style="color:#46d17f">{kind} {esc(str(res["date"])[:10])}</span>')
            href = esc(res.get("url") or r["url"] or "#")
        elif res.get("state") == "company_stopped" and res.get("date"):
            found = f'<span style="color:#ff7a72">Stopped per company {esc(str(res["date"])[:10])}</span>'
            href = esc(res.get("url") or r["url"] or "#")
        elif ros in ("TERMINATED", "WITHDRAWN", "SUSPENDED"):
            found = f'<span style="color:#ff7a72">{ros.title()} per ClinicalTrials.gov</span>'
        elif res.get("state") == "no_topline" and res.get("checked"):
            # 2026-11-27: a day-dated row is a scheduled presentation, not a topline window.
            what = "Scheduled date passed; no company results release found" if r.get("dp") == "day" else "No topline found"
            found = (f'<span style="color:#a7bcd9">{what} as of {esc(str(res["checked"])[:10])}</span>')
        elif res.get("state") == "results_posted_registry" and res.get("date"):
            found = f'<span style="color:#a7bcd9">Results posted on ClinicalTrials.gov {esc(str(res["date"])[:10])}</span>'
        elif ros == "COMPLETED":
            found = '<span style="color:#a7bcd9">Trial completed per ClinicalTrials.gov; no sponsor result on record</span>'
        else:
            found = '<span style="color:#7c93b6">Window passed; not yet checked</span>'
        _ix = r.get("interim")
        if _ix:   # 2026-12-25: interim data released before the window closed (readout_interim)
            found = found[:-len("</span>")] + f'; interim data released {_human_day(_ix["date"])}</span>'
        row_html = (
            f'<a class="row" href="{href}" rel="nofollow" style="display:flex;align-items:center;gap:12px">'
            f'<div style="min-width:150px"><div class="t">{esc(r["t"])} &middot; {win}</div>'
            f'<div class="d">{esc(r["name"])[:60]} &middot; {found}</div></div>{svg}{mv}</a>')
        if _ix:   # the row is one link (to the result or the trial), so the interim release is linked beneath it
            row_html = (f'<div>{row_html}<div class="note" style="margin:-4px 0 8px 12px">Interim data released '
                        f'{_human_day(_ix["date"])}, before the window closed: <a href="{esc(_ix["url"])}" '
                        f'rel="nofollow">company release</a></div></div>')
        rows.append(row_html)
    if not rows and not crows:
        return ""
    conf_html = ""
    if crows:
        conf_html = ('<div class="mhead" style="color:#46d17f">Reported &amp; confirmed: day-of '
                     'stock reaction</div>'
                     '<div class="note" style="margin:-2px 0 8px">Outcome and date confirmed '
                     'against the company\'s own release (linked per row); reaction is the '
                     'split-adjusted close (FMP) vs the prior close. Facts only, not investment '
                     'advice.</div>'
                     f'<div class="grid">{"".join(crows)}</div>')
    return ('<div id="readout-results">' + conf_html +
            '<div class="mhead" style="color:#46d17f">Readout windows that have passed: what we found, and the stock move over the window</div>'
            '<div class="note" style="margin:-2px 0 8px">Each row states what we found for that readout: the '
            'sponsor\'s own results release where one exists (linked), the registry\'s status where the trial '
            'was terminated, or the date we last checked the sponsor\'s releases and ClinicalTrials.gov and '
            'found no topline. The figure is the stock\'s move across the estimated window (Polygon daily '
            'closes), not a statement about trial success. '
            '<a href="/methodology" style="color:#e3ba5e">Methodology</a>.</div>'
            f'<div class="grid">{"".join(rows)}</div></div><!--/readout-results-->')


def inject(html, section):
    if not section:
        return html
    if "<!--/readout-results-->" in html:
        return re.sub(r'<div id="readout-results">.*?<!--/readout-results-->', section, html, count=1, flags=re.S)
    i = html.find('<div class="mhead">')
    if i < 0:
        return html
    return html[:i] + section + html[i:]


def year_label(html):
    """The page's year label ("2026 Clinical Trial Readout Calendar" in the h1, breadcrumb, its BreadcrumbList and the
    og/twitter titles) is the Eastern year of the build. 2026-12-31 (year-turn check): it was a literal, so from
    Jan 1, 2027 the page headed "2026" above a lede covering January 2027 onward. The <title> carries no year."""
    yr = str(TODAY.year)
    html = re.sub(r'(<h1>)20\d\d( <span class="g">Clinical Trial Readout Calendar</span>)', r"\g<1>" + yr + r"\2", html)
    html = re.sub(r'(&rsaquo; )20\d\d( Clinical Trial Readout Calendar</div>)', r"\g<1>" + yr + r"\2", html)
    html = re.sub(r'("name":")20\d\d( Clinical Trial Readout Calendar",)', r"\g<1>" + yr + r"\2", html)
    html = re.sub(r'(<meta (?:property="og:title"|name="twitter:title") content=")20\d\d( Clinical Trial Readout Calendar \| pdufa\.bio")',
                  r"\g<1>" + yr + r"\2", html)
    return html


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--limit", type=int, default=160); a = ap.parse_args()
    html = open(PAGE, encoding="utf-8", errors="replace").read().replace("\x00", "")
    html, dropped = prune(html)
    key = load_key() or "price_source"   # 2026-11-10: prices come from price_source (FMP); no Polygon key needed
    readouts = load_past_readouts()
    section = build_section(readouts, key, a.limit)
    html = inject(html, section)
    html = year_label(html)
    print(f"pruned past sections: {dropped or 'none'}")
    print(f"logged {min(len(readouts), a.limit)} readout window-moves (of {len(readouts)} past) "
          f"| polygon={'yes' if key else 'NO KEY'}")
    if a.dry_run:
        print("DRY RUN -- not written."); return
    open(PAGE, "w", encoding="utf-8").write(html)
    print("wrote /readouts.")


if __name__ == "__main__":
    main()
