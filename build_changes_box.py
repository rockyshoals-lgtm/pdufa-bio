# -*- coding: utf-8 -*-
"""build_changes_box.py -- the "Added since your last visit" box (return hook #3, 2026-12-24).

One box, between <!--CHG:B--> and <!--CHG:E-->, on the home page (side column, under the past-due box), on /calendar
(after the open months) and on every /ticker hub (after the hub's own catalyst lists). It lists what was added to pdufa.bio's records in
the last WINDOW days, newest first, each line linking its page:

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
label "Latest additions to pdufa.bio", with no "New" mark on any line. /lib/changes-box.js (deferred) keeps two
times in the reader's own browser (localStorage key pb_lv: the latest view of a page with the box, and the last such
view of the visit before; a visit ends after 30 minutes without one) and adds a "New" badge to the lines added since
that previous visit. The times are never sent; a click on a line is counted as the GA4 event changes_box_click (item
kind, whether the line had the badge, ticker, page type). /privacy says so (inject_analytics.py).

A goal date that entered the dataset late (an OMW back-fill) is dated by the sponsor's announcement, read from the
row's own source fields, and is left out if that day is older than the window. A ticker hub lists that ticker's own
additions first.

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
KIND_LABEL = {"decision": "FDA decision", "goal_move": "Goal date", "goal_new": "Goal date",
              "readout": "Readout", "held": "Readout"}


def pretty(iso):
    d = dt.date.fromisoformat(iso[:10])
    return f"{MON[d.month - 1]} {d.day}, {d.year}"


def short(s, n):
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    if len(s) <= n:
        return s
    cut = s[:n - 1]
    cut = cut[:cut.rfind(" ")] if " " in cut[n // 2:] else cut
    return cut.rstrip(" ,;:-(/") + "\u2026"


def z(t):
    return t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def rows():
    src = io.open(os.path.join(SITE, "api", "v1", "dataset.mjs"), encoding="utf-8",
                  errors="replace").read().replace("\x00", "")
    return json.loads(src[src.index("["):src.rindex("]") + 1])


SUPP = re.compile(r"efficacy supplement|supplemental (?:Biologics License |New Drug )?Application|supplemental "
                  r"regulatory application|\bs(?:BLA|NDA)\b|supplement approval|\bsupplements?\b on", re.I)
OWN_BLOCKS = re.compile(r"<head.*?</head>|<nav.*?</nav>|<footer.*?</footer>|<!--(CHG|FOLLOW):B-->.*?<!--\1:E-->", re.S)


def page_facts(slug):
    """The key facts of an /fda-decision page (its kv rows, as plain text) and whether the page calls the
    application a supplement (a new use of an approved drug), so the line never reads as a first approval."""
    try:
        doc = io.open(os.path.join(SITE, "fda-decision", slug, "index.html"), encoding="utf-8", errors="replace").read()
    except OSError:
        return {}, False
    kv = {build_feeds.text(k): build_feeds.text(v)
          for k, v in re.findall(r'<div class="kv"><span>(.*?)</span><b[^>]*>(.*?)</b></div>', doc)}
    return kv, bool(SUPP.search(OWN_BLOCKS.sub(" ", doc)))


ANN = (re.compile(r"Announced by the sponsor (\d{4}-\d{2}-\d{2})"), re.compile(r"(\d{4}-\d{2}-\d{2})"))
URL_DAY = re.compile(r"/(20\d\d)/(\d\d)/(\d\d)/")


def announced(r):
    """The day the sponsor announced a PDUFA row's goal date, from the row's own source fields; None if not stated.
    A row that entered the dataset late (an OMW back-fill) is dated by this, so it is never shown as recent news."""
    d = r.get("_d") or {}
    for pat, field in ((ANN[0], "source_note"), (ANN[0], "goal_note"), (ANN[1], "source")):
        m = pat.search(str(d.get(field) or ""))
        if m:
            try:
                return dt.date.fromisoformat(m.group(1))
            except ValueError:
                pass
    m = URL_DAY.search(str(d.get("source_url") or ""))
    if m:
        try:
            return dt.date(int(m[1]), int(m[2]), int(m[3]))
        except ValueError:
            return None
    return None


_TXT = {}
LONG = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
        "November", "December"]


def page_text(href):
    """The plain text of the page a line links (its own box left out), lower-cased, for the same-fact check."""
    u = href.split("#")[0]
    if u not in _TXT:
        p = os.path.join(SITE, u.strip("/"), "index.html")
        if not os.path.isfile(p):
            p = os.path.join(SITE, u.strip("/") + ".html")
        try:
            doc = io.open(p, encoding="utf-8", errors="replace").read()
        except OSError:
            doc = ""
        doc = OWN_BLOCKS.sub(" ", doc)
        doc = re.sub(r"<script.*?</script>|<style.*?</style>", " ", doc, flags=re.S)
        _TXT[u] = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", doc))).lower()
    return _TXT[u]


def day_forms(iso):
    d = dt.date.fromisoformat(iso)
    return [iso, f"{LONG[d.month - 1]} {d.day}, {d.year}".lower(), f"{MON[d.month - 1]} {d.day}, {d.year}".lower()]


def shows(href, fact):
    """True if the linked page states the line's fact: a readout's name, or a goal date in any of its forms."""
    txt = page_text(href)
    if not txt:
        return False
    if isinstance(fact, list):
        return any(f in txt for f in fact)
    return fact in txt


def name_key(name):
    return re.sub(r"\s+", " ", html.unescape(str(name or ""))).strip().lower()[:40]


def readout_page(r, t, redir, hubs):
    """The first page that shows this readout: its ticker hub's readouts section, its month on /readouts, /readouts."""
    key = name_key(r.get("name"))
    cands = []
    hub = F.link_for(r, t, redir, hubs)
    if hub:
        cands.append(hub + ("#readouts" if 'id="readouts"' in io.open(
            os.path.join(SITE, hub.strip("/"), "index.html"), encoding="utf-8", errors="replace").read() else "")
            if os.path.isfile(os.path.join(SITE, hub.strip("/"), "index.html")) else hub)
    d = str(r.get("d") or "")
    if DAY.match(d):
        cands.append(f"/readouts/{d[:4]}/{LONG[int(d[5:7]) - 1].lower()}")
    cands.append("/readouts")
    for c in cands:
        if F.page_exists(c.split("#")[0]) and shows(c, key):
            return c
    return ""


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
    lo = today - dt.timedelta(days=WINDOW - 1)   # 30 days counting today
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
        kv, supp = page_facts(slug)
        drug = short(kv.get("Drug / candidate") or re.sub(r"\s*\|.*$", "", x["title"]), 90)
        fda_d = build_feeds.fdate(kv.get("FDA decision date", ""))
        when = (f"FDA action {pretty(fda_d.isoformat())}" if fda_d else f"announced {pretty(ev.isoformat())}")
        word = {"Approved": "supplement approved" if supp else "approved",
                "Complete Response Letter": "Complete Response Letter",
                "Not approvable letter": "not approvable letter"}[x["cat"]]
        first = x["updated"] if x["updated"] != x["published"] else None
        items.append({"id": "dec:" + slug, "kind": "decision", "t": t,
                      "text": f"{drug}: {word}",
                      "date": ev.isoformat(), "href": "/fda-decision/" + slug, "first": first, "show_date": False,
                      "when": when})

    moved = set()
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
        if row:
            moved.add(row["id"])
        nm = short(re.sub(r"\s+-\s+\(.*?\)\s*$", "", c["name"]), 90)
        href = F.link_for(row, c["t"], redir, hubs) if row else ""
        items.append({"id": f"chg:{c['t']}/{c['prior']}/{c['now']}", "kind": "goal_move", "t": c["t"],
                      "text": f"{nm}: PDUFA goal date moved from {pretty(c['prior'])} to {pretty(c['now'])}",
                      "date": ev.isoformat(), "href": href or "/pdufa-date-changes", "first": first,
                      "show_date": True, "when": f"change dated {pretty(ev.isoformat())}",
                      "fact": day_forms(c["now"])})

    for r in data:
        t = str(r.get("t") or "").upper()
        if not t:
            continue
        d = str(r.get("d") or "")[:10]
        h = hist.get(r.get("id"), {})
        if r.get("type") == "PDUFA" and r.get("dp") == "day" and DAY.match(d) and r.get("st") == "Upcoming":
            ent = h.get("entered")
            ann = announced(r)
            if (ent and ann and lo <= ann <= today and d >= today.isoformat()
                    and r.get("id") not in moved):
                nm = short(F.P.drug_label(r), 90)
                items.append({"id": "new:" + r["id"], "kind": "goal_new", "t": t,
                              "text": f"{nm}: PDUFA goal date {pretty(d)}", "date": ann.isoformat(),
                              "href": F.link_for(r, t, redir, hubs) or "/calendar", "first": ent, "show_date": False,
                              "fact": day_forms(d),
                              "when": f"announced {pretty(ann.isoformat())}"})
        if r.get("type") == "Readout" and r.get("st") == "Reported" and r.get("dp") == "day" and DAY.match(d):
            ev = dt.date.fromisoformat(d)
            if lo <= ev <= today:
                oc = str(r.get("oc") or "").strip()
                nm = short(r.get("name"), 100)
                items.append({"id": "rep:" + r["id"], "kind": "readout", "t": t,
                              "text": nm + (f": {oc}" if oc else ""), "date": d, "when": f"reported {pretty(d)}",
                              "href": readout_page(r, t, redir, hubs), "first": h.get("st", {}).get("Reported"),
                              "fact": name_key(r.get("name")),
                              "show_date": True})
        hd = held(r) if r.get("type") == "Readout" and r.get("st") != "Reported" else None
        if hd:
            ev = dt.date.fromisoformat(hd["date"])
            if lo <= ev <= today:
                nm = short(r.get("name"), 90)
                items.append({"id": f"held:{r['id']}:{hd['date']}", "kind": "held", "t": t,
                              "text": f"{nm}: held, {str(hd['reason']).strip().rstrip('.')}", "date": hd["date"],
                              "when": f"disclosed {pretty(hd['date'])}",
                              "href": readout_page(r, t, redir, hubs), "first": None, "show_date": True,
                              "fact": name_key(r.get("name"))})
    # every line links a page that states the same fact; a line whose page does not is left out, not mislinked
    return [i for i in items if i["href"] and (i["kind"] == "decision" or shows(i["href"], i["fact"]))]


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
    cut = z(now - dt.timedelta(days=WINDOW * 3))
    seen = {k: v for k, v in seen.items() if v >= cut}   # a stamp is never earlier than its event day
    if not dry:
        io.open(SEEN, "w", encoding="utf-8").write(json.dumps(seen, indent=0, sort_keys=True) + "\n")
    items.sort(key=lambda i: (i["date"], i["first"], i["id"]), reverse=True)   # newest event first
    return items


CSS = (".chgb{margin:0 0 14px;padding:12px 14px;border:1px solid #2a4366;border-radius:10px}"
       ".chgb h2{font-size:15px;margin:0 0 8px}.chgb ul{list-style:none;margin:0;padding:0}"
       ".chgb li{margin:0 0 7px;padding-left:8px;border-left:3px solid transparent;font-size:13px;line-height:1.45}"
       ".chgb li a{color:#e3ba5e}.chgb .chk{color:#a7bcd9}.chgb li.isnew{border-left-color:#46d17f}"
       ".chgb li.isnew .chk{color:#46d17f;font-weight:700}"
       ".chgb .chn{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}"
       ".chgb .chm{font-size:12px;color:#a7bcd9;margin:8px 0 0}.chgb .chm a{color:#e3ba5e}"
       ".chgb a:focus-visible{outline:2px solid currentColor;outline-offset:2px}")


def line(it):
    when = f" ({it['when']})" if it.get("when") else f" ({pretty(it['date'])})" if it["show_date"] else ""
    lab = KIND_LABEL[it["kind"]]
    txt = f"{html.escape(it['t'])} · {html.escape(it['text'])}{html.escape(when)}"
    return (f'<li data-r="{z(it["first"])}"><span class="chk">{lab}:</span> '
            f'<a href="{html.escape(it["href"])}" data-chg="{it["kind"]}" data-t="{html.escape(it["t"])}">{txt}</a></li>')


def pick(items, n, t=None, self_href=None):
    """The lines for one box: on a ticker hub, that ticker's own additions first, then the site's; never a link to the
    page the box is on."""
    pool = [i for i in items if i["href"] != self_href]
    if t:
        own = [i for i in pool if i["t"] == t]
        pool = own + [i for i in pool if i["t"] != t]
    return pool[:n], len(pool) > n


def box(items, n, today, t=None, self_href=None):
    shown, more = pick(items, n, t, self_href)
    more = ' data-more="1"' if more else ""
    body = (f'<ul>{"".join(line(i) for i in shown)}</ul>' if shown else
            f'<p class="chm">Nothing was added to pdufa.bio\'s records in the last {WINDOW} days.</p>')
    order = (f"{html.escape(t)}\'s own additions first, then the site\'s, newest first" if t else
             "newest first")
    return (f'{B}<style>{CSS}</style><section class="chgb" data-chgbox{more} aria-labelledby="chgb-h">'
            f'<h2 id="chgb-h" data-chg-h>Latest additions to pdufa.bio</h2>{body}'
            f'<p class="chm" data-chg-m>Decisions, goal dates and readouts added in the last {WINDOW} days, {order}, '
            f'as of {pretty(today.isoformat())} (Eastern). Every decision and goal-date change: '
            f'<a href="/feed" data-chg="more">/feed</a>.</p>'
            f'<script src="/lib/changes-box.js" defer></script></section>{E}')


# Where the box goes: home, under the past-due box at the top of the side column (build_home_past_due.py keeps that
# box first); /calendar, after the open months, so the page still opens on its dates (test_calendar_dates_first);
# a ticker hub, after the hub's own catalyst lists, ahead of the run-up and question sections.
HOME_ANCHORS = ["<!--PASTDUE:END-->", "<aside>"]
CAL_ANCHORS = ["<!--CALSHAPE:MONTHS:END-->", "<!--LEDE:END-->"]   # after the open months, ahead of the 2027+ list
HUB_ANCHORS = [("<!--STOCKRUNUP:BEGIN-->", False), ("<!--TICKERFAQ:BEGIN-->", False), (F.E, True)]


def put(path, blk, anchors):
    doc = io.open(path, encoding="utf-8", errors="replace").read()
    base = STRIP.sub("", doc)
    for a in anchors:
        anchor, after = a if isinstance(a, tuple) else (a, True)
        i = base.find(anchor)
        if i < 0:
            continue
        j = i + len(anchor) if after else i
        new = base[:j] + blk + base[j:]
        if new != doc:
            io.open(path, "w", encoding="utf-8").write(new)
        return True
    return False


def hub_ticker(path):
    return os.path.basename(os.path.dirname(path))


def build_all(items, today):
    """{path: box} for every page the box goes on (also used by the guard)."""
    out = {os.path.join(SITE, "index.html"): (box(items, N_MAIN, today), HOME_ANCHORS),
           os.path.join(SITE, "calendar", "index.html"): (box(items, N_MAIN, today, self_href="/calendar"), CAL_ANCHORS)}
    for p in glob.glob(os.path.join(SITE, "ticker", "*", "index.html")):
        t = hub_ticker(p)
        out[p] = (box(items, N_HUB, today, t=t, self_href=f"/ticker/{t}"), HUB_ANCHORS)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    now = dt.datetime.now(UTC).replace(microsecond=0)
    today = now.astimezone(ET).date()
    items = stamp(collect(today), now, a.dry)
    print(f"changes box: {len(items)} items in the last {WINDOW} days")
    for it in items[:N_MAIN]:
        print(" ", z(it["first"]), it["kind"], it["t"], it["text"][:90], it.get("when", ""), it["href"])
    if a.dry:
        return
    n = miss = 0
    for p, (blk, anchors) in build_all(items, today).items():
        if put(p, blk, anchors):
            n += 1
        else:
            miss += 1
            print("  no anchor:", os.path.relpath(p, SITE))
    print(f"box written on {n} pages ({miss} without an anchor)")


if __name__ == "__main__":
    main()
