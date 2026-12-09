# -*- coding: utf-8 -*-
"""CI guard: the PDUFA calendar downloads say what the dataset says (2026-12-09, build_pdufa_ics.py).

Fails if /calendar/pdufa.ics is malformed (a line over 75 octets, unbalanced blocks, a bare LF), if an open PDUFA goal
with a date or window is missing or carries a different date, title or note than build_pdufa_ics.py would write from
today's dataset, if a goal known only to a month or quarter sits on a single day, if a UID carries a date (a moved
goal must update its event, not add one) or repeats, if an event has no primary-source link, if a decided goal's title
lacks its outcome, if the feed carries price, run-up, odds or cash wording, or if an open event page lacks its one
"Add to calendar" block and event.ics (or a closed one still carries them).

    python tests/test_pdufa_ics.py
"""
import datetime as dt
import glob
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import build_pdufa_ics as P  # noqa: E402
import build_upcoming_csv as U  # noqa: E402

SITE = os.path.join(HERE, "pdufa_site_src")


def events(raw):
    text = raw.replace("\r\n ", "")
    out, cur = [], None
    for line in text.split("\r\n"):
        if line == "BEGIN:VEVENT":
            cur = {}
        elif line == "END:VEVENT":
            out.append(cur)
            cur = None
        elif cur is not None and ":" in line:
            k, v = line.split(":", 1)
            cur[k] = v
    return out


def shape(raw, where, bad):
    if "\n" in raw.replace("\r\n", ""):
        bad.append(f"{where}: a bare LF line ending")
    for ln in raw.split("\r\n"):
        if len(ln.encode("utf-8")) > 75:
            bad.append(f"{where}: line over 75 octets: {ln[:50]}")
            break
    if raw.count("BEGIN:VEVENT") != raw.count("END:VEVENT") or not raw.startswith("BEGIN:VCALENDAR") \
            or not raw.rstrip().endswith("END:VCALENDAR"):
        bad.append(f"{where}: unbalanced calendar blocks")


def main():
    bad = []
    raw = io.open(P.FEED, encoding="utf-8", newline="").read()
    shape(raw, "/calendar/pdufa.ics", bad)
    got = events(raw)
    by_uid = {}
    for e in got:
        u = e.get("UID", "")
        if u in by_uid:
            bad.append(f"UID repeated: {u}")
        by_uid[u] = e
    low = raw.replace("\r\n ", "").lower()
    for w in ("run-up", "runup", "price", "odds", "probabilit", "cash", "market cap", "median move"):
        if w in low:
            bad.append(f"feed carries '{w}' wording; the PDUFA feed is dates and sourced facts only")

    today = U.eastern_today()
    rows = U.load_rows()
    seen = set()
    want = []
    for r, kind, partners in P.grouped(P.selected(rows, today)):
        want.append((r, kind, P.uid(r, seen), partners))
    # one FDA action shared by co-sponsors is one entry naming every ticker
    docs = {}
    for r, kind, u, partners in want:
        if kind == "decided" and P.decision_doc(r):
            k = (str(r.get("dcd") or r.get("d"))[:10], P.decision_doc(r), str(r.get("oc")))
            if k in docs:
                bad.append(f"one FDA action listed twice: {docs[k]} and {r.get('t')} ({k[1]})")
            docs[k] = r.get("t")
            e = by_uid.get(u, {})
            for p in partners:
                if str(p.get("t")) not in e.get("SUMMARY", ""):
                    bad.append(f"{r.get('t')}: co-sponsor {p.get('t')} missing from the merged entry's title")
    open_n = 0
    # a moved or extended goal keeps its UID: the same row with another date, ticker and name gives the same one
    for r, kind, u, partners in want:
        moved = dict(r, d="2031-01-02", dcd="2031-01-02", t="ZZZZ", name="renamed at decision")
        if P.uid(moved, set()) != P.uid(r, set()):
            bad.append(f"{r.get('t')} {r.get('name')}: UID depends on the date")
            break
    for r, kind, u, partners in want:
        e = by_uid.get(u)
        tag = f"{r.get('t')} {r.get('d')} {r.get('name')}"
        if not e:
            bad.append(f"missing from the feed: {tag}")
            continue
        lines, s, end, summary, notes = P.event(r, kind, today, u, partners)
        exp = events("\r\n".join(lines) + "\r\n")[0]
        for k in ("DTSTART;VALUE=DATE", "DTEND;VALUE=DATE", "SUMMARY", "DESCRIPTION", "URL"):
            if e.get(k) != exp.get(k):
                bad.append(f"{tag}: {k} is {e.get(k)!r}, the dataset gives {exp.get(k)!r}")
        # a primary source on the row, not pdufa.bio's own page, must be in the notes
        dd = r.get("_d") or {}
        srcs = {U.https(v) for k, v in dd.items() if k.endswith("source_url") or k == "source_url_2"} - {""}
        if not str(r.get("url") or "").startswith("/"):
            srcs.add(U.https(r.get("url")))
        desc = e.get("DESCRIPTION", "")
        if not any(u and u.replace(",", "\\,").replace(";", "\\;") in desc for u in srcs):
            bad.append(f"{tag}: no primary source from the row in the notes")
        if kind == "decided" and "Source for the decision: https://" not in desc and "no source cited yet" not in desc:
            bad.append(f"{tag}: decided, but neither a decision source nor 'no source cited yet'")
        dp = r.get("dp") or "day"
        span = (end - s).days
        if kind == "open":
            open_n += 1
            if dp == "day" and span != 1:
                bad.append(f"{tag}: a day goal spans {span} days")
            if dp in ("month", "quarter") and (span < 28 or not e.get("SUMMARY", "").startswith("~")):
                bad.append(f"{tag}: a {dp} goal sits on a single day or lacks the ~ mark")
        if kind == "decided" and f"({r.get('oc')}" not in e.get("SUMMARY", ""):
            bad.append(f"{tag}: decided, but the title lacks the outcome")
    if len(got) != len(want):
        bad.append(f"feed has {len(got)} events, the dataset gives {len(want)}")
    # a goal known only to a month or quarter spans the window and is marked "~" (no such open row may exist today)
    for dp, days in (("month", 31), ("quarter", 92)):
        fake = {"id": "synthetic", "t": "TEST", "name": "Synthetic", "type": "PDUFA", "d": "2027-10-01", "dp": dp,
                "st": "Upcoming", "url": "/pdufa/TEST", "_d": {"source_url": "https://example.com/x"}}
        lines, s, end, summary, notes = P.event(fake, "open", today, "u@pdufa.bio")
        if (end - s).days != days or not summary.startswith("~"):
            bad.append(f"a {dp} goal is not drawn as its whole window with ~ ({(end - s).days} days, {summary})")
    if open_n == 0:
        bad.append("no open PDUFA goal in the feed: the guard cannot see")

    # event pages: one block and one event.ics per open page, none elsewhere
    pages = {}
    for r, kind, u, partners in want:
        url = str(r.get("url") or "")
        if kind == "open" and url.startswith("/pdufa/"):
            f = os.path.join(SITE, url.strip("/"), "index.html")
            if os.path.exists(f) and f not in pages:
                pages[f] = (r, u)
    for f in glob.glob(os.path.join(SITE, "pdufa", "*", "index.html")):
        doc = io.open(f, encoding="utf-8", errors="replace").read()
        evf = os.path.join(os.path.dirname(f), P.EVENT_FILE)
        n = doc.count(P.B)
        rel = os.path.relpath(f, SITE)
        if f in pages:
            if n != 1 or doc.count(P.E) != 1:
                bad.append(f"{rel}: {n} Add to calendar block(s), want 1")
            if not os.path.exists(evf):
                bad.append(f"{rel}: no event.ics")
                continue
            one = io.open(evf, encoding="utf-8", newline="").read()
            shape(one, rel + " event.ics", bad)
            ev = events(one)
            fe = by_uid.get(pages[f][1], {})
            if len(ev) != 1 or ev[0].get("DTSTART;VALUE=DATE") != fe.get("DTSTART;VALUE=DATE") \
                    or ev[0].get("UID") != fe.get("UID"):
                bad.append(f"{rel}: event.ics disagrees with the feed")
            m = re.search(r"dates=(\d{8})%2F(\d{8})", doc)
            if not m or m.group(1) != fe.get("DTSTART;VALUE=DATE"):
                bad.append(f"{rel}: the Google Calendar link's date disagrees with the feed")
        else:
            if n:
                bad.append(f"{rel}: the goal is not open but the page carries Add to calendar")
            if os.path.exists(evf):
                bad.append(f"{rel}: the goal is not open but event.ics remains")
    return bad


def test_pdufa_ics():
    bad = main()
    assert not bad, "PDUFA calendar downloads:\n  " + "\n  ".join(bad[:30])


if __name__ == "__main__":
    b = main()
    print("\n".join(b) if b else "PDUFA calendar downloads: OK")
    sys.exit(1 if b else 0)
