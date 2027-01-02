# -*- coding: utf-8 -*-
"""build_follow.py -- "Follow a ticker" calendar feeds and the "What's next" block (2026-12-20).

David, 2026-12-20: "Red team the conversion and return hooks we gotta work on clicks and conversions ... Find the best
way and implement". The red team picked return hooks that need no sign-up, no stored personal data and no outside
account:

  /calendar/ticker/{T}.ics   one subscribable feed per ticker: every dated catalyst pdufa.bio holds for that ticker
                             (PDUFA goal dates with their FDA outcome, readouts, conference presentations, advisory
                             committees), the same entries as /calendar/pdufa.ics and /calendar.ics. A subscriber's
                             calendar picks up a new date, a moved date or the FDA outcome when it next refreshes.
                             A feed is never deleted once written (a subscriber's URL must keep working); a ticker
                             with nothing dated left keeps a valid, empty calendar.
  "Follow {T}" strip          on each /ticker hub and each /pdufa event page (marker <!--FOLLOW:B--> ... <!--FOLLOW:E-->).
  "What's next" block         on each /fda-decision page, where outcome searches land: the ticker's next dated
                             catalysts, the Follow strip, and the next FDA goal dates on the calendar, so the reader
                             has somewhere to go after the outcome.

Every link in the blocks carries data-fw, and one small listener sends a GA4 "calendar_follow" or "whats_next_click"
event (no personal data; GA4 is already on every page, see /privacy).

Facts only: dates, drugs and links, no prices, odds or run-up figures. Dates are on the US Eastern calendar.
tests/test_follow.py recomputes every block and feed.

    python build_follow.py [--dry-run]
"""
import argparse
import datetime as dt
import glob
import html
import io
import json
import os
import re
import sys
import urllib.parse

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # noqa: BLE001
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
sys.path.insert(0, HERE)
import build_upcoming_csv as U  # noqa: E402
import build_pdufa_ics as P  # noqa: E402
import build_calendar_feed as F  # noqa: E402
import ics_seq  # noqa: E402

BASE = "https://www.pdufa.bio"
FEED_DIR = os.path.join(SITE, "calendar", "ticker")
B, E = "<!--FOLLOW:B-->", "<!--FOLLOW:E-->"
STRIP = re.compile(re.escape(B) + ".*?" + re.escape(E), re.S)
TICKER = re.compile(r"^[A-Z0-9][A-Z0-9.]{0,9}$")
DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
CLOSED = {"decided", "reported", "ended", "held", "withdrawn"}
TYPE_LABEL = {"PDUFA": "FDA decision (PDUFA)", "Readout": "Readout", "Conference": "Conference",
              "AdComm": "Advisory committee"}
NEXT_TICKER, NEXT_SITE = 4, 3

# 2026-12-20 (red team): /developers lists "Subscribable .ics calendar feeds, filtered to your tickers" as a Pro
# feature, so free per-ticker feeds wait for David's yes. Off: no /calendar/ticker feed is written or linked; the blocks
# offer the free all-PDUFA feed (/calendar/pdufa.ics) instead. 2026-12-21 David: "Make them free" -- on; /developers' Pro
# list now sells only the keyed multi-ticker /api/v1/calendar.ics, and vercel.json serves /calendar/ticker/:file as
# text/calendar.
TICKER_FEEDS = True

# America/New_York, the US rules in force since 2007. Every feed carries it, so a feed with no dated entry left is
# still a calendar with one component, as RFC 5545 requires.
VTIMEZONE = ["BEGIN:VTIMEZONE", "TZID:America/New_York",
             "BEGIN:DAYLIGHT", "TZOFFSETFROM:-0500", "TZOFFSETTO:-0400", "TZNAME:EDT", "DTSTART:20070311T020000",
             "RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=2SU", "END:DAYLIGHT",
             "BEGIN:STANDARD", "TZOFFSETFROM:-0400", "TZOFFSETTO:-0500", "TZNAME:EST", "DTSTART:20071104T020000",
             "RRULE:FREQ=YEARLY;BYMONTH=11;BYDAY=1SU", "END:STANDARD", "END:VTIMEZONE"]


def feed_path(t):
    return f"/calendar/ticker/{t}.ics"


def webcal(t):
    return "webcal://www.pdufa.bio" + feed_path(t)


def google_sub(t):
    return "https://calendar.google.com/calendar/r?cid=" + urllib.parse.quote(webcal(t), safe="")


def row_stamp(r):
    """DTSTAMP from the row's own last change, so an unchanged ticker writes an unchanged file."""
    ua = str(r.get("ua") or "")
    if re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$", ua):
        return ua.replace("-", "").replace(":", "")
    d = str(r.get("d") or "")[:10]
    return d.replace("-", "") + "T000000Z" if DAY.match(d) else "20260101T000000Z"


def redirects():
    """Exact-path redirects in vercel.json (/ticker/SLS -> /sls), so a link never goes through one."""
    try:
        cfg = json.load(io.open(os.path.join(SITE, "vercel.json"), encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}
    out = {}
    for r in cfg.get("redirects") or []:
        s, d = str(r.get("source") or ""), str(r.get("destination") or "")
        if s.startswith("/") and ":" not in s and "(" not in s and "*" not in s:
            out.setdefault(s, d)
    return out


def page_exists(u):
    if not u.startswith("/") or "?" in u or "#" in u:
        return False
    p = os.path.join(SITE, u.strip("/"))
    return os.path.isfile(os.path.join(p, "index.html")) or os.path.isfile(p + ".html")


def hub_tickers():
    out = set()
    for d in glob.glob(os.path.join(SITE, "ticker", "*", "index.html")):
        t = os.path.basename(os.path.dirname(d))
        if TICKER.match(t):
            out.add(t)
    return out


def feed_events(rows, today_et):
    """{ticker: [(sort key, VEVENT lines)]} for every row the two site feeds carry."""
    out = {}
    seen = set()
    # PDUFA entries exactly as /calendar/pdufa.ics writes them (same UID, same notes, outcome once decided);
    # a decision shared by co-sponsors goes in each sponsor's feed
    for r, kind, partners in P.grouped(P.selected(rows, today_et)):
        u = P.uid(r, seen)
        lines, s, _end, _summary, _notes = P.event(r, kind, today_et, u, partners)
        for t in {str(x.get("t") or "").upper() for x in [r, *partners]}:
            if TICKER.match(t):
                out.setdefault(t, []).append(((s.isoformat(), u), lines))
    # readouts, conferences and advisory committees as /calendar.ics writes them
    # US Eastern, as the blocks and the PDUFA entries (red team: the UTC date runs a day ahead from 7 pm ET)
    cutoff = today_et - dt.timedelta(days=F.BACKFILL_DAYS)
    for r in rows:
        if r.get("type") == "PDUFA":
            continue
        t = str(r.get("t") or "").upper()
        if not TICKER.match(t):
            continue
        lines = F.row_event(r, today_et, cutoff, "", row_stamp(r))
        if lines:
            start = next((x.split(":", 1)[1] for x in lines if x.startswith("DTSTART")), "")
            out.setdefault(t, []).append(((start, str(r.get("id") or "")), lines))
    return out


def company_of(rows):
    names = {}
    for r in rows:
        t, c = str(r.get("t") or "").upper(), str(r.get("company") or "").strip()
        if t and c and t not in names:
            names[t] = c
    return names


def feed_text(t, company, events, hub="", prev=None):
    """The feed for ticker t. 2027-01-02 (OMW): each event's SEQUENCE and LAST-MODIFIED come from the published feed
    (ics_seq.py; `prev` defaults to the file already at /calendar/ticker/{t}.ics), so a changed entry's SEQUENCE rises
    by one and an ordinary rebuild changes neither."""
    if prev is None:
        prev = ics_seq.previous(os.path.join(FEED_DIR, t + ".ics"))
    who = f"{company} ({t})" if company else t
    hub = hub or f"/ticker/{t}"
    L = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//pdufa.bio//ticker catalysts//EN", "CALSCALE:GREGORIAN",
         "METHOD:PUBLISH", f"X-WR-CALNAME:{F.esc(t + ' catalysts (pdufa.bio)')}",
         "X-WR-CALDESC:" + F.esc(f"Dated catalysts pdufa.bio holds for {who}: FDA PDUFA goal dates and their "
                                 f"outcomes, readouts, conference presentations and advisory committees. Refreshed "
                                 f"daily. All-day on the US Eastern date; an entry spanning a month or quarter is "
                                 f"known only to that window. Each entry links its source. Facts only, not "
                                 f"investment advice. {BASE}{hub}"),
         "X-WR-TIMEZONE:America/New_York", "REFRESH-INTERVAL;VALUE=DURATION:PT12H", "X-PUBLISHED-TTL:PT12H"]
    L += VTIMEZONE
    for _k, lines in sorted(events, key=lambda x: x[0]):
        L += ics_seq.stamp(lines, prev, P.STAMP)
    L.append("END:VCALENDAR")
    return "\r\n".join(F.fold(x) for x in L) + "\r\n"


# ------------------------------------------------------------------ page blocks

CSS = (".pdfw{margin:12px 0;display:flex;gap:8px;align-items:center;flex-wrap:wrap;font-size:13px}"
       ".pdfw a{display:inline-flex;align-items:center;min-height:32px;padding:5px 11px;border:1px solid #3a5a85;"
       "border-radius:6px;color:inherit;text-decoration:none}"
       ".pdfw a.pdfw-p{border-color:#e3ba5e;color:#e3ba5e;font-weight:600}"
       ".pdfw a:focus-visible,.pdfw-s a:focus-visible{outline:2px solid currentColor;outline-offset:2px}"
       ".pdfw-n{flex-basis:100%;font-size:12.5px;color:#a7bcd9}"
       ".pdfw-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}"
       ".pdfw-s{max-width:820px;margin:24px auto 0;padding:14px 16px;border:1px solid #2a4366;border-radius:10px}"
       ".pdfw-s h2{font-size:17px;margin:0 0 8px}.pdfw-s h3{font-size:14.5px;margin:14px 0 6px}"
       ".pdfw-l{list-style:none;margin:0;padding:0}.pdfw-l li{margin:0 0 6px;font-size:14px;line-height:1.45}"
       ".pdfw-l a{color:#e3ba5e}.pdfw-d{color:#a7bcd9}.pdfw-m{font-size:13px;color:#a7bcd9;margin:8px 0 0}"
       ".pdfw-m a{color:#e3ba5e}")

# GA4 is on every page (inject_analytics.py). One delegated listener; only the kind of link, the ticker and the page
# type are sent. The Add to calendar block on /pdufa pages (build_pdufa_ics.py) is counted by the same listener.
JS = ("<script>(function(){if(window.__pdfw)return;window.__pdfw=1;document.addEventListener('click',function(e){"
      "var a=e.target&&e.target.closest?e.target.closest('a[data-fw],.icsb a'):null;if(!a||typeof gtag!=='function')"
      "return;var k=a.getAttribute('data-fw');var h=a.getAttribute('href')||'';if(!k){k=/event\\.ics$/.test(h)?"
      "'event_ics':/calendar\\/r\\?cid=/.test(h)?'all_google':/^webcal:/.test(h)?'all_webcal':'event_google';}"
      "var p=location.pathname.split('/')[1]||'home';var n=/^next_/.test(k)?'whats_next_click':/_email$/.test(k)?'alerts_click':'calendar_follow';"
      "gtag('event',n,{follow_kind:k,ticker:a.getAttribute('data-t')||'',page_type:p});},true);})();</script>")


def strip_html(s):
    return html.escape(str(s or "").strip())


def follow_strip(t, company):
    nt = '<span class="pdfw-sr"> (opens in a new tab)</span>'
    te = html.escape(t)
    note = (f"Calendar feeds are free, with no sign-up. {te}'s catalysts on pdufa.bio with a day, month or quarter (FDA goal dates and "
            f"outcomes, readouts, conferences) appear in your calendar and stay current when a date moves or a decision "
            f"comes in; one known only to a year is added once a month or day is announced. Calendar apps refresh "
            f"subscriptions on their own schedule, and Google can take a day or longer.")
    return (f'<div class="pdfw" id="follow" role="group" aria-label="Follow {te} catalysts in a calendar">'
            f'<span>Follow {te}:</span>'
            f'<a class="pdfw-p" href="{html.escape(webcal(t))}" data-fw="ticker_webcal" data-t="{te}">'
            f'Follow {te} in Apple or Outlook</a>'
            f'<a href="{html.escape(google_sub(t))}" rel="noopener nofollow" target="_blank" data-fw="ticker_google" '
            f'data-t="{te}">Follow {te} in Google Calendar{nt}</a>'
            f'<a href="{BASE}{feed_path(t)}" type="text/calendar" data-fw="ticker_https" data-t="{te}">'
            f'Feed link (to paste in any calendar)</a>'
            + (f'<a href="/alerts?t={te}" data-fw="ticker_email" data-t="{te}">Email me {te} FDA decisions</a>'
               if alerts_open() and t in EMAILABLE else '')
            + f'<span class="pdfw-n">{note}</span></div>')


# Tickers with an upcoming FDA goal date: the only ones whose Follow strip offers decision emails, since the sender
# mails what the news watch posts for the goal dates coming up soonest (2026-12-22 red team). Set in main().
EMAILABLE = set()


def alerts_open():
    """Public email alerts are open (alerts_launch.json, build_alerts_pages.py): the strip offers them too."""
    try:
        import build_alerts_pages as A
        return A.is_open()
    except Exception:  # noqa: BLE001
        return False


def pdufa_strip():
    """Without per-ticker feeds: the free feed of every PDUFA goal date and its outcome (build_pdufa_ics.py)."""
    nt = '<span class="pdfw-sr"> (opens in a new tab)</span>'
    note = ("Free, no sign-up. Every FDA goal date pdufa.bio tracks, with the outcome once the FDA decides, kept "
            "current when a date moves. Calendar apps refresh subscriptions on their own schedule, and Google can take "
            "a day or longer.")
    return ('<div class="pdfw" role="group" aria-label="Get FDA goal dates in a calendar">'
            '<span>FDA decisions in your calendar:</span>'
            f'<a class="pdfw-p" href="webcal://www.pdufa.bio{P.FEED_PATH}" data-fw="all_webcal">'
            'Subscribe in Apple or Outlook</a>'
            f'<a href="{html.escape(P.GCID)}" rel="noopener nofollow" target="_blank" data-fw="all_google">'
            f'Subscribe in Google Calendar{nt}</a>'
            f'<a href="{BASE}{P.FEED_PATH}" type="text/calendar" data-fw="all_https">Feed link (to paste in any '
            f'calendar)</a><span class="pdfw-n">{note}</span></div>')


def strip_for(t, company):
    return follow_strip(t, company) if TICKER_FEEDS else pdufa_strip()


def when_label(r):
    d, dp = str(r.get("d") or "")[:10], r.get("dp") or "day"
    return P.human_day(d) if dp == "day" else U.window_label(d, dp)


def row_end(r):
    d, dp = str(r.get("d") or "")[:10], r.get("dp") or "day"
    if not DAY.match(d):
        return None
    if dp == "day":
        return dt.date.fromisoformat(d)
    if dp in ("month", "quarter", "year"):
        return U.window_end(d, dp)   # a year-only guidance is listed as the year, the way the hubs list it
    return None


def is_next(r, today):
    st = str(r.get("st") or "").strip().lower()
    if st in CLOSED or r.get("oc"):
        return False
    if r.get("type") == "PDUFA" and st not in U.OPEN:
        return False
    if r.get("type") == "PDUFA" and str((r.get("_d") or {}).get("goal_date") or "").strip().lower() == "not announced":
        return False
    end = row_end(r)
    return bool(end and end >= today)


def link_for(r, t, redir, hubs):
    u = str(r.get("url") or "")
    u = redir.get(u, u)
    if page_exists(u):
        return u
    hub = redir.get(f"/ticker/{t}", f"/ticker/{t}")
    return hub if t in hubs and page_exists(hub) else ""


def item(r, t, redir, hubs, kind, show_ticker=False):
    name = P.drug_label(r) if r.get("type") == "PDUFA" else str(r.get("name") or "").strip()
    if len(name) > 110:
        name = name[:107].rstrip() + "..."
    typ = TYPE_LABEL.get(r.get("type"), str(r.get("type") or "Catalyst"))
    lead = f"{html.escape(t)} · " if show_ticker else ""
    txt = f'{lead}{html.escape(name)}'
    href = link_for(r, t, redir, hubs)
    body = (f'<a href="{html.escape(href)}" data-fw="{kind}" data-t="{html.escape(t)}">{txt}</a>' if href else txt)
    cav = str((r.get("_d") or {}).get("sponsor_caveat_cal") or "").strip() if r.get("type") == "PDUFA" else ""
    if cav:   # red team: COGT's Dec 30 goal carries the sponsor's expected extension on /calendar and in the feed
        body += f' <span class="pdfw-d">({html.escape(cav.rstrip("."))})</span>'
    return f'<li><span class="pdfw-d">{html.escape(when_label(r))} · {html.escape(typ)}:</span> {body}</li>'


def sort_key(r):
    """Soonest window end first: an exact day in January comes before a catalyst guided to "Q1" or "2027"."""
    end = row_end(r) or dt.date.max
    return (end.isoformat(), str(r.get("d") or ""), str(r.get("t") or ""), str(r.get("name") or ""))


def next_for_ticker(rows, t, today):
    out, urls = [], set()
    for r in sorted((r for r in rows if str(r.get("t") or "").upper() == t and is_next(r, today)), key=sort_key):
        key = (str(r.get("url") or ""), str(r.get("d")), str(r.get("name")))
        if key in urls:
            continue
        urls.add(key)
        out.append(r)
    return out


def next_decisions(rows, today, skip_ticker):
    out, seen = [], set()
    for r in sorted((r for r in rows if r.get("type") == "PDUFA" and (r.get("dp") or "day") == "day"
                     and is_next(r, today)), key=sort_key):
        t = str(r.get("t") or "").upper()
        if t == skip_ticker or not TICKER.match(t):
            continue
        k = str(r.get("url") or "") or (t + str(r.get("name")))
        if k in seen:
            continue
        seen.add(k)
        out.append(r)
        if len(out) >= NEXT_SITE:
            break
    return out


def whats_next(t, company, rows, today, redir, hubs):
    te = html.escape(t)
    mine = next_for_ticker(rows, t, today)
    parts = [f'<section class="pdfw-s" aria-labelledby="pdfw-h"><h2 id="pdfw-h">What\'s next for {te}</h2>']
    if mine:
        parts.append('<ul class="pdfw-l">' + "".join(item(r, t, redir, hubs, "next_ticker") for r in mine[:NEXT_TICKER])
                     + "</ul>")
        if len(mine) > NEXT_TICKER and t in hubs:
            hub = redir.get(f"/ticker/{t}", f"/ticker/{t}")
            parts.append(f'<p class="pdfw-m"><a href="{html.escape(hub)}" data-fw="next_hub" data-t="{te}">'
                         f'All {len(mine)} upcoming {te} catalysts</a></p>')
    else:
        parts.append(f'<p class="pdfw-m">No upcoming {te} catalyst is on record at pdufa.bio right now.'
                     + (f' Following {te} adds new ones to your calendar when they are recorded.' if TICKER_FEEDS else '')
                     + '</p>')
    parts.append(strip_for(t, company))
    nxt = next_decisions(rows, today, t)
    if nxt:
        parts.append('<h3>Next FDA decisions on the calendar</h3><ul class="pdfw-l">'
                     + "".join(item(r, str(r.get("t") or "").upper(), redir, hubs, "next_site", show_ticker=True)
                               for r in nxt) + "</ul>")
    parts.append('<p class="pdfw-m"><a href="/calendar" data-fw="next_calendar">Full PDUFA calendar</a>'
                 + (f' · <a href="webcal://www.pdufa.bio{P.FEED_PATH}" data-fw="all_webcal">Subscribe to all PDUFA '
                    'dates</a>' if TICKER_FEEDS else '')
                 + ' · <a href="/feed" data-fw="next_feed">RSS feeds</a></p></section>')
    return "".join(parts)


def wrap(inner):
    return f"{B}<style>{CSS}</style>{inner}{JS}{E}"


def insert(doc, blk, anchors):
    base = STRIP.sub("", doc)
    for anchor, after in anchors:
        if isinstance(anchor, re.Pattern):
            m = anchor.search(base)
            if not m:
                continue
            j = m.end() if after else m.start()
        else:
            i = base.find(anchor)
            if i < 0:
                continue
            j = i + len(anchor) if after else i
        return base[:j] + blk + base[j:], True
    return base, False


HUB_SUB = re.compile(r"<!--FRESH:END--><div class=\"sub\">.*?</div>", re.S)
W_TICKER = TICKER.match
DECISION_DIR = re.compile(r"^(.+)-(\d{4}-\d{2}-\d{2})$")


def pdufa_ticker(slug, known):
    """MLYS-lorundrostat -> MLYS; the longest known ticker the slug starts with."""
    best = ""
    for t in known:
        if (slug == t or slug.startswith(t + "-")) and len(t) > len(best):
            best = t
    return best


# 2026-12-25 (coordinator, from David's pasted audit: a per-row follow hook): each upcoming row of the home page's
# "Next FDA decisions" list gets a small Follow link to its ticker hub's Follow strip (/ticker/{T}#follow: Apple or
# Outlook, Google, the feed link). The rows' HTML is left exactly as build_home_board.py and refresh_home.py write it,
# because both read the list up to its first </div> and by fixed row patterns (red team of #976: a wrapper div per row
# made the next board run leave 7 stale rows outside the list). So the links are added in the browser: one block just
# before the list carries the tickers that have a feed and a hub strip, and a small script puts a Follow link beside
# (never inside) each matching row. Nothing promises email.
HOME_LIST = '<div class="list">'
HOME_LIST_H = "<h2>Next FDA decisions</h2>"
RWF_B, RWF_E = "<!--RWF:B-->", "<!--RWF:E-->"
RWF_BLOCK = re.compile(re.escape(RWF_B) + ".*?" + re.escape(RWF_E), re.S)
RWF_ROW = re.compile(r'<div class="rwf">(<a class="row".*?</a>)<a class="rwfl"[^>]*>.*?</a></div>', re.S)
RWF_CSS = (".rwf{position:relative}.rwf>.row{padding-right:86px}"
           ".rwfl{position:absolute;right:12px;top:50%;transform:translateY(-50%);display:inline-flex;"
           "align-items:center;min-height:28px;padding:3px 10px;border:1px solid #3a5a85;border-radius:6px;"
           "font-size:12px;color:#e3ba5e;text-decoration:none;background:var(--card)}"
           ".rwfl:hover{border-color:var(--gold)}.rwfl:focus-visible{outline:2px solid currentColor;outline-offset:2px}"
           "@media(max-width:480px){.rwf>.row{padding-right:72px}.rwfl{right:8px;padding:2px 8px;font-size:11.5px}}")
RWF_JS = ("<script>(function(){function go(){var L=document.querySelector('[data-rwf]');if(!L)return;var T={};"
          "try{T=JSON.parse(L.getAttribute('data-rwf'))}catch(e){return}var list=L.nextElementSibling;"
          "while(list&&!(list.classList&&list.classList.contains('list')))list=list.nextElementSibling;if(!list)return;var rows=list.querySelectorAll(':scope>a.row');"
          "for(var i=0;i<rows.length;i++){var r=rows[i],k=r.querySelector('.tk');if(!k)continue;"
          "var t=(k.firstChild&&k.firstChild.nodeValue||'').trim();if(!T[t])continue;var w=document.createElement('div');"
          "w.className='rwf';r.parentNode.insertBefore(w,r);w.appendChild(r);var a=document.createElement('a');"
          "a.className='rwfl';a.href='/ticker/'+t+'#follow';a.textContent='Follow';a.setAttribute('data-fw','home_row');"
          "a.setAttribute('data-t',t);a.setAttribute('aria-label','Follow '+t+' FDA dates in your calendar');"
          "a.title='Free calendar feed, no sign-up';w.appendChild(a);}}"
          "if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',go);else go();})();</script>")


def home_follow(doc, have_feed, redir):
    """The home page with the Follow block just before its upcoming list; the rows themselves are not touched.
    Returns (page, tickers that get a Follow link)."""
    base = RWF_ROW.sub(r"\1", RWF_BLOCK.sub("", doc))     # also undoes the first version's wrappers
    h = base.find(HOME_LIST_H)
    s = base.find(HOME_LIST, h) if h >= 0 else -1
    e = base.find("</div>", s) if s >= 0 else -1
    if s < 0 or e < 0:
        return base, []
    ticks = []
    for row in re.findall(r'<a class="row".*?</a>', base[s:e], re.S):
        tk = re.search(r'<span class="tk">([A-Z0-9.]+)', row)
        t = tk.group(1) if tk else ""
        if not t or t in ticks or t not in have_feed or f"/ticker/{t}" in redir:
            continue
        try:
            hdoc = io.open(os.path.join(SITE, "ticker", t, "index.html"), encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        if 'id="follow"' in hdoc:
            ticks.append(t)
    if not ticks:
        return base, []
    data = html.escape(json.dumps({t: 1 for t in ticks}, separators=(",", ":")), quote=True)
    blk = f'{RWF_B}<style>{RWF_CSS}</style><span hidden data-rwf="{data}"></span>{RWF_JS}{JS}{RWF_E}'
    return base[:s] + blk + base[s:], ticks


def pro_feed_state():
    """2027-01-02 (OMW): the keyed Pro feed /api/v1/calendar.ics is built per request, so its SEQUENCE and LAST-MODIFIED
    come from a state file written here, from the final dataset, beside the free per-ticker feeds:
    build_pro_ics_seq.mjs (node). Without node the state stays as committed, and the function serves one above the
    stored SEQUENCE for any entry whose content changed since (_ics_pro.stamp), the same on every request."""
    import subprocess
    try:
        r = subprocess.run(["node", os.path.join(HERE, "build_pro_ics_seq.mjs")], capture_output=True, timeout=120,
                           cwd=HERE)
        msg = (r.stdout or r.stderr).decode("utf-8", "replace").strip().splitlines()
        print(msg[-1] if msg else f"build_pro_ics_seq.mjs exited {r.returncode}")
    except Exception as ex:  # noqa: BLE001
        print(f"Pro feed SEQUENCE state not refreshed: {ex}")


def main(dry=False):
    rows = U.load_rows()
    today = U.eastern_today()
    hubs = hub_tickers()
    redir = redirects()
    names = company_of(rows)
    events = feed_events(rows, today)
    EMAILABLE.clear()
    EMAILABLE.update(str(r.get("t") or "").upper() for r in rows if r.get("type") == "PDUFA" and is_next(r, today))

    # 1. feeds: every hub ticker, every ticker with an entry, and every feed already written (never removed)
    existing = {os.path.basename(f)[:-4] for f in glob.glob(os.path.join(FEED_DIR, "*.ics"))}
    # a feed once published keeps being refreshed even with the switch off, so a subscriber's calendar stays true
    tickers = sorted(t for t in ((hubs | set(events)) if TICKER_FEEDS else set()) | existing if TICKER.match(t))
    written = changed = 0
    if not dry and tickers:
        os.makedirs(FEED_DIR, exist_ok=True)
    for t in tickers:
        txt = feed_text(t, names.get(t, ""), events.get(t, []), redir.get(f"/ticker/{t}", ""))
        f = os.path.join(FEED_DIR, t + ".ics")
        written += 1
        old = io.open(f, encoding="utf-8", newline="").read() if os.path.exists(f) else None
        if old != txt:
            changed += 1
            if not dry:
                io.open(f, "w", encoding="utf-8", newline="").write(txt)
    have_feed = set(tickers) if TICKER_FEEDS else set()
    if not dry:
        pro_feed_state()

    # 2. page blocks
    placed = {"hub": 0, "pdufa": 0, "decision": 0}
    pages_changed = 0

    def put(f, blk, anchors, kind):
        nonlocal pages_changed
        doc = io.open(f, encoding="utf-8", errors="replace").read()
        new, ok = insert(doc, blk, anchors) if blk else (STRIP.sub("", doc), False)
        if ok:
            placed[kind] += 1
        if new != doc:
            pages_changed += 1
            if not dry:
                io.open(f, "w", encoding="utf-8", newline="").write(new)

    for t in sorted(hubs):
        f = os.path.join(SITE, "ticker", t, "index.html")
        if f"/ticker/{t}" in redir:
            put(f, "", [], "hub")
            continue
        put(f, wrap(strip_for(t, names.get(t, ""))) if (t in have_feed or not TICKER_FEEDS) else "",
            [(HUB_SUB, True), ("<!--FRESH:END-->", True), ("<h2>Upcoming FDA catalysts</h2>", False)], "hub")

    for f in sorted(glob.glob(os.path.join(SITE, "pdufa", "*", "index.html"))):
        slug = os.path.basename(os.path.dirname(f))
        t = pdufa_ticker(slug, have_feed)
        doc0 = io.open(f, encoding="utf-8", errors="replace").read()
        # with ticker feeds off, an open event page still gets the click counter for its Add to calendar block
        blk = wrap(follow_strip(t, names.get(t, ""))) if t else (f"{B}{JS}{E}" if "<!--ICS:E-->" in doc0 else "")
        put(f, blk,
            [("<!--ICS:E-->", True), ("<!--MDCOPY:E-->", True), ("<h2>Key facts</h2>", False)], "pdufa")

    for f in sorted(glob.glob(os.path.join(SITE, "fda-decision", "*", "index.html"))):
        m = DECISION_DIR.match(os.path.basename(os.path.dirname(f)))
        t = m.group(1).upper() if m else ""
        blk = wrap(whats_next(t, names.get(t, ""), rows, today, redir, hubs)) \
            if (t in have_feed or (not TICKER_FEEDS and W_TICKER(t))) else ""
        put(f, blk, [("<!--DFAQ:BEGIN-->", False), ("<!--SITELINKS:BEGIN-->", False), ("<footer", False)],
            "decision")

    # 3. the home page's upcoming rows (after the hubs, whose strips now carry id="follow")
    hf = os.path.join(SITE, "index.html")
    hdoc = io.open(hf, encoding="utf-8", errors="replace").read()
    new, home_ticks = home_follow(hdoc, have_feed, redir)
    n_home = len(home_ticks)
    if new != hdoc:
        pages_changed += 1
        if not dry:
            io.open(hf, "w", encoding="utf-8", newline="").write(new)

    print(f"Follow: {n_home} home row Follow link(s); {written} ticker feed(s) under /calendar/ticker/ ({changed} changed, "
          f"{sum(1 for t in tickers if events.get(t))} with entries); Follow strip on {placed['hub']} hub(s) and "
          f"{placed['pdufa']} event page(s); What's next on {placed['decision']} decision page(s); "
          f"{pages_changed} page(s) changed" + (" (dry run)" if dry else ""))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    main(ap.parse_args().dry_run)
