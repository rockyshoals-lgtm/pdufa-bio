# -*- coding: utf-8 -*-
"""build_changes_box.py -- the "Added since your last visit" box (return hook #3, 2026-12-24).

One box, between <!--CHG:B--> and <!--CHG:E-->, on the home page (top of the side column), on /calendar (under its
first paragraph) and on every /ticker hub (under the Follow strip). It lists what was added to pdufa.bio's records in
the last WINDOW days, newest addition first, each line linking its page:

  decision     an FDA decision page with an outcome the FDA or the sponsor stated (the same set as /feed/decisions.xml,
               build_feeds.decision_entries): approval, Complete Response Letter, not approvable letter
  goal_move    a PDUFA goal date that moved (build_date_changes.collect_changes, as on /pdufa-date-changes)
  goal_new     a new PDUFA goal date: a day-precision PDUFA row that entered the dataset
  readout      a clinical readout the company reported (dataset row status Reported, a day-precision date)
  held         a readout row held by a newer company disclosure (held_rows.py)

Each line shows the date the thing happened (the decision or announcement day, the report day, the hold's date), never
the day a row was edited. A line is listed only if that date is within WINDOW days of today (Eastern), so a correction
or a backfill of an old event never shows as news. Wording fixes and corrections are not items at all.

"Added" is the time the item first entered pdufa.bio's records: the decision ledger (_decision_first_recorded.json),
the /changes ledger (_row_history.json via its published copy), else the first run of this script that saw it
(_changes_box_seen.json, committed by the rebuild). The time goes on the line as data-r (UTC). A page rebuild never
moves it.

The list is in the page's HTML, so search engines, AI readers and visitors without JavaScript see it under the plain
label "Latest additions to pdufa.bio". /lib/changes-box.js (deferred) keeps two timestamps in the reader's own
browser (localStorage key pb_lv: this visit and the one before, a visit being 30 minutes apart from the last page
view) and marks the lines added since the previous visit. Nothing is sent anywhere; the clicks are counted as the GA4
event changes_box_click (item kind, new or not, page type). /privacy says so (inject_analytics.py).

Facts only: every line restates fields the linked page or the dataset already carries.

    python build_changes_box.py          # write the box on every page
    python build_changes_box.py --dry    # print the items, write nothing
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
from zoneinfo import ZoneInfo

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
sys.path.insert(0, HERE)
import build_date_changes  # noqa: E402
import build_feeds  # noqa: E402
import build_follow as F  # noqa: E402
from held_rows import held  # noqa: E402

ET = ZoneInfo("America/New_York")
UTC = dt.timezone.utc
WINDOW = 30
N_MAIN, N_HUB = 10, 6
SEEN = os.path.join(HERE, "_changes_box_seen.json")
ROW_HISTORY = os.path.join(SITE, "changes", "data", "row-history.json")
B, E = "<!--CHG:B-->", "<!--CHG:E-->"
STRIP = re.compile(re.escape(B) + ".*?" + re.escape(E), re.S)
DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
KIND_LABEL = {"decision": "FDA decision", "goal_move": "Goal date moved", "goal_new": "New goal date",
              "readout": "Readout reported", "held": "Readout held"}


def pretty(iso):
    d = dt.date.fromisoformat(iso[:10])
    return f"{MON[d.month - 1]} {d.day}, {d.year}"


def short(s, n):
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    return s if len(s) <= n else s[:n - 3].rstrip(" ,;:-(") + "..."


def z(t):
    return t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def rows():
    src = io.open(os.path.join(SITE, "api", "v1", "dataset.mjs"), encoding="utf-8",
                  errors="replace").read().replace("\x00", "")
    return json.loads(src[src.index("["):src.rindex("]") + 1])


def history():
    """Per row id: the time it entered, the time its status became each value, the times its date took each value."""
    try:
        led = json.load(io.open(ROW_HISTORY, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}
    out = {}
    for c in led.get("changes") or []:
        m = re.match(r"^(\d{4}-\d{2}-\d{2}) (\d{2}):(\d{2}) ET$", str(c.get("ts") or ""))
        if not m:
            continue
        t = dt.datetime.fromisoformat(f"{m[1]}T{m[2]}:{m[3]}").replace(tzinfo=ET)
        h = out.setdefault(c.get("id"), {"entered": None, "st": {}, "d": {}})
        if c.get("field") == "row" and c.get("new") == "entered":
            h["entered"] = h["entered"] or t
            h["st"].setdefault(str(c.get("st_now") or ""), t)
        elif c.get("field") == "st":
            h["st"].setdefault(str(c.get("new") or ""), t)
        elif c.get("field") == "d":
            h["d"].setdefault(str(c.get("new") or "")[:10], t)
    return out


def collect(today):
    """Every item whose event date is within WINDOW days, with its first-recorded time (None: not known yet)."""
    lo = today - dt.timedelta(days=WINDOW)
    redir, hubs = F.redirects(), F.hub_tickers()
    hist = history()
    data = rows()
    by_t = {}
    for r in data:
        by_t.setdefault(str(r.get("t") or "").upper(), []).append(r)
    items = []

    dec, _, _ = build_feeds.decision_entries()
    for x in dec:
        if x["cat"] == "PDUFA goal date change":
            continue
        ev = x["published"].astimezone(ET).date()
        if not (lo <= ev <= today):
            continue
        slug = x["link"].rsplit("/", 1)[-1]
        t = slug.split("-", 1)[0].upper()
        title = re.sub(r"\s*\|.*$", "", x["title"]).strip()
        first = x["updated"] if x["updated"] != x["published"] else None
        items.append({"id": "dec:" + slug, "kind": "decision", "t": t, "text": title, "date": ev.isoformat(),
                      "href": "/fda-decision/" + slug, "first": first, "show_date": False})

    for c in build_date_changes.collect_changes():
        when = c.get("changed") or ""
        if not DAY.match(when):
            continue
        ev = dt.date.fromisoformat(when)
        if not (lo <= ev <= today):
            continue
        row = next((r for r in by_t.get(c["t"], []) if r.get("type") == "PDUFA" and str(r.get("d"))[:10] == c["now"]),
                   None)
        first = (hist.get(row["id"], {}).get("d", {}).get(c["now"]) if row else None)
        nm = short(re.sub(r"\s+-\s+\(.*?\)\s*$", "", c["name"]), 90)
        href = F.link_for(row, c["t"], redir, hubs) if row else ""
        items.append({"id": f"chg:{c['t']}/{c['prior']}/{c['now']}", "kind": "goal_move", "t": c["t"],
                      "text": f"{nm}: PDUFA goal date moved from {pretty(c['prior'])} to {pretty(c['now'])}",
                      "date": ev.isoformat(), "href": href or "/pdufa-date-changes", "first": first,
                      "show_date": True})

    for r in data:
        t = str(r.get("t") or "").upper()
        if not t:
            continue
        d = str(r.get("d") or "")[:10]
        h = hist.get(r.get("id"), {})
        if r.get("type") == "PDUFA" and r.get("dp") == "day" and DAY.match(d) and r.get("st") == "Upcoming":
            ent = h.get("entered")
            if ent and lo <= ent.astimezone(ET).date() <= today and d >= today.isoformat():
                nm = short(F.P.drug_label(r), 90)
                items.append({"id": "new:" + r["id"], "kind": "goal_new", "t": t,
                              "text": f"{nm}: PDUFA goal date {pretty(d)}", "date": ent.astimezone(ET).date().isoformat(),
                              "href": F.link_for(r, t, redir, hubs) or "/calendar", "first": ent, "show_date": False})
        if r.get("type") == "Readout" and r.get("st") == "Reported" and r.get("dp") == "day" and DAY.match(d):
            ev = dt.date.fromisoformat(d)
            if lo <= ev <= today:
                oc = str(r.get("oc") or "").strip()
                nm = short(r.get("name"), 100)
                items.append({"id": "rep:" + r["id"], "kind": "readout", "t": t,
                              "text": nm + (f": {oc}" if oc else ": results reported"), "date": d,
                              "href": F.link_for(r, t, redir, hubs) or "/readouts", "first": h.get("st", {}).get("Reported"),
                              "show_date": True})
        hd = held(r) if r.get("type") == "Readout" and r.get("st") != "Reported" else None
        if hd:
            ev = dt.date.fromisoformat(hd["date"])
            if lo <= ev <= today:
                nm = short(r.get("name"), 90)
                items.append({"id": f"held:{r['id']}:{hd['date']}", "kind": "held", "t": t,
                              "text": f"{nm}: held, {str(hd['reason']).strip().rstrip('.')}", "date": hd["date"],
                              "href": F.link_for(r, t, redir, hubs) or "/readouts", "first": None, "show_date": True})
    return items


def stamp(items, now, dry=False):
    """Give every item its first-recorded time; the ledger keeps the first run that saw an item with none known."""
    try:
        seen = json.load(io.open(SEEN, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        seen = {}
    for it in items:
        known = it["first"]
        if known is None:
            s = seen.get(it["id"])
            # first sight: the end of the event's own day (Eastern) if that is earlier than now, so an item this
            # script meets late is not shown as just added (it may be missed as new, never wrongly called new)
            eod = dt.datetime.combine(dt.date.fromisoformat(it["date"]), dt.time(23, 59), ET)
            known = dt.datetime.fromisoformat(s.replace("Z", "+00:00")) if s else min(now, eod)
        seen.setdefault(it["id"], z(known))
        it["first"] = known
    if not dry:
        io.open(SEEN, "w", encoding="utf-8").write(json.dumps(seen, indent=0, sort_keys=True) + "\n")
    items.sort(key=lambda i: (i["first"], i["date"], i["id"]), reverse=True)
    return items


CSS = (".chgb{margin:0 0 14px;padding:12px 14px;border:1px solid #2a4366;border-radius:10px}"
       ".chgb h2{font-size:15px;margin:0 0 8px}.chgb ul{list-style:none;margin:0;padding:0}"
       ".chgb li{margin:0 0 7px;font-size:13px;line-height:1.45}.chgb li a{color:#e3ba5e}"
       ".chgb .chk{color:#a7bcd9}.chgb .chn{display:none;margin-right:6px;padding:0 6px;border-radius:4px;"
       "font-size:11px;font-weight:700;color:#0b1626;background:#46d17f}.chgb li.isnew .chn{display:inline}"
       ".chgb .chm{font-size:12px;color:#a7bcd9;margin:8px 0 0}.chgb .chm a{color:#e3ba5e}"
       ".chgb a:focus-visible{outline:2px solid currentColor;outline-offset:2px}")


def line(it):
    when = f" ({pretty(it['date'])})" if it["show_date"] else ""
    lab = KIND_LABEL[it["kind"]]
    txt = f"{html.escape(it['t'])} · {html.escape(it['text'])}{html.escape(when)}"
    return (f'<li data-r="{z(it["first"])}"><span class="chn">New</span><span class="chk">{lab}:</span> '
            f'<a href="{html.escape(it["href"])}" data-chg="{it["kind"]}" data-t="{html.escape(it["t"])}">{txt}</a></li>')


def box(items, n, today):
    if not items:
        return ""
    shown = items[:n]
    more = ' data-more="1"' if len(items) > n else ""
    return (f'{B}<style>{CSS}</style><section class="chgb" data-chgbox{more} aria-labelledby="chgb-h">'
            f'<h2 id="chgb-h" data-chg-h>Latest additions to pdufa.bio</h2>'
            f'<ul>{"".join(line(i) for i in shown)}</ul>'
            f'<p class="chm" data-chg-m>Decisions, goal dates and readouts added in the last {WINDOW} days, newest '
            f'addition first, as of {pretty(today.isoformat())} (Eastern). Every decision and goal-date change: '
            f'<a href="/feed" data-chg="more">/feed</a>.</p>'
            f'<script src="/lib/changes-box.js" defer></script></section>{E}')


HOME_ANCHOR = "<aside>"
CAL_ANCHOR = "<!--LEDE:END-->"


def put(path, blk, anchor):
    doc = io.open(path, encoding="utf-8", errors="replace").read()
    base = STRIP.sub("", doc)
    i = base.find(anchor)
    if i < 0:
        return False
    new = base[:i + len(anchor)] + blk + base[i + len(anchor):] if blk else base
    if new != doc:
        io.open(path, "w", encoding="utf-8").write(new)
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    now = dt.datetime.now(UTC).replace(microsecond=0)
    today = now.astimezone(ET).date()
    items = stamp(collect(today), now, a.dry)
    print(f"changes box: {len(items)} items in the last {WINDOW} days")
    for it in items[:N_MAIN]:
        print(" ", z(it["first"]), it["kind"], it["t"], it["text"][:80], it["href"])
    if a.dry:
        return
    main_box, hub_box = box(items, N_MAIN, today), box(items, N_HUB, today)
    ok = put(os.path.join(SITE, "index.html"), main_box, HOME_ANCHOR)
    print("home:", "ok" if ok else "anchor missing")
    ok = put(os.path.join(SITE, "calendar", "index.html"), main_box, CAL_ANCHOR)
    print("calendar:", "ok" if ok else "anchor missing")
    n = 0
    for p in glob.glob(os.path.join(SITE, "ticker", "*", "index.html")):
        if put(p, hub_box, F.E):
            n += 1
    print(f"ticker hubs: {n}")


if __name__ == "__main__":
    main()
