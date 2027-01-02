# -*- coding: utf-8 -*-
"""build_calendar_feed.py -- a free, subscribable catalyst calendar at /calendar.ics.

There is already an .ics endpoint at /api/v1/calendar.ics, but it is deliberately gated behind the
Pro API tier. This writes a STATIC file instead, regenerated on every rebuild and served with no key,
so the paid API tiering is left completely untouched while readers get something they can subscribe
to once and forget.

The interesting problem is date precision. Only 91 of our ~419 events carry a real day; 271 are known
to a month and 57 to a quarter. The whole discipline of this site is that we never invent a day we
cannot source, and a calendar is the single easiest place to break that rule: dropping a
month-precision readout onto the 1st would put a fabricated date in someone's actual calendar app,
where it looks exactly as authoritative as a real PDUFA date.

So precision is preserved in the encoding rather than discarded:

    day      -> a one-day all-day event
    month    -> an all-day event spanning the whole month
    quarter  -> an all-day event spanning the whole quarter

A reader subscribing in Google or Apple Calendar sees a single square for a confirmed PDUFA date and
a bar across the window for an estimate. The imprecision becomes visible instead of hidden, and the
SUMMARY says which it is.

    python build_calendar_feed.py [--dry-run]
"""
import argparse, datetime as dt, json, os, re, sys
from held_rows import held as _held  # 2026-12-24

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
sys.path.insert(0, HERE)
from readout_tip import is_tip, LABEL as TIP_LABEL  # noqa: E402
from readout_interim import interim as _interim, words as _interim_words  # noqa: E402
import goal_wording as _gw  # noqa: E402
DATASET = os.path.join(SITE, "api", "v1", "dataset.mjs")
STATS = os.path.join(HERE, "runup_study_stats.json")
OUT = os.path.join(SITE, "calendar.ics")

BASE = "https://www.pdufa.bio"
# Keep recent history in the feed: a subscriber looking back at last month's decisions is a feature.
BACKFILL_DAYS = 120

PRECISION_NOTE = {
    "day":     "Confirmed date.",
    "month":   "Company guidance or FDA action window is known to the month only; this entry spans "
               "the whole month rather than claiming a day.",
    "quarter": "Guidance is to the quarter only; this entry spans the quarter rather than claiming "
               "a day.",
}


def _decision_kind(e):
    """page_kind() of the row's decision page, or None when it has none."""
    import refresh_provenance_counts as rpc
    u = str(e.get("url") or "")
    slug = u.strip("/").split("/")[-1] if u.startswith("/fda-decision/") else f"{e.get('t') or ''}-{e.get('dcd') or ''}"
    p = os.path.join(SITE, "fda-decision", slug, "index.html")
    return rpc.page_kind(open(p, encoding="utf-8", errors="replace").read()) if os.path.exists(p) else None


def esc(s):
    """RFC 5545 text escaping. Order matters: backslash first or it double-escapes."""
    return (str(s or "").replace("\\", "\\\\").replace(";", r"\;")
            .replace(",", r"\,").replace("\n", r"\n"))


def fold(line):
    """RFC 5545 caps content lines at 75 octets; longer lines continue with a leading space.

    Real calendar clients do enforce this, and an unfolded long SUMMARY is a common reason a feed
    imports with missing or mangled events. Folding is done on encoded bytes, not characters, so a
    multi-byte character is never split down the middle.
    """
    raw = line.encode("utf-8")
    if len(raw) <= 75:
        return line
    out, cur = [], b""
    for ch in line:
        b = ch.encode("utf-8")
        # 74 leaves room for the leading space on continuation lines
        if len(cur) + len(b) > (75 if not out else 74):
            out.append(cur.decode("utf-8"))
            cur = b""
        cur += b
    out.append(cur.decode("utf-8"))
    return ("\r\n ".join(out))


_PAST_LABEL = {"no_topline": "Window passed, no topline announced", "company_stopped": "Stopped by company",
               "sponsor_release": "Results released", "results_posted_registry": "Results posted to registry"}
_REG_STOP = {"TERMINATED": "Trial terminated per ClinicalTrials.gov", "WITHDRAWN": "Trial withdrawn per ClinicalTrials.gov",
             "SUSPENDED": "Trial suspended per ClinicalTrials.gov"}


def _human(d):
    d = dt.date.fromisoformat(str(d)[:10])
    return f"{d.strftime('%b')} {d.day}, {d.year}"


def _past_readout_label(e, end, today):
    """What came of a readout whose window has closed, worded as /ticker's hub words it
    (build_ticker_hubs._PAST_LABEL). Empty while the window is open or the row already carries
    its own outcome (st Reported, a dated sponsor row)."""
    if end > today or str(e.get("st") or "") not in ("Estimated", "Guided", "Upcoming"):
        return ""
    d_ = e.get("_d") or {}
    res = d_.get("resolution") or {}
    state = res.get("state")
    lab = _PAST_LABEL.get(state, "Date passed, no result yet")
    if not state and str((d_.get("registry") or {}).get("overall_status") or "") in _REG_STOP:
        lab = _REG_STOP[d_["registry"]["overall_status"]]
    if e.get("dp") == "day" and state == "no_topline":
        lab = "Scheduled date passed, no company results release found"
    rd = str(res.get("date") or "")
    if state == "sponsor_release":
        lab = "Results presented" if res.get("kind") == "presentation" else "Results released"
        if re.match(r"^\d{4}-\d{2}-\d{2}$", rd):
            lab += f" {_human(rd)}"
        if is_tip(res):  # 2026-12-20: a trial-in-progress poster gives the study design only (Geron IMAGINE)
            lab = TIP_LABEL + (f", {_human(rd)}" if re.match(r"^\d{4}-\d{2}-\d{2}$", rd) else "")
    iw = _interim_words(d_, _human, e)   # 2026-12-25: interim data released before the window closed (readout_interim)
    if iw:
        lab += f"; {iw}"
    return lab


def load_rows():
    src = open(DATASET, encoding="utf-8", errors="replace").read()
    m = re.search(r"export default (\[.*\])", src, re.S)
    return json.loads(m.group(1)) if m else []


def window(d, dp):
    """(start_date, end_date_exclusive) for an all-day VEVENT, honouring the stated precision."""
    y, mo, day = int(d[0:4]), int(d[5:7]), int(d[8:10])
    start = dt.date(y, mo, day)
    if dp == "day":
        return start, start + dt.timedelta(days=1)
    if dp == "month":
        s = dt.date(y, mo, 1)
        e = dt.date(y + (mo == 12), (mo % 12) + 1, 1)
        return s, e
    if dp == "quarter":
        q0 = ((mo - 1) // 3) * 3 + 1
        s = dt.date(y, q0, 1)
        e = dt.date(y + (q0 + 3 > 12), ((q0 + 2) % 12) + 1, 1)
        return s, e
    return start, start + dt.timedelta(days=1)


def row_event(e, today, cutoff, runup_note, stamp):
    """The VEVENT lines for one dataset row, or None when it is undated or older than the backfill.
    Shared with build_follow.py (2026-12-20), whose per-ticker feeds carry these same entries."""
    d, dp = e.get("d"), e.get("dp")
    if not d or not re.match(r"^\d{4}-\d{2}-\d{2}$", str(d)):
        return None
    if _held(e) and e.get("st") != "Reported":   # 2026-12-24 (held_rows.py): a held row is no date to put in a calendar
        return None
    # 2026-12-20 (red team, follow feeds): a catalyst guided only to a year ("2027") was written as a one-day entry on
    # its stored mid- or end-of-year placeholder (June 30 / Dec 31), a day nobody announced. Left out, the way
    # /calendar/pdufa.ics leaves out a year-only goal; the hubs and /readouts still list it under its year.
    if dp not in ("day", "month", "quarter"):
        return None
    # 2027-01-01 (OMW): a decided PDUFA row whose sponsor stated no goal date (goal_unsourced) is dated by its
    # announcement day, so its one calendar day was the release's (NVS Khondaya on Dec 15, though the FDA approved it
    # on Dec 14). It moves to the FDA's own action day where an FDA letter or record gives one, as /calendar/pdufa.ics
    # does (build_pdufa_ics.decision_day); a sourced goal date stays where it is. The UID is the row id, not the date.
    d_uid = d   # a row with no id keeps its old UID (ticker + stored date) when its day moves
    _d0 = e.get("_d") or {}
    _fad0 = str(_d0.get("fda_action_date") or "")[:10]
    if (e.get("type") == "PDUFA" and dp == "day" and str(e.get("st") or "").lower() == "decided"
            and _d0.get("goal_unsourced") and not _d0.get("decision_date_unsourced")
            and re.match(r"^\d{4}-\d{2}-\d{2}$", _fad0) and _fad0 != str(d)[:10]
            and str(d)[:10] == str(_d0.get("announcement_date") or e.get("dcd") or "")[:10]):
        d = _fad0
    try:
        s, end = window(d, dp)
    except Exception:
        return None
    if end <= cutoff:
        return None

    typ = e.get("type") or "Catalyst"
    tick = e.get("t") or ""
    name = e.get("name") or ""
    # Say the uncertainty in the title, because most calendar apps show only the title.
    prefix = "" if dp == "day" else "~"
    summary = f"{prefix}{tick} {typ}: {name}".strip()
    # 2026-10-09 (audit P0): a withdrawn application keeps its goal-date entry, but the title
    # says it will not be decided -- most calendar apps show only the title.
    if str(e.get("st") or "").lower() == "withdrawn":
        wd = str((e.get("_d") or {}).get("withdrawn_date") or "")[:10]
        summary = f"{tick} {typ} WITHDRAWN{(' ' + wd) if wd else ''} (no FDA decision): {name}".strip()

    desc = [PRECISION_NOTE.get(dp, "")]
    _eb = _gw.label(e)
    if _eb:
        # 2027-01-02 (OMW): the company said only that it expects an FDA decision by this day (goal_wording.py)
        summary = f"{tick} FDA decision expected: {name}".strip()
        desc = [f"{_eb}; not stated as a PDUFA goal date."]   # not "Confirmed date."
    if e.get("ta"):
        desc.append(f"Area: {e['ta']}.")
    past_lab = _past_readout_label(e, end, today) if typ == "Readout" else ""
    if past_lab:
        # 2026-12-11 (OMW accuracy sweep): a readout whose window has closed kept "Status: Estimated" here
        # while /ticker and /readouts said what came of it. VNDA's VQW-765 row read as a live August
        # estimate although Vanda released the failed Phase 3 on Oct 14; CLLS's UCART22 row read the same
        # after Cellectis stopped it. The feed now says what the hub says, and the title says it too,
        # because most calendar apps show only the title.
        desc.append(f"Status: {past_lab}.")
        if ((e.get("_d") or {}).get("resolution") or {}).get("state"):
            # red team: only a recorded outcome goes in the title; "no result yet" on a conference row the
            # pipeline has not checked yet would say more than is known where most apps show only the title.
            summary = f"{summary} ({past_lab[0].lower() + past_lab[1:]})"
        ru = str(((e.get("_d") or {}).get("resolution") or {}).get("url") or "")
        if ru.startswith("https://"):
            desc.append(f"{'Company source' if is_tip((e.get('_d') or {}).get('resolution')) else 'Results source'}: {ru}")
    elif e.get("st"):
        desc.append(f"Status: {e['st']}.")
    ix = _interim(e.get("_d") or {}, e) if typ == "Readout" else None
    if ix:   # 2026-12-25: interim data released before the window closed, open or passed (readout_interim)
        desc.append(f"Interim data source ({_human(ix['date'])}): {ix['url']}")
    if e.get("oc"):
        # 2026-11-18 (design red team, change 5): an outcome the decision page infers from the price move, or
        # gives with no source, is said so here too
        k = _decision_kind(e)
        note = {"inferred": " (inferred from the stock's move, not read from a document)",
                "unsourced": " (no source cited yet)"}.get(k, "")
        desc.append(f"Outcome: {e['oc']}{note}.")
        # 2026-12-24 (OMW reviewer, after #849): name the FDA's own action day beside the announcement day, as
        # /calendar/pdufa.ics does; a decision announced a day or more after the FDA acted read as decided that day.
        _dd = e.get("_d") or {}
        _fad = str(_dd.get("fda_action_date") or "")[:10]
        _ann = str(_dd.get("announcement_date") or e.get("dcd") or "")[:10]
        _iso = re.compile(r"^\d{4}-\d{2}-\d{2}$")
        if typ == "PDUFA" and _iso.match(_ann):
            if _dd.get("decision_date_unsourced"):
                desc.append(f"Announced on {_human(_ann)}; the FDA's action day is not in a public FDA record.")
            elif _iso.match(_fad) and _fad != _ann:
                desc.append(f"The FDA acted on {_human(_fad)}; announced {_human(_ann)}.")
            elif _iso.match(_fad):
                desc.append(f"The FDA acted on {_human(_fad)}.")
            else:
                desc.append(f"Decision date on record: {_human(_ann)}.")
    if typ == "PDUFA" and runup_note:
        desc.append(runup_note)
    desc.append("Source: pdufa.bio. Informational only, not investment advice.")

    # A calendar entry's URL is the one thing a subscriber clicks. Many rows carry a
    # ClinicalTrials.gov or SEC link as their canonical source, and using that directly would
    # mean our own free calendar sends 242 of 418 readers straight off the site. So the click
    # goes to our page for the event, and the primary source is preserved in the description
    # where it still does its job of showing the claim is traceable.
    raw_url = str(e.get("url") or "")
    if raw_url.startswith("/"):
        url = BASE + raw_url
    else:
        if tick and os.path.isdir(os.path.join(SITE, "ticker", tick)):
            url = f"{BASE}/ticker/{tick}"
        elif typ == "Readout":
            url = f"{BASE}/readouts"
        else:
            url = f"{BASE}/calendar"
        if raw_url.startswith("http"):
            desc.insert(-1, f"Primary source: {raw_url}")

    return ["BEGIN:VEVENT",
          f"UID:{esc(e.get('id') or (tick + d_uid))}@pdufa.bio",
          f"DTSTAMP:{stamp}",
          f"DTSTART;VALUE=DATE:{s.strftime('%Y%m%d')}",
          f"DTEND;VALUE=DATE:{end.strftime('%Y%m%d')}",
          f"SUMMARY:{esc(summary)}",
          f"DESCRIPTION:{esc(' '.join(x for x in desc if x))}",
          f"URL:{esc(url)}",
          "TRANSP:TRANSPARENT",          # do not make subscribers look busy all month
          "END:VEVENT"]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    rows = load_rows()
    today = dt.date.today()
    cutoff = today - dt.timedelta(days=BACKFILL_DAYS)

    stats = {}
    if os.path.exists(STATS):
        try:
            stats = json.load(open(STATS, encoding="utf-8"))
        except Exception:
            pass
    # One honest, sourced sentence carried on every PDUFA entry, so the feed teaches the study
    # rather than just listing dates.
    runup_note = ""
    if stats.get("T-120_peak_median_pct") is not None:
        runup_note = (f"Across {stats.get('n_events', 0):,} FDA decisions since "
                      f"{str(stats.get('date_min', ''))[:4]}, the median peak run-up from T-120 was "
                      f"{stats['T-120_peak_median_pct']:.1f}% and the median move from T-120 to the "
                      f"day before the decision was {stats.get('T-120_T-1_median_pct', 0):.1f}%. "
                      f"Past behaviour, not a forecast.")

    stamp = dt.datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    L = ["BEGIN:VCALENDAR", "VERSION:2.0",
         "PRODID:-//pdufa.bio//catalyst calendar//EN", "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
         "X-WR-CALNAME:pdufa.bio FDA catalysts",
         "X-WR-CALDESC:FDA PDUFA dates, advisory committees and clinical readouts. "
         "Entries spanning several days are estimates known only to that month or quarter.",
         "REFRESH-INTERVAL;VALUE=DURATION:PT12H", "X-PUBLISHED-TTL:PT12H"]

    kept = skipped = 0
    by_prec = {}
    # 2027-01-02 (OMW): SEQUENCE and LAST-MODIFIED from the published feed (ics_seq.py): a changed entry's SEQUENCE
    # rises by one and an unchanged one keeps both. DTSTAMP stays this build's time: the feed says METHOD:PUBLISH, and
    # RFC 5545 3.8.7.2 makes DTSTAMP the time the object was created in that case.
    import ics_seq
    prev = ics_seq.previous(OUT)
    for e in rows:
        ev = row_event(e, today, cutoff, runup_note, stamp)
        if ev is None:
            skipped += 1; continue
        ev = ics_seq.stamp(ev, prev, stamp)
        L += ev
        dp = e.get("dp")
        kept += 1
        by_prec[dp] = by_prec.get(dp, 0) + 1

    L.append("END:VCALENDAR")
    ics = "\r\n".join(fold(x) for x in L) + "\r\n"

    print(f"calendar feed: {kept} event(s) kept, {skipped} skipped "
          f"(undated or older than {BACKFILL_DAYS}d)")
    for k in ("day", "month", "quarter"):
        if by_prec.get(k):
            shape = "single day" if k == "day" else f"spans the {k}"
            print(f"   {k:<8} {by_prec[k]:>4}   ({shape})")

    if a.dry_run:
        print("dry-run: not written"); return
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        f.write(ics)
    print(f"wrote {os.path.relpath(OUT, HERE)} ({len(ics):,} bytes)")

    # 2026-12-06: the open goal dates as a spreadsheet, linked from the same box
    import build_upcoming_csv
    build_upcoming_csv.main()
    inject_subscribe(kept, by_prec, stats)


SUB_BEGIN = "<!--SUBSCRIBE:BEGIN-->"
SUB_END = "<!--SUBSCRIBE:END-->"


def inject_subscribe(kept, by_prec, stats):
    """Put the subscribe box on /calendar, between markers so it is regenerated, not duplicated."""
    page = os.path.join(SITE, "calendar", "index.html")
    if not os.path.exists(page):
        print("  note: /calendar page not found; feed written but not linked"); return
    html = open(page, encoding="utf-8", errors="replace").read()

    exact = by_prec.get("day", 0)
    windowed = by_prec.get("month", 0) + by_prec.get("quarter", 0)
    peak = stats.get("T-120_peak_median_pct")
    n_ev = stats.get("n_events")
    cov = stats.get("t120_coverage_pct")

    runup_line = ""
    if peak is not None and n_ev:
        runup_line = (
            f'<div style="margin-top:12px;padding-top:12px;border-top:1px solid var(--line);'
            f'font-size:12.5px;color:var(--mut2);line-height:1.65">'
            f'<b style="color:#eef4fc">Run-up context, measured from a uniform T-120 baseline.</b> '
            f'Across {n_ev:,} FDA decisions since {str(stats.get("date_min",""))[:4]}, the median '
            f'peak gain from 120 trading days out was '
            f'<b class="lit" style="color:#46d17f">{peak:.1f}%</b>, while the median move from '
            f'T-120 to the day before the decision was '
            f'<b class="lit">{stats.get("T-120_T-1_median_pct", 0):.1f}%</b>. '
            f'The gap between those two numbers is the point: most of the move happens before the '
            f'decision and is usually given back. '
            f'{cov:.0f}% of events have a full T-120 window; the rest are excluded rather than '
            f'back-filled. <a href="/runup-by-year">Full study</a>. '
            f'Past behaviour, not a forecast, and not investment advice.</div>')

    block = (
        f'{SUB_BEGIN}'
        f'<div class="subscribe" style="background:var(--card);border:1px solid var(--line);'
        f'border-radius:14px;padding:16px 18px;margin:14px 0 20px">'
        f'<div style="display:flex;flex-wrap:wrap;gap:10px;align-items:center;'
        f'justify-content:space-between">'
        f'<div><div style="font-family:\'Space Grotesk\',sans-serif;font-weight:700;'
        f'font-size:16px;color:#eef4fc">Put this calendar in your calendar</div>'
        f'<div style="font-size:12.5px;color:var(--mut2);margin-top:3px">'
        f'{kept:,} catalysts, refreshed daily. Free, and no account needed.</div></div>'
        f'<div style="display:flex;gap:8px;flex-wrap:wrap">'
        f'<a href="webcal://www.pdufa.bio/calendar.ics" '
        f'style="display:inline-flex;align-items:center;min-height:40px;padding:9px 15px;'
        f'border-radius:10px;background:#46d17f;color:#04121f;font-weight:700;font-size:13.5px;'
        f'text-decoration:none">Subscribe</a>'
        # 2026-11-28 (head to head with FDA Tracker, whose free calendar is an embedded Google Calendar): webcal://
        # opens nothing in a desktop browser without a calendar app, so Google Calendar users get a one-tap add.
        f'<a href="https://calendar.google.com/calendar/r?cid=webcal%3A%2F%2Fwww.pdufa.bio%2Fcalendar.ics" '
        f'rel="noopener" '
        f'style="display:inline-flex;align-items:center;min-height:40px;padding:9px 15px;'
        f'border-radius:10px;border:1px solid var(--line);color:#eef4fc;font-size:13.5px;'
        f'text-decoration:none">Add to Google Calendar</a>'
        f'<a href="/calendar.ics" download '
        f'style="display:inline-flex;align-items:center;min-height:40px;padding:9px 15px;'
        f'border-radius:10px;border:1px solid var(--line);color:#eef4fc;font-size:13.5px;'
        f'text-decoration:none">Download .ics</a>'
        f'<a href="/calendar/upcoming-pdufa.csv" download '
        f'style="display:inline-flex;align-items:center;min-height:40px;padding:9px 15px;'
        f'border-radius:10px;border:1px solid var(--line);color:#eef4fc;font-size:13.5px;'
        f'text-decoration:none">Upcoming PDUFAs (.csv)</a></div></div>'
        f'<div style="font-size:12px;color:var(--mut2);margin-top:11px;line-height:1.6">'
        f'Subscribing keeps it current: new dates and changes arrive automatically. '
        f'<b style="color:#eef4fc">{exact:,}</b> entries have a confirmed date and appear on that '
        f'single day. <b style="color:#eef4fc">{windowed:,}</b> are guided only to a month or '
        f'quarter, so they span that whole window and are prefixed with '
        f'<span class="lit">~</span>. We do not place an estimate on a specific day, because in a '
        f'calendar app a guess looks exactly like a confirmed FDA date.</div>'
        # 2026-12-09 (David: "Build calendar downloads"): a feed of PDUFA goal dates alone, from build_pdufa_ics.py.
        # One event per application, so a moved date updates in place and a decision shows its outcome.
        f'<div style="font-size:12.5px;color:var(--mut2);margin-top:10px;line-height:1.7">'
        f'<b style="color:#eef4fc">PDUFA dates only:</b> '
        f'<a href="webcal://www.pdufa.bio/calendar/pdufa.ics">Subscribe</a>, '
        f'<a href="https://calendar.google.com/calendar/r?cid=webcal%3A%2F%2Fwww.pdufa.bio%2Fcalendar%2Fpdufa.ics" '
        f'rel="noopener">add to Google Calendar</a> or '
        f'<a href="/calendar/pdufa.ics" type="text/calendar">download the .ics</a>. '
        f'A moved or extended goal date updates the same entry, a decision shows its outcome, and each entry '
        f'links its primary source.</div>'
        f'{runup_line}</div>{SUB_END}')

    if SUB_BEGIN in html:
        html = re.sub(re.escape(SUB_BEGIN) + ".*?" + re.escape(SUB_END), lambda m: block,
                      html, flags=re.S)
    else:
        anchor = '<div class="hmap"'
        if anchor in html:
            html = html.replace(anchor, block + anchor, 1)
        else:
            print("  note: could not find an anchor on /calendar; box not inserted"); return

    open(page, "w", encoding="utf-8").write(html)
    print(f"  subscribe box on /calendar: {exact} exact-date, {windowed} windowed")


if __name__ == "__main__":
    main()
