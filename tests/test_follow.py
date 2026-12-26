# -*- coding: utf-8 -*-
"""CI guard: the "Follow a ticker" feeds and blocks say what the dataset says (2026-12-20, build_follow.py).

Fails if the home page's upcoming rows lack their Follow links (2026-12-25) or one points at a hub with no strip; if a
/calendar/ticker/{T}.ics feed is malformed (a line over 75 octets, a bare LF, unbalanced blocks, no
component), differs from what build_follow.py would write from today's dataset (DTSTAMP aside), carries price, run-up,
odds or cash wording, or puts a catalyst known only to a year on a single day; if a feed a page links to is missing;
if a /ticker hub, /pdufa event page or /fda-decision page lacks its one block or carries one that differs from today's;
or if a link in a block points at a page that does not exist.

    python tests/test_follow.py
"""
import glob
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import build_follow as W  # noqa: E402
import build_upcoming_csv as U  # noqa: E402

SITE = W.SITE
STAMP = re.compile(r"^DTSTAMP:.*$", re.M)
BAD = re.compile(r"run-up|runup|probabilit|\bodds\b|implied vol|share price|stock price|\$\d|\bcash\b", re.I)


def block_of(doc):
    found = W.STRIP.findall(doc)
    return found


def check_feed(path, want, fails):
    raw = io.open(path, encoding="utf-8", newline="").read()
    name = os.path.relpath(path, SITE)
    if STAMP.sub("", raw) != STAMP.sub("", want):
        fails.append(f"{name}: differs from what build_follow.py writes from today's dataset")
    if re.search(r"(?<!\r)\n", raw):
        fails.append(f"{name}: bare LF")
    for ln in raw.split("\r\n"):
        if len(ln.encode("utf-8")) > 75:
            fails.append(f"{name}: line over 75 octets")
            break
    for tag in ("VCALENDAR", "VEVENT", "VTIMEZONE"):
        if raw.count(f"BEGIN:{tag}") != raw.count(f"END:{tag}"):
            fails.append(f"{name}: unbalanced {tag}")
    if "BEGIN:VTIMEZONE" not in raw:
        fails.append(f"{name}: no component (an empty calendar must keep its VTIMEZONE)")
    text = raw.replace("\r\n ", "")
    for ln in text.split("\r\n"):
        if ln.startswith(("SUMMARY:", "DESCRIPTION:")) and BAD.search(ln.replace("\\,", ",")):
            fails.append(f"{name}: price, run-up, odds or cash wording: {ln[:90]}")
            break


def main():
    fails = []
    rows = U.load_rows()
    today = U.eastern_today()
    hubs = W.hub_tickers()
    redir = W.redirects()
    names = W.company_of(rows)
    events = W.feed_events(rows, today)
    W.EMAILABLE.clear()
    W.EMAILABLE.update(str(r.get("t") or "").upper() for r in rows if r.get("type") == "PDUFA" and W.is_next(r, today))

    feeds = {os.path.basename(f)[:-4] for f in glob.glob(os.path.join(W.FEED_DIR, "*.ics"))}
    for t in sorted((hubs | set(events)) if W.TICKER_FEEDS else set()):
        if W.TICKER.match(t) and t not in feeds:
            fails.append(f"/calendar/ticker/{t}.ics missing")
    for t in sorted(feeds):
        check_feed(os.path.join(W.FEED_DIR, t + ".ics"), W.feed_text(t, names.get(t, ""), events.get(t, []), redir.get(f"/ticker/{t}", "")), fails)

    # year-only rows never become a one-day entry
    year_ids = {str(r.get("id")) for r in rows if (r.get("dp") or "day") not in ("day", "month", "quarter")
                and r.get("type") != "PDUFA" and r.get("id")}
    for t in sorted(feeds):
        raw = io.open(os.path.join(W.FEED_DIR, t + ".ics"), encoding="utf-8").read().replace("\r\n ", "")
        for uid in re.findall(r"^UID:(.*)@pdufa\.bio\r?$", raw, re.M):
            if uid.replace("\\", "") in year_ids:
                fails.append(f"{t}.ics: year-only catalyst {uid} sits on a single day")

    def want_block(doc, inner):
        got = block_of(doc)
        return got, (W.wrap(inner) if inner else None)

    checked = 0
    for t in sorted(hubs):
        f = os.path.join(SITE, "ticker", t, "index.html")
        doc = io.open(f, encoding="utf-8", errors="replace").read()
        inner = "" if f"/ticker/{t}" in redir else W.strip_for(t, names.get(t, ""))
        got, want = want_block(doc, inner)
        checked += 1
        if want is None:
            if got:
                fails.append(f"/ticker/{t}: redirected hub still carries a Follow block")
        elif got != [want]:
            fails.append(f"/ticker/{t}: Follow block missing, repeated or stale ({len(got)} found)")
    for f in sorted(glob.glob(os.path.join(SITE, "pdufa", "*", "index.html"))):
        slug = os.path.basename(os.path.dirname(f))
        doc = io.open(f, encoding="utf-8", errors="replace").read()
        t = W.pdufa_ticker(slug, feeds) if W.TICKER_FEEDS else ""
        got = block_of(doc)
        anchored = any(a in doc for a in ("<!--ICS:E-->", "<!--MDCOPY:E-->", "<h2>Key facts</h2>"))
        want = (W.wrap(W.follow_strip(t, names.get(t, ""))) if anchored else None) if t else \
            (f"{W.B}{W.JS}{W.E}" if "<!--ICS:E-->" in doc else None)
        if want is None and got:
            fails.append(f"/pdufa/{slug}: Follow block without a ticker feed or Add to calendar block")
        if len(got) > 1 or (got and got[0] != want) or (want and not got):
            fails.append(f"/pdufa/{slug}: Follow block repeated or stale")
        if W.TICKER_FEEDS and "<!--ICS:E-->" in doc and not got:
            fails.append(f"/pdufa/{slug}: has Add to calendar but no Follow strip")
        checked += 1
    for f in sorted(glob.glob(os.path.join(SITE, "fda-decision", "*", "index.html"))):
        m = W.DECISION_DIR.match(os.path.basename(os.path.dirname(f)))
        t = m.group(1).upper() if m else ""
        doc = io.open(f, encoding="utf-8", errors="replace").read()
        got = block_of(doc)
        if t in feeds or (not W.TICKER_FEEDS and W.TICKER.match(t)):
            want = W.wrap(W.whats_next(t, names.get(t, ""), rows, today, redir, hubs))
            if got != [want]:
                fails.append(f"/fda-decision/{os.path.basename(os.path.dirname(f))}: What's next missing or stale")
        checked += 1
        for blk in got:
            for href in re.findall(r'href="([^"]+)"', blk):
                if href.startswith("/") and not W.page_exists(href.split("?")[0].split("#")[0]):
                    fails.append(f"/fda-decision/{os.path.basename(os.path.dirname(f))}: dead link {href}")
            for tk in re.findall(r"/calendar/ticker/([A-Z0-9.]+)\.ics", blk):
                if tk not in feeds:
                    fails.append(f"feed {tk}.ics linked but missing")

    # 2026-12-25: the home page's upcoming rows get a Follow link in the browser from one block before the list
    # (build_follow.home_follow); the rows' HTML must stay as the board writes it.
    hdoc = io.open(os.path.join(SITE, "index.html"), encoding="utf-8", errors="replace").read()
    want_home, home_ticks = W.home_follow(hdoc, feeds if W.TICKER_FEEDS else set(), redir)
    if want_home != hdoc:
        fails.append("home page: the Follow block before Next FDA decisions is missing or stale")
    for t in home_ticks:
        try:
            h = io.open(os.path.join(SITE, "ticker", t, "index.html"), encoding="utf-8", errors="replace").read()
        except OSError:
            h = ""
        if 'id="follow"' not in h:
            fails.append(f"home page: Follow for {t} points at /ticker/{t}#follow, which has no Follow strip")
    if 'class="rwf"' in hdoc or 'class="rwfl"' in hdoc:
        fails.append("home page: a row is wrapped in the HTML (the board reads the list to its first </div>)")
    # every upcoming row sits inside the list (red team of #976: wrapped rows left stale copies outside it)
    hs = hdoc.find(W.HOME_LIST_H)
    sec = hdoc[hs:hdoc.find("</section>", hs)] if hs >= 0 else ""
    ls = sec.find(W.HOME_LIST)
    in_list = sec[ls:sec.find("</div>", ls)].count('<a class="row"') if ls >= 0 else 0
    if sec.count('<a class="row"') != in_list:
        fails.append(f"home page: {sec.count('<a class=' + chr(34) + 'row' + chr(34)) - in_list} upcoming row(s) "
                     "sit outside the Next FDA decisions list")
    checked += 1

    if fails:
        print("FOLLOW feeds/blocks: FAIL")
        print("  fix: python build_follow.py")
        for x in fails[:60]:
            print("  -", x)
        return 1
    print(f"Follow feeds and blocks: OK ({len(feeds)} feeds, {checked} pages checked)")
    return 0


def test_follow():
    assert main() == 0


if __name__ == "__main__":
    sys.exit(main())
