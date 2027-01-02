# -*- coding: utf-8 -*-
"""build_today_page.py -- /fda-decisions-today: what the FDA decided, freshly.

WHY (red team 2026-09-01, Part 4): a "today" query family emerged on BOTH Bing surfaces
before any page existed for it -- "fda approvals today pdufa" at 13.33% web CTR (position
3.77) and 28.57% AI-citation share. Demand proven on two independent surfaces, zero
competition. The audit proposed /today; that path is occupied by the legacy noindexed app
rewrite in vercel.json, so the page lives at /fda-decisions-today (the audit's alternate)
and nothing in the frozen nav changes -- in-page links carry it.

Honesty rules:
  - "today" is stated as an explicit as-of date, never implied;
  - on a day with no decision the page SAYS no decision was published today, then shows
    the most recent ones -- an empty day is a fact, not a gap to paper over;
  - every decision links its decision page (which carries the primary source);
  - upcoming rows come from the same dataset as the calendar, so the two cannot disagree.

Runs in CI daily after the decision fan-out; being date-driven, its content genuinely
changes every day, which is exactly the freshness signal the SERP already rewards us for.
"""
import datetime as dt
import html
import io
import json
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
BASE = "https://www.pdufa.bio"
MON = ["", "January", "February", "March", "April", "May", "June", "July", "August",
       "September", "October", "November", "December"]


def _cdn(n):
    """2026-10-04 red team: names were cut at 40-80 characters ("Jaypirca (pirtobrutinib) - previously un").
    One owner (drug_names.py) shortens to a complete unit instead."""
    import sys as _s
    _s.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from drug_names import clean_drug_name
    return clean_drug_name(str(n or "")) or str(n or "")


def _dname(r):
    """Row name with the approved brand in front (drug_names.display_name)."""
    import sys as _s
    _s.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from drug_names import display_name
    return display_name(r)


def _ann(r):
    """True when the sponsor's announcement is the only dated source (the FDA's action day is not on record)."""
    return bool((r.get("_d") or {}).get("decision_date_unsourced"))


_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def act_day(r):
    """The FDA's own action day where an FDA record holds it (_d.fda_action_date), else the row's dcd.

    2027-01-01 (OMW): this page dated every decision by dcd, the page key, which is often the sponsor's
    announcement day. "PRAX, December 15, 2026, CRL" while the FDA's letter (CRL_NDA221226_20261214) is dated
    December 14; TAK Entyvio (FDA December 18, announced December 21) and NVS Khondaya (FDA December 14, announced
    December 15) the same. A row dated only by the announcement (_ann) keeps its dcd and says "announced"."""
    fad = str((r.get("_d") or {}).get("fda_action_date") or "")[:10]
    if not _ann(r) and _ISO.match(fad):
        return fad
    return str(r.get("dcd") or "")[:10]


def announce_day(r):
    """The sponsor's announcement day: _d.announcement_date where held, else dcd (the page key)."""
    a = str((r.get("_d") or {}).get("announcement_date") or "")[:10]
    return a if _ISO.match(a) else str(r.get("dcd") or "")[:10]


def when_text(r):
    """Plain date words for a decided row: the FDA's day, with the announcement day in brackets where it differs;
    "announced <day>" where only the announcement dates the decision."""
    if _ann(r):
        return f"announced {pretty(r.get('dcd'))}"
    fad, ann = act_day(r), announce_day(r)
    if not ann or ann == fad:
        return pretty(fad)
    short_ann = pretty(ann).rsplit(",", 1)[0] if ann[:4] == fad[:4] else pretty(ann)   # the year once when it is one
    return f"{pretty(fad)} (announced {short_ann})"


def esc(s):
    return html.escape(str(s or "").strip())


def pretty(iso):
    try:
        d = dt.date.fromisoformat(str(iso)[:10])
        return f"{MON[d.month]} {d.day}, {d.year}"
    except Exception:
        return str(iso or "")


# shell shared with build_weekly_decisions.py (hoisted 2026-10-10)
CSS = ("*{box-sizing:border-box}body{margin:0;background:#02060d;color:#f2f6fc;"
       "font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,"
       "Arial,sans-serif;line-height:1.55}a{color:#6fb6ff;text-decoration:none}"
       "a:hover{text-decoration:underline}.wrap{max-width:820px;margin:0 auto;"
       "padding:22px 18px 60px}.top{display:flex;align-items:center;"
       "justify-content:space-between;border-bottom:1px solid #1a3358;"
       "padding-bottom:12px}.brand{font-size:19px;font-weight:800}"
       ".brand b{color:#e3ba5e}.nav a{color:#a7bcd9;font-size:13px;margin-left:14px}"
       "h1{font-size:27px;line-height:1.18;margin:10px 0 6px}h1 .g{color:#e3ba5e}"
       "h2{font-size:18px;color:#e3ba5e;margin:26px 0 8px}"
       ".sub{color:#a7bcd9;font-size:15px;margin:6px 0 14px}"
       ".grid{display:grid;grid-template-columns:1fr 1fr;gap:10px}"
       "@media(max-width:560px){.grid{grid-template-columns:1fr}}"
       ".row{display:block;background:#0c1d38;border:1px solid #1a3358;"
       "border-radius:10px;padding:11px 13px;color:#f2f6fc}"
       ".row:hover{border-color:#2a496f;text-decoration:none}.row .t{font-weight:800}"
       ".row .d{font-size:12.5px;color:#a7bcd9}"
       "footer{border-top:1px solid #1a3358;margin-top:34px;padding-top:16px;"
       "font-size:11.5px;color:#94a9c9;line-height:1.6}footer b{color:#a7bcd9}")

NAV = ('<div class="top"><a class="brand" href="/">pdufa<b>.bio</b></a>'
       '<div class="nav"><!--NAVC:BEGIN--><!--NAVC:END--></div></div>')




def fda_record_rows(start_iso, end_iso, rows, esc, pretty):
    """Section HTML listing decision-class Drugs@FDA approvals in the range that no tracked dataset row covers
    (audit 2026-10-14: an answer to "what did the FDA approve this week" built from us was incomplete). Where
    pdufa.bio has a decision page for the action (a /fda-decision/{TK}-{date} page within 3 days whose title
    names the brand) the row links it; otherwise it links the FDA's letter or Drugs@FDA record."""
    import datetime as _dt
    import glob as _glob
    import re as _re
    import fda_week_actions as F
    acts, fetched = F.actions(start_iso, end_iso)
    extra = sorted(F.not_on_calendar(acts, rows), key=lambda x: (x["date"], x["brand"]))
    if not extra:
        return "", 0, []
    site = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pdufa_site_src", "fda-decision")
    pages = []
    for p in _glob.glob(os.path.join(site, "*", "index.html")):
        slug = os.path.basename(os.path.dirname(p))
        m = _re.match(r"[A-Z]{1,6}-(\d{4}-\d{2}-\d{2})$", slug)
        if not m:
            continue
        try:
            t = _re.search(r"<title>(.*?)</title>", io.open(p, encoding="utf-8", errors="replace").read(), _re.S)
        except OSError:
            continue
        pages.append((slug, m.group(1), (t.group(1) if t else "").lower()))
    out = []
    for x in extra:
        what = x["brand"] or x["ingredient"] or x["app"]
        kind = ("new application" if x["type"] == "ORIG" else "new indication (efficacy supplement)")
        first = (x["brand"] or x["ingredient"]).lower().split()[0] if (x["brand"] or x["ingredient"]) else ""
        ours = next((s for s, d, t in pages if first and first in t
                     and abs((_dt.date.fromisoformat(d) - _dt.date.fromisoformat(x["date"])).days) <= 3), None)
        href = f"/fda-decision/{ours}" if ours else (x["letter"] or x["overview"])
        rel = "" if ours else ' rel="nofollow noopener"'
        src_word = "our decision page" if ours else ("FDA approval letter" if x["letter"] else "Drugs@FDA record")
        out.append(f'<a class="row" href="{esc(href)}"{rel}><div class="t">{esc(pretty(x["date"]))} &middot; '
                   f'{esc(what)} <span style="color:#46d17f;font-weight:700">&#10003; Approved</span></div>'
                   f'<div class="d">{esc(x["sponsor"].title())} &middot; {esc(x["app"][:3] + " " + x["app"][3:])}'
                   f'{(" S-" + x["number"]) if x["type"] == "SUPPL" else ""} &middot; {esc(kind)}'
                   f'{" &middot; " + esc(x["ingredient"].lower()) if x["ingredient"] and x["brand"] else ""}'
                   f' &middot; {src_word}</div></a>')
    note = ('<p class="sub" style="margin:-2px 0 8px">Original NDA/BLA approvals and new-indication supplements recorded in '
            'Drugs@FDA (openFDA) that are not goal dates on our calendar, by the FDA&#x27;s own action date. openFDA posts '
            'records a few days after the action, and CBER products (vaccines, cell and gene therapies) are not in '
            'Drugs@FDA.</p>')
    return note + '<div class="grid">' + "".join(out) + "</div>", len(extra), extra



def announced_miss_note(row):
    """2026-11-21 (Savara): when the sponsor has said the FDA will not act by the goal date (_goal_date_passed.json,
    hand-verified, sourced), a sentence naming that goal date as the next decision says so."""
    try:
        import json as _j
        led = _j.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "_goal_date_passed.json"),
                           encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return ""
    url = str(row.get("url") or "").rstrip("/")
    for e in led.get("passed", []):
        if e.get("announced_miss_date") and url == "/pdufa/" + str(e.get("slug")):
            who = str(row.get("company") or row.get("t") or "The sponsor").split(",")[0].replace(" Inc.", "").strip()
            return f" {who} said on {pretty(e['announced_miss_date'])} that the FDA will not act by that date."
    return ""

def _short_product(n):
    """The product alone for a 158-character snippet: no indication, no generic names if it is long."""
    d = re.split(r":\s| - ", _cdn(n))[0].strip()
    if len(d) > 40:
        d = re.sub(r"\s*\([^)]*\)", "", d).strip()
    return d if 0 < len(d) <= 40 else ""


def _short_date(iso):
    d = dt.date.fromisoformat(str(iso)[:10])
    return f"{MON[d.month][:3]} {d.day}"


def snippet_desc(dec_today, newest, nxt, tiso, limit=158):
    """Search snippet that answers the query itself (2026-12-16, OMW 7).

    Bing 3 months to Dec 14: this page sat at position 1.1 for "fda approves pdufa today" (51 impressions) and 1.0 for
    "fda approves today pdufa", with 0 clicks, under a description that named no decision. The snippet now says what
    the FDA last decided and the next scheduled date, from the same rows the page lists. Anything unreadable drops out.
    """
    def verb(r):
        oc = str(r.get("oc") or "")
        v = {"Approved": "approved", "CRL": "received a CRL"}.get(oc, "")
        if v and _ann(r):
            v = {"Approved": "approval announced", "CRL": "CRL announced"}[oc]
        return v

    lead = ""
    if dec_today:
        r = dec_today[0]
        prod, v = _short_product(_dname(r)), verb(r)
        if prod and v:
            more = f" (+{len(dec_today) - 1} more)" if len(dec_today) > 1 else ""
            lead = f"Decided today, {pretty(tiso)}: {r.get('t')} {prod} {v}{more}."
    elif newest:
        prod, v = _short_product(_dname(newest)), verb(newest)
        if prod and v:
            lead = f"Latest: {newest.get('t')} {prod} {v} {pretty(act_day(newest))}."
    nx = ""
    if nxt:
        prod = _short_product(nxt.get("name"))
        if prod:
            nx = f" Next PDUFA date: {nxt.get('t')} {prod}, {_short_date(nxt.get('d'))}."
    tails = [" FDA decisions today and this week, with sources. Updated daily.",
             " Updated daily, with sources.", ""]
    for body in (lead + nx, lead):
        if not body:
            continue
        for t in tails:
            if len((body + t).strip()) <= limit:
                return (body + t).strip()
    return (f"What the FDA decided today and this week, with primary sources, plus the "
            f"next scheduled PDUFA dates. Updated daily; as of {pretty(tiso)}.")


def main():
    src = io.open(os.path.join(SITE, "api", "v1", "dataset.mjs"), encoding="utf-8",
                  errors="replace").read().replace("\x00", "")
    rows = json.loads(src[src.index("["):src.rindex("]") + 1])
    # Audit 2026-10-13 P1 (RULE 1): every nightly build lands 20:00-21:30 Eastern, after midnight UTC,
    # so dt.date.today() on the runner stamped this page one day ahead for four hours every night
    # ("published today, October 14" served at 22:20 Eastern on October 13). The Eastern calendar day
    # from site_dates is the only clock a page may call "today".
    sys.path.insert(0, HERE)
    from site_dates import eastern_today
    today = eastern_today()
    tiso = today.isoformat()

    dec = [r for r in rows if r.get("type") == "PDUFA"
           and str(r.get("st", "")).lower() == "decided" and r.get("dcd")]
    # 2027-01-01 (OMW): listed, counted and dated by the FDA's action day (act_day), as the week page is; a decision
    # the sponsor announced today for an FDA action on an earlier day is not one the FDA "decided today".
    dec.sort(key=lambda r: (act_day(r), str(r.get("dcd"))), reverse=True)
    dec_today = [r for r in dec if act_day(r) == tiso]
    week_ago = (today - dt.timedelta(days=7)).isoformat()
    dec_week = [r for r in dec if week_ago <= act_day(r) <= tiso]
    recent = dec[:8]

    up = [r for r in rows if r.get("type") == "PDUFA"
          and str(r.get("st", "")).lower() not in ("decided", "withdrawn")
          and r.get("dp") == "day" and str(r.get("d", "")) >= tiso]
    up.sort(key=lambda r: str(r.get("d")))
    up_next = up[:8]

    def dec_row(r):
        tk, d = esc(r.get("t")), str(r.get("dcd"))
        oc = str(r.get("oc") or "Decided")
        col, icon = ("#7ee2a0", "&#10003;") if oc == "Approved" else ("#ff8a8a", "&#10007;")
        return (f'<a class="row" href="/fda-decision/{tk}-{d}">'
                f'<div class="t">{tk} &middot; {esc(when_text(r))} '
                f'<span style="color:{col};font-weight:700">{icon} {esc(oc)}</span></div>'
                f'<div class="d">{esc(_dname(r))}</div></a>')

    def up_row(r):
        tk, d = esc(r.get("t")), str(r.get("d"))
        days = (dt.date.fromisoformat(d) - today).days
        when = "today" if days == 0 else ("tomorrow" if days == 1 else f"in {days} days")
        # the event's own page when the row links one (change 4: one page per event); else the ticker's /pdufa/ page
        u = str(r.get("url") or "").split("#")[0].rstrip("/")
        own = u if (re.match(r"^/pdufa/[A-Za-z0-9.\-]+$", u) and
                    os.path.exists(os.path.join(SITE, *u.strip("/").split("/"), "index.html"))) else f"/pdufa/{tk}"
        return (f'<a class="row" href="{esc(own)}">'
                f'<div class="t">{tk} &middot; {pretty(d)} <span style="color:#e3ba5e">'
                f'{when}</span></div>'
                f'<div class="d">{esc(_dname(r))}</div></a>')

    if dec_today:
        lede = (f"The FDA decided {len(dec_today)} tracked application"
                f"{'s' if len(dec_today) != 1 else ''} today, {pretty(tiso)}: "
                + "; ".join(f"{r.get('t')} ({r.get('oc')}{', announced by the sponsor' if _ann(r) else ''})"
                            for r in dec_today)
                + ". Each links its decision page and primary source below.")
    else:
        newest = dec[0] if dec else None
        lede = (f"No FDA decision on a tracked application is dated today, "
                f"{pretty(tiso)}. The most recent was "
                + (f"{newest.get('t')}'s {_dname(newest)} "
                   f"({newest.get('oc')}{', announced by the sponsor' if _ann(newest) else ''}) on "
                   f"{when_text(newest).replace('announced ', '', 1) if _ann(newest) else when_text(newest)}. "
                   if newest else "")
                + "Decisions from the past week and the next scheduled dates are below.")

    nxt = up_next[0] if up_next else None
    qa = [("What did the FDA approve today?",
           lede),
          ("When is the next FDA decision?",
           (f"The next scheduled FDA decision: {__import__('goal_wording').expected_by(nxt)['who']} expects one on "
            f"{nxt.get('t')}'s {_cdn(nxt.get('name'))} by {pretty(nxt.get('d'))}; it has not called that day a PDUFA "
            f"goal date." if nxt and __import__('goal_wording').expected_by(nxt) else
            f"The next scheduled PDUFA date is {nxt.get('t')}'s "
            f"{_cdn(nxt.get('name'))} on {pretty(nxt.get('d'))}." + announced_miss_note(nxt)
            if nxt else "No day-precision PDUFA date is currently scheduled.")
           + " The FDA can act before a goal date; in this archive's sourced 2026 "
             "decisions, more came early than late."),
          ("How current is this page?",
           f"Rebuilt {pretty(tiso)} from the same dataset that drives the calendar and "
           f"the decisions archive; each decision links its own page, which names the FDA "
           f"notice, SEC filing or company release it came from, or says plainly that it has none.")]
    title = "FDA Decisions Today: PDUFA Approvals & CRLs, Updated Daily | pdufa.bio"
    desc = snippet_desc(dec_today, dec[0] if dec else None,
                        next((r for r in up_next if not announced_miss_note(r)), None), tiso)

    body = [f'<div class="bc" style="font-size:12px;color:#94a9c9;margin:16px 0 4px">'
            f'<a href="/" style="color:#94a9c9">Home</a> &rsaquo; FDA decisions today</div>'
            f'<h1>FDA decisions <span class="g">today</span></h1>'
            f'<div class="sub">{esc(lede)}</div>']
    if dec_today:
        body.append(f'<h2>Decided today ({len(dec_today)})</h2><div class="grid">'
                    + "".join(dec_row(r) for r in dec_today) + "</div>")
    if dec_week:
        label = "This week" if dec_today else "Decided in the past week"
        shown = [r for r in dec_week if r not in dec_today]
        if shown:
            body.append(f'<h2>{label} ({len(shown)})</h2><div class="grid">'
                        + "".join(dec_row(r) for r in shown) + "</div>")
    rec_html, n_rec, _rec = fda_record_rows(week_ago, tiso, rows, esc, pretty)
    if n_rec:
        body.append(f'<h2>Other FDA approvals recorded in the past week ({n_rec})</h2>' + rec_html)
    if not dec_week and recent:
        body.append(f'<h2>Most recent decisions</h2><div class="grid">'
                    + "".join(dec_row(r) for r in recent) + "</div>")
    # 2026-12-31 (search thread): "fda approvals today" and "fda approval <day>" ask what the FDA approved on a day, and on
    # a quiet day this page named only tracked decisions. The latest FDA action days, in sentences with whole dates.
    import approval_days as A
    fda_days = list(A.days((today - dt.timedelta(days=45)).isoformat(), tiso, today=today).items())[:7]
    if fda_days:
        last = fda_days[0]
        qa.insert(1, ("What did the FDA approve most recently?",
                      "The latest FDA action day in the records read so far is " + A.long_day(last[0]) + ". "
                      + A.text(A.sentence(*last, link=False))))
        body.append('<h2>FDA drug approvals by date, latest first</h2>'
                    f'<p class="sub"><b>{esc(qa[1][0])}</b> {esc(qa[1][1])}</p>'
                    + "".join(f'<p>{A.sentence(iso, its)}</p>' for iso, its in fda_days[1:])
                    + A.announced_html(A.announced_only((today - dt.timedelta(days=45)).isoformat(), tiso))
                    + f'<p class="sub">{esc(A.NOTE)} <a href="/fda-approvals">Every month</a>.</p>')
    if up_next:
        body.append(f'<h2>Next scheduled PDUFA dates</h2><div class="grid">'
                    + "".join(up_row(r) for r in up_next) + "</div>")
    # 2026-12-31 (year-turn check): the year was a literal 2026; no year now, since /calendar can still be headed 2026.
    body.append(f'<p><a href="/calendar">Every upcoming FDA decision date on the '
                'PDUFA calendar</a> &middot; <a href="/decisions">the full decisions '
                'archive</a></p>')

    faq_ld = ('<script type="application/ld+json">' + json.dumps(
        {"@context": "https://schema.org", "@type": "FAQPage",
         "url": f"{BASE}/fda-decisions-today",
         "mainEntity": [{"@type": "Question", "name": q,
                         "acceptedAnswer": {"@type": "Answer", "text": a}}
                        for q, a in qa]}, separators=(",", ":")) + "</script>")

    doc = (f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
           f'<meta name="viewport" content="width=device-width,initial-scale=1,'
           f'viewport-fit=cover"><title>{esc(title)}</title>'
           f'<meta name="description" content="{esc(desc)}">'
           f'<link rel="canonical" href="{BASE}/fda-decisions-today">'
           f'<meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large">'
           f'<meta name="theme-color" content="#02060d">'
           f'<meta property="og:type" content="website">'
           f'<meta property="og:site_name" content="pdufa.bio">'
           f'<meta property="og:url" content="{BASE}/fda-decisions-today">'
           f'<meta property="og:title" content="{esc(title)}">'
           f'<meta property="og:description" content="{esc(desc)}">{faq_ld}'
           f'<style>{CSS}</style></head><body><div class="wrap">{NAV}'
           + "".join(body) + "</div></body></html>")

    doc = doc.replace("</div></body></html>",
                      '<p class="sub">Week view: <a href="/fda-approval-decisions-this-week">FDA approval decisions this week</a>, '
                      'decided and pending, dated. Month view: <a href="/fda-this-month">this month</a>.</p></div></body></html>', 1)
    out = os.path.join(SITE, "fda-decisions-today", "index.html")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    io.open(out, "w", encoding="utf-8").write(doc)
    print(f"/fda-decisions-today: {len(dec_today)} today, {len(dec_week)} this week, "
          f"{len(up_next)} next scheduled; as of {tiso}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
