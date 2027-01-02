# -*- coding: utf-8 -*-
"""build_pdufa_ics.py -- calendar downloads for PDUFA dates (2026-12-09, David: "Build calendar downloads").

Writes, on every rebuild:

  /calendar/pdufa.ics             a subscribable feed of PDUFA goal dates only: every open goal with a date or a
                                  stated window, plus the goals decided or withdrawn in the last 120 days, each
                                  showing its outcome in the title.
  /pdufa/{slug}/event.ics         one event per open PDUFA event page, for "Add to calendar".
  an "Add to calendar" block      on each open /pdufa/{slug} page: the .ics file, a Google Calendar link and the
                                  feed (marker block <!--ICS:B--> ... <!--ICS:E-->, after Copy as Markdown).

Rules, the same as /calendar.ics (build_calendar_feed.py):
  * All-day events on the Eastern date the FDA goal is published for. A goal known only to a month or quarter spans
    that whole window and its title starts with "~"; it is never put on an invented day. A goal known only to a year,
    or not announced, is left out of the calendar (the page still lists it).
  * A decided goal's entry sits on the FDA's own action day wherever an FDA letter or record gives one
    (_d.fda_action_date), with the sponsor's announcement day named in the notes; a decision known only from the
    announcement stays on that day and its title says "announced" (2027-01-01, decision_day).
  * The UID is one per application (ticker + drug), never the date, so a moved or extended goal date updates the
    same event in a subscriber's calendar instead of adding a second one, and a decision replaces it with the outcome.
  * Each event carries SEQUENCE and LAST-MODIFIED (2027-01-02, ics_seq.py): compared with the published feed, an
    event whose content changed gets SEQUENCE + 1 and this build's time, an unchanged one keeps both, so calendar apps
    that go by SEQUENCE move a moved entry and an ordinary rebuild writes an unchanged file. DTSTAMP stays the row's
    last change (never earlier than LAST-MODIFIED).
  * Every event's notes carry the primary source for the date (and for the outcome, once decided) and the
    pdufa.bio page. Facts only: no prices, run-up figures, odds or cash.

Free, no account. Decision alerts are not part of this. tests/test_pdufa_ics.py.

    python build_pdufa_ics.py [--dry-run]
"""
import argparse
import datetime as dt
import glob
import hashlib
import html
import io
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
import goal_wording as GW  # noqa: E402
from build_calendar_feed import esc, fold, window  # noqa: E402
import ics_seq  # noqa: E402

BASE = "https://www.pdufa.bio"
FEED = os.path.join(SITE, "calendar", "pdufa.ics")
FEED_PATH = "/calendar/pdufa.ics"
GCID = "https://calendar.google.com/calendar/r?cid=webcal%3A%2F%2Fwww.pdufa.bio%2Fcalendar%2Fpdufa.ics"
EVENT_FILE = "event.ics"
BACKFILL_DAYS = 120
OPEN = U.OPEN
B, E = "<!--ICS:B-->", "<!--ICS:E-->"
STRIP = re.compile(re.escape(B) + ".*?" + re.escape(E), re.S)
DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")

PRECISION = {
    "day": "",
    "month": "The FDA goal date is known only to the month, so this entry spans the whole month rather than "
             "claiming a day.",
    "quarter": "The FDA goal date is known only to the quarter, so this entry spans the whole quarter rather than "
               "claiming a day.",
}


def human_day(d):
    return f"{U.MONTHS[int(d[5:7]) - 1]} {int(d[8:10])}, {d[:4]}"


def drug_label(r):
    """Brand (generic) when both are stored with the brand's source quote; else the row's own name."""
    dd = r.get("_d") or {}
    brand, inn = str(dd.get("brand") or "").strip(), str(dd.get("inn") or "").strip()
    if brand and inn and str(dd.get("brand_quote") or "").strip():
        return f"{brand} ({inn})"
    return str(r.get("name") or "").strip()


def uid(r, seen):
    """One stable id per application. The row id is set when the row is first written and kept when the goal date
    moves, the ticker changes or a decision lands, so it is the key; ticker + name only for a row without one."""
    key = str(r.get("id") or "").strip() or \
        f"{str(r.get('t') or '').upper()}|{re.sub(r'[^a-z0-9]+', ' ', str(r.get('name') or '').lower()).strip()}"
    if key in seen:
        key += "|" + str(r.get("d") or "")
    seen.add(key)
    return "pdufa-" + hashlib.sha1(key.encode("utf-8")).hexdigest()[:20] + "@pdufa.bio"


def decision_day(r):
    """(event day, announcement day, announced_only) for a decided row.

    2027-01-01 (OMW): the event sits on the FDA's own action day wherever an FDA letter or record gives one
    (_d.fda_action_date), so a calendar app that shows only titles no longer puts Praxis's relutrigine CRL on Dec 15
    (the release) though the FDA's letter is dated Dec 14. The announcement day is named in the notes. A row dated only
    by the sponsor's announcement (_d.decision_date_unsourced) stays on that day and is labelled "announced". The
    event's UID is the row's, never the date, so moving it updates the same entry in a subscriber's calendar."""
    dd = r.get("_d") or {}
    ann = str(dd.get("announcement_date") or r.get("dcd") or r.get("d") or "")[:10]
    fad = str(dd.get("fda_action_date") or "")[:10]
    if dd.get("decision_date_unsourced"):
        return ann, ann, True
    if DAY.match(fad):
        return fad, ann, False
    return ann, ann, False


def page_url(r):
    u = str(r.get("url") or "")
    return BASE + u if u.startswith("/") else ""


def decision_kind(r):
    try:
        import build_calendar_feed as F
        return F._decision_kind(r)
    except Exception:  # noqa: BLE001
        return None


def selected(rows, today):
    """(row, kind) for every PDUFA row the feed carries: open goals, and decisions/withdrawals in the backfill."""
    cutoff = today - dt.timedelta(days=BACKFILL_DAYS)
    out = []
    for r in rows:
        if r.get("type") != "PDUFA":
            continue
        d, dp = str(r.get("d") or "")[:10], r.get("dp") or "day"
        dd = r.get("_d") or {}
        if not DAY.match(d) or dp not in ("day", "month", "quarter"):
            continue
        if str(dd.get("goal_date") or "").strip().lower() == "not announced":
            continue
        st = str(r.get("st") or "").strip().lower()
        if st in OPEN:
            out.append((r, "open"))
        elif st == "decided" and r.get("oc"):
            when = str(r.get("dcd") or d)[:10]
            if DAY.match(when) and dt.date.fromisoformat(when) >= cutoff:
                out.append((r, "decided"))
        elif st == "withdrawn" and dt.date.fromisoformat(d) >= cutoff:
            out.append((r, "withdrawn"))
    out.sort(key=lambda x: (str(x[0].get("d")), str(x[0].get("t")), str(x[0].get("name"))))
    return out


def decision_doc(r):
    dd = r.get("_d") or {}
    return U.https(dd.get("decision_source_url")) or U.https(dd.get("fda_action_source_url"))


def grouped(sel):
    """(row, kind, partner rows): one FDA action shared by co-sponsors (one decision document, one decision date,
    one outcome) is one entry naming every ticker. The lead row is the one with its own decision or event page."""
    groups, order = {}, []
    for r, kind in sel:
        doc = decision_doc(r) if kind == "decided" else ""
        key = (kind, str(r.get("dcd") or r.get("d"))[:10], doc, str(r.get("oc"))) if doc else (id(r),)
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append((r, kind))
    out = []
    for key in order:
        g = sorted(groups[key], key=lambda x: (not str(x[0].get("url") or "").startswith(("/fda-decision/", "/pdufa/")),
                                              str(x[0].get("t"))))
        out.append((g[0][0], g[0][1], [x[0] for x in g[1:]]))
    return out


def event(r, kind, today, uid_, partners=()):
    """(VEVENT lines, start date, end date, summary, plain notes) for one row."""
    dd = r.get("_d") or {}
    tk, drug = str(r.get("t") or ""), drug_label(r)
    further = ""
    d, dp = str(r.get("d"))[:10], r.get("dp") or "day"
    company = str(r.get("company") or "").strip()
    src = U.https(dd.get("goal_source_url")) or U.https(dd.get("source_url")) or \
        (U.https(r.get("url")) if not str(r.get("url") or "").startswith("/") else "")
    page = page_url(r)
    at, fi = __import__("app_type_labels").fields(dd)
    goal = human_day(d) if dp == "day" else U.window_label(d, dp)
    notes = [f"{drug}, {company} ({tk})." if company else f"{drug} ({tk})."]
    if partners:   # co-sponsors of the same FDA action: one entry, every ticker
        sponsors = [(company or tk, tk)] + [(str(p.get("company") or p.get("t")), str(p.get("t"))) for p in partners]
        notes = [f"{drug}, " + " and ".join(f"{c} ({t})" for c, t in sponsors) + "."]
        tk_all = "/".join(t for _, t in sponsors)
    else:
        tk_all = tk

    if kind == "decided":
        # 2027-01-01 (OMW): the event sits on the FDA's action day where an FDA letter or record gives one, else on
        # the announcement day (decision_day); `when` stays the announcement day the notes name
        on, when, announced_only = decision_day(r)
        pkey = str(r.get("dcd") or d)[:10]   # 2026-12-24 (OMW): the page key
        s, end = dt.date.fromisoformat(on), dt.date.fromisoformat(on) + dt.timedelta(days=1)
        k = decision_kind(r)
        dsrc = U.https(dd.get("decision_source_url")) or U.https(dd.get("fda_action_source_url"))
        caveat = {"inferred": ", inferred from the stock's move, not read from a document",
                  "unsourced": ", no source cited yet"}.get(k, "")
        if not dsrc and not caveat:
            caveat = ", no source cited yet"
        # the goal's own source names the date; any other source on the row (often the decision document itself)
        # is shown as a further source unless it is the decision source
        su = U.https(dd.get("source_url"))
        src = U.https(dd.get("goal_source_url"))
        # 2026-12-11 (red team, VNDA): a row with no goal_source_url keeps its own source (Vanda's 8-K names the
        # Dec 12 goal date) as the date's source, unless it is the decision source or the row has no goal date
        if not src and su and su != dsrc and not dd.get("goal_unsourced"):
            src = su
        if su and su not in (src, dsrc):
            further = su
        # a row whose sponsor stated no goal date: its goal_source_url sources no date, so it is a further source
        if dd.get("goal_unsourced") and src:
            further = " ".join(dict.fromkeys(x for x in (src, further) if x and x != dsrc))
            src = ""
        dpage = os.path.join(SITE, "fda-decision", f"{tk}-{pkey}", "index.html")
        if os.path.exists(dpage):
            page = f"{BASE}/fda-decision/{tk}-{pkey}"
        summary = f"{tk_all} FDA decision{' announced' if announced_only else ''} ({r.get('oc')}{caveat}): {drug}"
        # 2026-12-11 (red team, LLY Foundayo T2D): a row whose sponsor stated no goal date (goal_unsourced) was
        # given "The PDUFA goal date was December 11" -- its announcement day. Say no goal date is on record.
        # 2026-12-11 (red team): a decision known only from the sponsor's announcement (decision_date_unsourced)
        # must not read as the FDA's action day
        # 2026-12-24 (OMW): where the row holds the FDA's own day, name it; the event's day is the announcement. The
        # Summit CRL read "Decision date on record: November 15" (Summit's Sunday release) though the FDA's letter is
        # dated November 13.
        fad = str(dd.get("fda_action_date") or "")[:10]
        day_txt = (f"Announced on {human_day(when)}; the FDA's action day is not in a public FDA record."
                   if dd.get("decision_date_unsourced") else
                   f"The FDA acted on {human_day(fad)}; announced {human_day(when)}."
                   if DAY.match(fad) and fad != when else
                   f"The FDA acted on {human_day(when)}." if DAY.match(fad) else
                   f"Decision date on record: {human_day(when)}.")
        notes.append(f"FDA decision: {r.get('oc')}{caveat}. {day_txt} "
                     + ("No PDUFA goal date is on record." if dd.get("goal_unsourced")
                        else f"The PDUFA goal date was {goal}."))
        if dsrc:
            notes.append(f"Source for the decision: {dsrc}")
        # 2027-01-01 (OMW): the FDA record that gives the entry's day, when it is not the decision source itself
        fsrc = U.https(dd.get("fda_action_source_url"))
        if not announced_only and on != when and fsrc and fsrc != dsrc:
            notes.append(f"Source for the FDA's action day: {fsrc}")
    elif kind == "withdrawn":
        s, end = window(d, dp)
        wd = str(dd.get("withdrawn_date") or "")[:10]
        summary = f"{tk} PDUFA WITHDRAWN{(' ' + wd) if wd else ''} (no FDA decision): {drug}"
        notes.append(f"The application was withdrawn{(' on ' + human_day(wd)) if DAY.match(wd) else ''}; "
                     f"the FDA will not act on the {goal} goal date.")
        wsrc = U.https(dd.get("withdrawn_source_url"))
        if wsrc:
            notes.append(f"Source for the withdrawal: {wsrc}")
    else:
        s, end = window(d, dp)
        eb = GW.expected_by(r)
        if eb:
            # 2027-01-02 (OMW): the company said only that it expects an FDA decision by this day (goal_wording.py)
            summary = f"{tk} FDA decision expected (per {eb['who']}): {drug}"
            notes.append(f"{GW.label(r)}. {eb['who']} has not called this day a PDUFA goal date.")
        else:
            summary = f"{'' if dp == 'day' else '~'}{tk} PDUFA: {drug}"
            notes.append(f"FDA PDUFA goal date: {goal}." + (" " + PRECISION[dp] if PRECISION.get(dp) else ""))
        passed = (dp == "day" and d < today.isoformat()) or \
            (dp != "day" and U.window_end(d, dp) and U.window_end(d, dp) < today)
        notes.append("Status: awaiting the FDA decision (goal date passed)." if passed else
                     f"Status: {str(r.get('st') or 'Upcoming').strip()}.")
        cav = str(dd.get("sponsor_caveat_cal") or "").strip()
        if cav:
            notes.append(f"Sponsor note: {cav.rstrip('.')}.")
    if at or fi:
        notes.append(" ".join(x for x in (f"Application: {at}." if at else "",
                                          f"Filed for: {fi}." if fi else "") if x))
    if src:
        notes.append(f"Source for the date: {src}")
    if further:
        notes.append(f"Further source: {further}")
    if page:
        notes.append(f"pdufa.bio: {page}")
    notes.append("All-day, on the US Eastern date. Facts only, not investment advice.")
    ua = str(r.get("ua") or "")
    ua = ua.replace("-", "").replace(":", "") if re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$", ua) else ""
    # DTSTAMP from the row's own last change, so an unchanged row writes an unchanged file
    lines = ["BEGIN:VEVENT", f"UID:{uid_}", f"DTSTAMP:{ua or STAMP}",
             f"DTSTART;VALUE=DATE:{s.strftime('%Y%m%d')}", f"DTEND;VALUE=DATE:{end.strftime('%Y%m%d')}",
             f"SUMMARY:{esc(summary)}", f"DESCRIPTION:{esc(chr(10).join(notes))}"]
    if ua:
        lines.append("LAST-MODIFIED:" + ua)
    if page:
        lines.append(f"URL:{page}")   # a URI value: not text-escaped
    lines += ["TRANSP:TRANSPARENT", "END:VEVENT"]
    return lines, s, end, summary, notes


def calendar(name, desc, events):
    """A feed when name is given; else one importable event with no calendar-level headers (a name or refresh
    interval can make Outlook or macOS offer a single file as a new calendar)."""
    L = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//pdufa.bio//PDUFA dates//EN", "CALSCALE:GREGORIAN",
         "METHOD:PUBLISH"]
    if name:
        L += [f"X-WR-CALNAME:{esc(name)}", f"X-WR-CALDESC:{esc(desc)}", "X-WR-TIMEZONE:America/New_York",
              "REFRESH-INTERVAL;VALUE=DURATION:PT12H", "X-PUBLISHED-TTL:PT12H"]
    for ev in events:
        L += ev
    L.append("END:VCALENDAR")
    return "\r\n".join(fold(x) for x in L) + "\r\n"


def google_link(s, end, summary, notes):
    q = urllib.parse.urlencode({"action": "TEMPLATE", "text": summary,
                                "dates": f"{s.strftime('%Y%m%d')}/{end.strftime('%Y%m%d')}",
                                "details": "\n".join(notes)}, quote_via=urllib.parse.quote)
    return "https://calendar.google.com/calendar/render?" + q


CSS = (".icsb{margin:10px 0 4px;display:flex;gap:8px;align-items:center;flex-wrap:wrap;font-size:13px}"
       ".icsb a{display:inline-flex;align-items:center;min-height:32px;padding:5px 11px;border:1px solid "
       "#3a5a85;border-radius:6px;color:inherit;text-decoration:none}"
       ".icsb a:focus-visible{outline:2px solid currentColor;outline-offset:2px}"
       ".icsb-n{flex-basis:100%;font-size:12.5px;color:#a7bcd9}"
       ".icsb-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}")


def block(slug, s, end, summary, notes, windowed):
    g = google_link(s, end, summary, notes)
    note = ("All-day on the Eastern date. Subscribing keeps it current if the FDA date moves or a decision comes in."
            if not windowed else
            "The date is known only to a window, so the entry spans it. Subscribing keeps it current when the day "
            "is announced, the date moves or a decision comes in.")
    nt = '<span class="icsb-sr"> (opens in a new tab)</span>'
    return (f'{B}<style>{CSS}</style><div class="icsb" role="group" aria-label="Add this PDUFA date to a calendar">'
            f'<span>Add to calendar:</span>'
            f'<a href="/pdufa/{html.escape(slug)}/{EVENT_FILE}" type="text/calendar">Download .ics</a>'
            f'<a href="{html.escape(g)}" rel="noopener nofollow" target="_blank">Google Calendar{nt}</a>'
            f'<a href="webcal://www.pdufa.bio{FEED_PATH}">Subscribe to all PDUFA dates</a>'
            f'<a href="{GCID}" rel="noopener nofollow" target="_blank">Subscribe in Google Calendar{nt}</a>'
            f'<span class="icsb-n">{html.escape(note)}</span></div>{E}')


STAMP = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def main(dry=False):
    rows = U.load_rows()
    today = U.eastern_today()
    seen = set()
    feed_events, pages = [], {}
    counts = {"open": 0, "decided": 0, "withdrawn": 0}
    # 2027-01-02 (OMW): SEQUENCE and LAST-MODIFIED from the published feed (ics_seq.py): a changed entry's SEQUENCE
    # rises by one, an unchanged one keeps both, so an app that goes by SEQUENCE moves a moved entry
    prev = ics_seq.previous(FEED)
    for r, kind, partners in grouped(selected(rows, today)):
        u = uid(r, seen)
        lines, s, end, summary, notes = event(r, kind, today, u, partners)
        lines = ics_seq.stamp(lines, prev, STAMP)
        feed_events.append(lines)
        counts[kind] += 1
        url = str(r.get("url") or "")
        if kind == "open" and url.startswith("/pdufa/") and "/" not in url[len("/pdufa/"):].strip("/"):
            slug = url[len("/pdufa/"):].strip("/")
            f = os.path.join(SITE, "pdufa", slug, "index.html")
            if os.path.exists(f) and f not in pages:   # one per page: the earliest open goal on it
                pages[f] = (slug, lines, s, end, summary, notes, (r.get("dp") or "day") != "day")

    ics = calendar("pdufa.bio PDUFA dates",
                   "FDA PDUFA goal dates from pdufa.bio, refreshed daily. All-day on the US Eastern date. A goal "
                   "known only to a month or quarter spans that window and starts with ~. Decided goals show the "
                   "outcome. Each entry links its primary source. Facts only, not investment advice.",
                   feed_events)
    changed = 0
    want_files = set()
    for f, (slug, lines, s, end, summary, notes, windowed) in sorted(pages.items()):
        evf = os.path.join(os.path.dirname(f), EVENT_FILE)
        want_files.add(evf)
        one = calendar("", "", [lines])
        if not dry and (not os.path.exists(evf) or io.open(evf, encoding="utf-8", newline="").read() != one):
            io.open(evf, "w", encoding="utf-8", newline="").write(one)
    placed = 0
    for evf in glob.glob(os.path.join(SITE, "pdufa", "*", EVENT_FILE)):
        if evf not in want_files and not dry:
            os.remove(evf)   # the goal is no longer open (or its page is gone): the feed carries the outcome
    for f in sorted(glob.glob(os.path.join(SITE, "pdufa", "*", "index.html"))):
        doc = io.open(f, encoding="utf-8", errors="replace").read()
        if B not in doc and f not in pages:
            continue
        base = STRIP.sub("", doc)
        new = base
        if f in pages:
            blk = block(*[pages[f][i] for i in (0, 2, 3, 4, 5, 6)])
            for anchor, after in (("<!--MDCOPY:E-->", True), ("<h2>Key facts</h2>", False), ("<!--SRC:END-->", True)):
                i = base.find(anchor)
                if i >= 0:
                    j = i + len(anchor) if after else i
                    new = base[:j] + blk + base[j:]
                    placed += 1
                    break
        if new != doc:
            changed += 1
            if not dry:
                io.open(f, "w", encoding="utf-8", newline="").write(new)
    if not dry:
        os.makedirs(os.path.dirname(FEED), exist_ok=True)
        io.open(FEED, "w", encoding="utf-8", newline="").write(ics)
    print(f"PDUFA calendar: {FEED_PATH} carries {sum(counts.values())} event(s) ({counts['open']} open, "
          f"{counts['decided']} decided (co-sponsors merged) and {counts['withdrawn']} withdrawn in the last {BACKFILL_DAYS} days); "
          f"Add to calendar on {placed} of {len(pages)} open event page(s); {changed} page(s) changed"
          + (" (dry run)" if dry else ""))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    main(ap.parse_args().dry_run)
