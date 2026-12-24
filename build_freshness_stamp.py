# -*- coding: utf-8 -*-
"""build_freshness_stamp.py -- make our freshness visible, because theirs is a week old.

The competitive teardown found one weakness worth more than any structural fix: the category leader
ships a badge reading "Synced 1w ago". We rebuild daily and publish decisions the same week they
happen, and nowhere on the site does a reader learn that. Freshness only beats a competitor if the
visitor can see it without opening a second tab.

So every page gets one line above the fold: when this page's data was last rebuilt, and when the
next FDA decision is.

Two things make it honest rather than decorative:

  * IT SELF-UPDATES. The stamp carries an ISO timestamp and a tiny script renders it as relative
    time at VIEW time. A baked "Updated 4 hours ago" becomes a lie the moment the page is cached,
    and a stale freshness claim is worse than none: it is a claim about honesty that is itself
    untrue. If the script does not run, the reader sees the absolute date, which cannot rot.
  * IT COUNTS FROM REAL DATA. The next-decision figure comes from the dataset's own day-precision
    catalysts, not from a hand-edited string.

    python build_freshness_stamp.py [--dry-run]
"""
import argparse, datetime as dt, glob, html, json, os, re, subprocess, sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
# Audit 09-05 (0800 slot) P2-7: every date a page prints is the EASTERN calendar date of
# the build, from one shared function (site_dates.py), never the runner's UTC clock.
import sys as _sys; _sys.path.insert(0, HERE)
from site_dates import eastern_today as _eastern_today

SITE = os.path.join(HERE, "pdufa_site_src")
DATASET = os.path.join(SITE, "api", "v1", "dataset.mjs")
B, E = "<!--FRESH:BEGIN-->", "<!--FRESH:END-->"

SKIP = re.compile(r"(_bak|_xbak|/_|\\_|app\.html|holding\.html|preview\.html|ping\.html"
                  r"|today\.html|index_redesign)", re.I)

# The stamp's HTML is CONSTANT. Only /build-info.json carries the changing timestamp, and a script
# fetches it at view time.
#
# The first version baked the build time into all 850 pages. Two costs, and the second is worse
# than the first. Every page's content hash changed on every build, so the sitemap went straight
# back to claiming 100% of URLs changed today, which is the exact signal the lastmod work exists to
# remove. And it would have committed 850 modified files to git every single day, forever, for a
# string nobody diffs.
#
# The static fallback still has to be true on its own, because a crawler or a reader without JS
# sees only that. "Rebuilt daily" is a claim about the schedule, which is verifiable and does not
# rot; "Updated 4 hours ago" baked into a cached page becomes a lie about honesty, which is the
# worst kind to publish on a site whose whole pitch is provenance.
SCRIPT = """<script>
/* 2026-11-19 (David: "Fix the countdowns"): a row countdown carries its goal date in data-due and is recounted here at
   view time, with the same day math as the header's, so the two never disagree after midnight. No fetch needed. */
/* 2026-12-09 (Gemini audit red team): every countdown counts from TODAY IN EASTERN TIME (RULE 1), the same day the
   page's "Updated" stamp names. The viewer's own clock used to set "today", so a reader west of New York saw one day
   too many between midnight Eastern and their own midnight. */
window.pdET0=window.pdET0||function(){try{var e=new Date().toLocaleDateString('en-CA',{timeZone:'America/New_York'}).split('-'),v=Date.UTC(+e[0],+e[1]-1,+e[2]);if(!isNaN(v))return v}catch(x){}var d=new Date();return Date.UTC(d.getFullYear(),d.getMonth(),d.getDate())};
(function(){function c(){var a=document.querySelectorAll('[data-due]'),t0=window.pdET0();
for(var i=0;i<a.length;i++){var p=(a[i].getAttribute('data-due')||'').split('-');if(p.length!==3)continue;var n=Math.round((Date.UTC(+p[0],+p[1]-1,+p[2])-t0)/86400000);if(isNaN(n))continue;
a[i].textContent=n<0?'awaiting a decision':(n===0?'today':(n===1?'tomorrow':'in '+n+' days'));}}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',c);else c();})();
(function(){var e=document.querySelector('[data-fresh]');if(!e)return;
(window.pdBI=window.pdBI||fetch('/build-info.json',{cache:'no-store'}).then(function(r){return r.json()})).then(function(j){
var d=e.querySelector('[data-fresh-next]');
var n=j.next_days;if(j.next_date){var t0=window.pdET0();var p=j.next_date.split('-');n=Math.round((Date.UTC(+p[0],+p[1]-1,+p[2])-t0)/86400000);}
/* A goal date that has PASSED with no decision is not "today" and not a negative countdown.
   Audit 09-14 P0-D: build-info published next_days:-3 for TLX. Say 'awaiting' instead. */
/* 2026-11-26 design pass: the stamp read "next FDA decision awaiting a decision SVRA". The ticker now comes first and
   the state follows it: "next FDA decision: VNDA in 16 days" / "next FDA decision: SVRA, past its goal date". */
if(d&&n!=null)d.textContent=(j.next_status==='awaiting'||n<0)?', past its goal date':(n===0?' today':(n===1?' tomorrow':' in '+n+' days'));
/* Audit 2026-10-03 Tier 1.4: the stamp also says when the DATA was last rebuilt, read from
   build-info's data_built_at (the same value the API serves as meta.data_built_at). On 10-03 the
   stamps sat on 09-27 for six days with nothing on the page to say the build had stopped. */
var b=e.querySelector('[data-fresh-built]');var w=j.data_built_at||j.built;if(b&&w){var x=new Date(w);if(!isNaN(x)){b.textContent='Data as of '+x.toLocaleString('en-US',{timeZone:'America/New_York',month:'short',day:'numeric',hour:'numeric',minute:'2-digit'})+' ET';b.setAttribute('title',w);}}
var k=e.querySelector('[data-fresh-tk]');if(k&&j.next_ticker){var cv=e.querySelector('[data-fresh-caveat]');if(cv&&(k.textContent!==j.next_ticker||(j.next_date&&cv.getAttribute('data-fresh-caveat-day')!==j.next_date)))cv.remove();k.textContent=j.next_ticker;k.setAttribute('href','/ticker/'+j.next_ticker)}
}).catch(function(){});})();
</script>"""


def next_decision():
    """(date, ticker, days) for the nearest day-precision PDUFA still LIVE.

    2026-08-18: BMY's goal date passed yesterday with no FDA action yet -- the board rightly
    kept it as the first tile (Awaiting; the agency can act any moment), but this function
    skipped anything past-dated, so build-info said next=CAPR 08-22 while the board led with
    BMY 08-17 and the board guard failed on the mismatch. An Awaiting event IS the next
    expected decision. Recently past-dated undecided events (<=7 days; older ones are stale
    limbo, not imminent) now count, and the badge renders 'today' for them."""
    if not os.path.exists(DATASET):
        return None
    m = re.search(r"export default (\[.*\])",
                  open(DATASET, encoding="utf-8", errors="replace").read(), re.S)
    if not m:
        return None
    today = _eastern_today()
    # 2026-12-24 (OMW reviewer): one pick on every surface. The home board's "Next FDA decisions" and /calendar leave out
    # every goal whose date has passed with no decision (those sit in the home page's "Past their goal date" box,
    # build_home_past_due.py), so this did too little: it named SVRA, whose Nov 22 goal the FDA said it would miss, as
    # the next decision on 3,671 page stamps while /calendar and the board said COGT, Dec 30. The same past-due rule
    # now applies here, so build-info, the stamp, the board and /calendar name one event.
    try:
        from build_home_past_due import keys as _past_due_keys
        overdue = _past_due_keys(today)
    except Exception:  # noqa: BLE001
        overdue = set()
    best = None
    for r in json.loads(m.group(1)):
        if r.get("type") != "PDUFA" or r.get("dp") != "day":
            continue
        if str(r.get("st") or "").lower() in ("decided", "withdrawn"):   # withdrawn: no decision is coming
            continue
        d = str(r.get("d") or "")
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", d):
            continue
        dd = dt.date.fromisoformat(d)
        if ((r.get("t") or "").upper(), d) in overdue:
            continue
        # 2026-09-19: the 7-day cutoff that used to sit here split this file from the homepage
        # board on day 8 of TLX's wait. The board keeps an undecided past-dated event as its
        # first tile until the FDA acts (the auditor's own framing on 09-14: "an Awaiting event
        # genuinely is the next expected decision because the FDA can act any day"); build-info
        # silently promoted RARE, and test_board_completeness blocked the whole morning's run.
        # Same rule on both surfaces now: an undecided day-precision PDUFA is live until it is
        # decided, however long it has waited. next_status says "awaiting" and days_since_goal
        # says how long; a stale limbo is visible, not hidden.
        if best is None or dd < best[0]:
            best = (dd, (r.get("t") or "").upper())
    if not best:
        return None
    return best[0], best[1], (best[0] - today).days


def next_caveat(nxt):
    """2026-12-24 (OMW sweep of open rows): the stamp on every page named COGT, December 30, 2026 as the next FDA
    decision without Cogent's own word (release of December 7, 2026) that it expects that date to be extended. When
    the next decision's row carries a sponsor statement about that same date (inject_sponsor_caveat.date_caveat), the
    stamp says so in the sponsor's word. If the row moves to another date, the note goes with the old date."""
    if not nxt or not os.path.exists(DATASET):
        return ""
    m = re.search(r"export default (\[.*\])", open(DATASET, encoding="utf-8", errors="replace").read(), re.S)
    if not m:
        return ""
    try:
        from inject_sponsor_caveat import date_caveat
    except Exception:  # noqa: BLE001
        return ""
    for r in json.loads(m.group(1)):
        if (r.get("type") == "PDUFA" and (r.get("t") or "").upper() == nxt[1] and str(r.get("d") or "") == nxt[0].isoformat()
                and str(r.get("st") or "").lower() not in ("decided", "withdrawn")):
            note = date_caveat(r).split(", per its release")[0]
            if note:
                return (f'<span data-fresh-caveat data-fresh-caveat-day="{nxt[0].isoformat()}" '
                        f'style="color:var(--mut2)"> ({html.escape(note)})</span>')
    return ""


LASTMOD_STATE = os.path.join(HERE, "_sitemap_lastmod.json")
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]
_STATE = None


def content_dates():
    """page -> the date its CONTENT last changed, as computed by build_sitemap.py.

    Not the build time. A page rebuilt today whose data has not moved since Tuesday should say
    Tuesday, and a stamp that says otherwise is a false claim about the one thing this site sells.
    Using the same state file the sitemap uses also means the visible date and the <lastmod> we
    hand Google can never disagree.
    """
    global _STATE
    if _STATE is None:
        try:
            _STATE = {k: v.get("date") for k, v in
                      json.load(open(LASTMOD_STATE, encoding="utf-8")).items()}
        except Exception:
            _STATE = {}
    return _STATE


def human(iso):
    y, m, d = int(iso[:4]), int(iso[5:7]), int(iso[8:10])
    return f"{MONTHS[m - 1]} {d}, {y}"


def built_eastern_label():
    """'Oct 11, 2026 5:05 PM ET' for the data rebuild time (this script runs at the end of the chain).
    Audit 2026-10-11 section 1: the static fallback read "Data as of the last rebuild", a placeholder,
    not a time; every reader without script (and every AI crawler) saw it. The daily refresh commit
    already rewrites ~1,180 pages, so baking the real Eastern time costs nothing it was not already
    costing; the sitemap hash excludes this block, so lastmod is unaffected. RULE 1: Eastern, named."""
    try:
        from zoneinfo import ZoneInfo
        x = dt.datetime.now(dt.timezone.utc).astimezone(ZoneInfo("America/New_York"))
        h = x.hour % 12 or 12
        return f"{x.strftime('%b')} {x.day}, {x.year} {h}:{x.minute:02d} {'AM' if x.hour < 12 else 'PM'} ET"
    except Exception:
        return _eastern_today().strftime("%b %d, %Y").replace(" 0", " ") + " ET"


# Design red team 2026-11-18 (change 8): the homepage showed three stamps above its first date ("Data through Nov 18",
# "Page updated November 18, 2026", "Data as of Nov 18, 2026 3:12 AM ET"). Its block is now the one stamp: the
# content-change date as a crawlable <time> (tests/test_freshness_crawlable.py), with the rebuild time as its tooltip
# (tests/test_data_built_at.py). The countdown it carried repeats the first card of the list right under it, so the
# homepage drops it. The eyebrow above the h1 names a date only when the rows have gone stale (build_home_board.py).
HOME_SCRIPT = """<script>
(function(){var b=document.querySelector('[data-fresh-built]');if(!b)return;
fetch('/build-info.json',{cache:'no-store'}).then(function(r){return r.json()}).then(function(j){
var w=j.data_built_at||j.built;if(w){var x=new Date(w);if(!isNaN(x)){b.setAttribute('title','Data as of '+x.toLocaleString('en-US',{timeZone:'America/New_York',month:'short',day:'numeric',year:'numeric',hour:'numeric',minute:'2-digit'})+' ET (last rebuild)');}}
}).catch(function(){});})();
</script>"""


def block(date_iso, home=False, nxt=None, caveat=True):
    """Per-page markup. The date is baked because a crawler has to see it.

    The earlier version rendered the time client-side, which was fine for humans and useless for
    the search engine we are actually winning on: Bing shows recency in the result, and the site
    that just took #1 leads with an hour stamp while ours showed nothing at all. A crawler does not
    run our fetch().

    Baking it is only safe because the date comes from the content-change state rather than the
    clock, so an unchanged page emits identical bytes on every build. That is what keeps this from
    reintroducing the churn that broke lastmod twice already.
    """
    if home:
        when_h = (f'Updated <time datetime="{date_iso}" style="color:#eef4fc">{human(date_iso)}</time>' if date_iso
                  else '<span style="color:#eef4fc">Rebuilt daily</span>')
        return (f'{B}<div data-fresh style="display:flex;gap:6px;align-items:center;font-size:12.5px;'
                f'color:var(--mut2);margin:0 0 10px"><span style="display:inline-flex;width:7px;height:7px;'
                f'border-radius:50%;background:#46d17f"></span><span data-fresh-built '
                f'title="Data as of {built_eastern_label()} (last rebuild)">{when_h}</span></div>{HOME_SCRIPT}{E}')
    # audit 2026-10-04 P2: three dates read as one. "Page updated" is this page's content-change day;
    # "Data as of" (filled at request time) is when the dataset was rebuilt. Named, not guessed.
    when = (f'Page updated <time datetime="{date_iso}" style="color:#eef4fc">{human(date_iso)}</time>'
            if date_iso else '<span style="color:#eef4fc">Rebuilt daily</span>')
    return (
        f'{B}<div data-fresh style="display:flex;flex-wrap:wrap;gap:6px;'
        f'align-items:center;font-size:12.5px;color:var(--mut2);margin:0 0 10px">'
        f'<span style="display:inline-flex;width:7px;height:7px;border-radius:50%;'
        f'background:#46d17f"></span>'
        f'<span>{when}</span>'
        f'<span style="color:var(--mut2)">·</span>'
        # 2026-12-24 (OMW reviewer): without script the stamp read "next FDA decision: on the calendar", no ticker and no
        # date, on every page, so /ticker/IMA (no upcoming date of its own) looked as if its next decision were pending.
        # The site-wide next decision is now baked in (ticker and day, from next_decision()), and the label says it is
        # the calendar's, not this page's. The script still swaps the day for a live countdown.
        + (f'<span>next FDA decision on our calendar:<a data-fresh-tk href="/ticker/{nxt[1]}" '
           f'style="color:#eef4fc;margin-left:4px">{nxt[1]}</a>'
           f'<b data-fresh-next style="color:#eef4fc;font-weight:400">'
           f'{(", past its goal date of " if nxt[2] < 0 else " on ") + human(nxt[0].isoformat())}</b>'
           f'{next_caveat(nxt) if caveat else ""}</span>'
           if nxt else
           f'<span>next FDA decision on our calendar:<a data-fresh-tk href="/calendar" style="color:#eef4fc;margin-left:4px">'
           f'none dated</a><b data-fresh-next style="color:#eef4fc;font-weight:400"></b></span>')
        + f'<span style="color:var(--mut2)">·</span><span data-fresh-built style="color:var(--mut2)" title="when the dataset was last rebuilt (Eastern)">Data as of {built_eastern_label()}</span>'
        f'</div>{SCRIPT}{E}')


def calendar_updates():
    """[date, Eastern date of updated_at] for each undecided day-precision PDUFA row in the dataset.

    Design red team 2026-11-18 (change 12): the homepage's "Data through" eyebrow fetched /api/v1/events?limit=3000
    on every home load (every row the API holds) only to take the most common updated_at date among the upcoming
    PDUFA rows. The rows it reads are these, from the same dataset the API serves, so they ride in build-info.json,
    which the page already fetches; the page keeps the rows dated today or later and takes the same mode."""
    if not os.path.exists(DATASET):
        return []
    m = re.search(r"export default (\[.*\])", open(DATASET, encoding="utf-8", errors="replace").read(), re.S)
    if not m:
        return []
    from site_dates import _ET
    out = []
    for r in json.loads(m.group(1)):
        if r.get("type") != "PDUFA" or r.get("dp") != "day" or r.get("st") == "Decided" or not r.get("ua"):
            continue
        d = str(r.get("d") or "")[:10]
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", d) or d < (_eastern_today() - dt.timedelta(days=2)).isoformat():
            continue
        try:
            t = dt.datetime.fromisoformat(str(r["ua"]).replace("Z", "+00:00"))
        except ValueError:
            continue
        if t.tzinfo is None:
            t = t.replace(tzinfo=dt.timezone.utc)
        out.append([d, t.astimezone(_ET).date().isoformat()])
    return sorted(out)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    now_iso = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    nxt = next_decision()
    dates = content_dates()

    # The ONE file that changes each build. Everything dynamic lives here.
    #
    # `commit` added 2026-09-06 (auditor ORDER 6): `built` is the local GENERATION time, so
    # two deploys from one generated tree carry the same stamp and the auditor's step 3
    # ("built older than the ack means the deploy did not land") could not discriminate
    # them -- a check that cannot fail. The commit SHA can: it changes exactly when the
    # deployed tree changes. HEAD at generation time is what ships, since this step runs
    # before the CI commit and that commit's parent is HEAD here; `commit_at_build` names
    # it honestly rather than pretending to be the published SHA.
    commit = None
    try:
        # --short=9: a bare --short picks 7 on CI's shallow clone and 9 on the full local
        # repo (auditor 09-07: "pick one length").
        commit = subprocess.run(["git", "rev-parse", "--short=9", "HEAD"], cwd=HERE,
                                capture_output=True, text=True, timeout=15,
                                check=False).stdout.strip() or None
    except Exception:
        commit = None
    # Audit 09-14 P0-D. next_decision() deliberately keeps a recently past-dated undecided event
    # as "next" -- that reasoning is from the 08-18 BMY incident and it is right, because the FDA
    # can act on it any day. What was wrong is what we PUBLISHED about it: build-info.json said
    # next_days:-3, a negative countdown, in a file consumers and AI engines read directly. The
    # event stays; the countdown becomes a status.
    # Audit 09-15 ORDER 5: the first fix clamped it to 0, and 0 reads as "today" -- a second
    # false countdown one field over. A countdown to a date that has passed has no value, so
    # next_days is NULL when next_status is "awaiting"; the page script derives its own display
    # from next_date and never needed next_days. `days_since_goal` says how long it has waited.
    awaiting = bool(nxt and nxt[2] < 0)
    # Audit 09-20 P0-C: next_days was computed ONCE at build (about 20:26 Eastern) and served
    # unchanged for the next ~24h, so it read one day high for almost the whole of every day.
    # The static file now carries the Eastern date the count was true for (`as_of_eastern`);
    # /build-info.json is served by api/build-info.mjs, which recomputes next_days,
    # days_since_goal and next_status from the Eastern date AT REQUEST TIME. This file is the
    # function's input (api/_build-info.json) and the guards' input (build-info.json, not
    # deployed -- see .vercelignore); it is never what a consumer reads.
    info = {"built": now_iso,
            "data_built_at": now_iso,
            "commit": commit,
            "commit_at_build": commit,
            "as_of_eastern": _eastern_today().isoformat(),
            "next_date": nxt[0].isoformat() if nxt else None,
            "next_ticker": nxt[1] if nxt else None,
            "next_days": (None if awaiting else nxt[2]) if nxt else None,
            "next_status": ("awaiting" if awaiting else "upcoming") if nxt else None,
            "days_since_goal": (-nxt[2] if awaiting else None) if nxt else None,
            "calendar_updates": calendar_updates()}
    if not a.dry_run:
        for out in (os.path.join(SITE, "build-info.json"), os.path.join(SITE, "api", "_build-info.json")):
            json.dump(info, open(out, "w", encoding="utf-8"), indent=1)
    if nxt:
        print(f"next FDA decision: {nxt[1]} on {nxt[0]} "
              + (f"(goal date passed {-nxt[2]} day{'' if -nxt[2] == 1 else 's'} ago; awaiting)" if awaiting
                 else f"({nxt[2]} day{'' if nxt[2] == 1 else 's'})"))

    done = 0
    for p in sorted(glob.glob(os.path.join(SITE, "**", "*.html"), recursive=True)):
        if SKIP.search(p):
            continue
        rel = os.path.relpath(p, SITE).replace("\\", "/")
        # 2026-12-24: /changes is the verbatim record of dataset edits; tests/test_row_history.py keeps every forecast
        # word off its own text, and the sponsor note ("Cogent expects this date to be extended") is one. The record
        # page gets the stamp without that note; every other page keeps it.
        blk = block(dates.get("pdufa_site_src/" + rel), home=(rel == "index.html"), nxt=nxt,
                    caveat=(rel != "changes/index.html"))
        doc = open(p, encoding="utf-8", errors="replace").read()
        if B in doc:
            doc = doc.split(B, 1)[0] + blk + doc.split(E, 1)[1]
        else:
            # Directly under the page heading: the first thing after "what is this page".
            m = re.search(r"</h1>", doc)
            if not m:
                continue
            doc = doc[:m.end()] + blk + doc[m.end():]
        if not a.dry_run:
            open(p, "w", encoding="utf-8").write(doc)
        done += 1

    print(f"freshness stamp on {done} page(s)" + (" [dry run]" if a.dry_run else ""))


if __name__ == "__main__":
    main()
