# -*- coding: utf-8 -*-
"""Guard: /acquisitions says only what acquisitions.json holds, and every deal there has a source and a sane status.

2027-01-01 (David: "build out our into moat of ... mergers and acquisitions"). Checks:
  * data: unique ids; real dates, none in the future; a closed deal has a closing and its source, an ended one a date,
    a reason and its source, an open one neither; every source is an https link with the quote behind it; the numbers in
    the terms come from that deal's quotes; no dashes, no rumor or opinion words; every deal is in scope by date
  * pages: the hub's counts, each open, closed and ended row, and one full entry per deal on exactly one year page
  * an open deal not re-read for more than 45 days is a warning (never a blocked rebuild)
  * the ticker, decision and goal-date pages that name a deal name a real one, with its current status
  * the CSV has one row per deal

    python tests/test_acquisitions.py          (PLANT=1 marks an open deal closed on the hub; the guard must fail)
"""
import collections
import csv
import glob
import html
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import build_acquisitions as B  # noqa: E402
from site_dates import eastern_today  # noqa: E402

SITE = os.path.join(HERE, "pdufa_site_src")
STALE_DAYS = 45
BANNED = re.compile(r"\b(rumou?r|reportedly|attractive|bargain|undervalued|overvalued|upside|steep premium|should (?:buy|sell)"
                    r"|strategic|transformative|bold)\b", re.I)
SHOWN = ("terms", "expected_close", "closed_text", "ended_why", "after", "status_note", "buyer_short", "target_short",
         "headline_basis")


def ok_src(s):
    return bool(s) and str(s.get("url") or "").startswith("https://") and len(str(s.get("quote") or "")) >= 15


MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"


def nums(s):
    """Numbers standing on their own: '$1.15 billion' -> 1.15; the 3 in 'Q3' or 'BPL-003' is not one."""
    return {float(x) for x in re.findall(r"(?<![A-Za-z0-9.\-])\d+(?:\.\d+)?(?![A-Za-z0-9\-]*[A-Za-z]-?\d)", s.replace(",", ""))}


def unquoted_numbers(d):
    """Numbers in the shown terms that appear in none of the deal's quotes, at any power of a thousand."""
    q = nums(re.sub(r"(?<=\d)(?=[a-z])", " ", " ".join([d["terms_quote"]] + [str((d.get(k) or {}).get("quote") or "") for k in
             ("announced_source", "closed_source", "ended_source", "expected_close_source")])))
    shown = re.sub(r"(?:" + MONTHS + r")(?: \d{1,2},)? 20\d\d|\b20\d\d\b|\bPhase \d|\bQ\d\b|\b\d-K\b|\bChapter 11\b", " ", d["terms"])
    return sorted(n for n in nums(shown) if not any(abs(n - v * m) < 1e-6 * max(1, n) for v in q
                                                    for m in (1, 1e3, 1e6, 1e9, 1e-3, 1e-6, 1e-9)))


def data_checks(deals, today):
    f = []
    dup = [k for k, n in collections.Counter(d["id"] for d in deals).items() if n > 1]
    if dup:
        f.append(f"duplicate ids {dup}")
    for d in deals:
        i, st = d["id"], d["status"]
        a = B.d_of(d["announced"])
        if not re.fullmatch(r"[a-z0-9-]+", i):
            f.append(f"{i}: id is not a clean anchor")
        if not a or a > today:
            f.append(f"{i}: announced {d['announced']!r}")
        if d["kind"] not in ("acquisition", "merger", "asset purchase") or st not in ("announced", "closed", "ended"):
            f.append(f"{i}: kind {d['kind']!r}, status {st!r}")
        if not ok_src(d["announced_source"]):
            f.append(f"{i}: no announcement source with a quote")
        last = B.last_day(d)
        if (B.d_of(last) or today) > today:
            f.append(f"{i}: closed or ended in the future ({last})")
        if st == "closed" and not (B.closed_words(d) and ok_src(d["closed_source"]) and not d["ended"]):
            f.append(f"{i}: closed without a closing time and its source")
        if st == "ended" and not (B.d_of(d["ended"]) and d["ended_why"] and ok_src(d["ended_source"]) and not d["closed"]):
            f.append(f"{i}: ended without a date, a reason and a source")
        if st == "announced":
            if d["closed"] or d["ended"] or d.get("closed_text"):
                f.append(f"{i}: open, yet has a closing or an end")
            if d["expected_close"] and not ok_src(d["expected_close_source"]):
                f.append(f"{i}: an expected closing with no source")
            # a warning, never a blocked rebuild: the page prints the day each status was checked
            if (today - (B.d_of(d["checked"]) or today)).days > STALE_DAYS:
                print(f"WARN {i}: open deal last checked {d['checked']}; read its latest status (every OMW run does)")
        if st != "announced" and last < "2026-01-01" and a and a.year < 2026:
            f.append(f"{i}: over before January 1, 2026, out of scope")
        if not (d["buyer_ticker"] or d["target_ticker"] or d["buyer_listing"] not in ("", "private")
                or d["target_listing"] not in ("", "private") or "listed" in d.get("read_notes", "").lower()):
            f.append(f"{i}: neither side is shown as publicly traded")
        for n in d.get("next_dates") or []:
            if not B.d_of(n["date"]) or not str(n["url"]).startswith("https://") or not n["quote"] or not n["what"]:
                f.append(f"{i}: a deal date without a day, a source or a quote")
        shown = " ".join(str(d.get(k) or "") for k in SHOWN)
        if re.search("[\u2013\u2014]", shown):
            f.append(f"{i}: a dash used as punctuation")
        if BANNED.search(shown):
            f.append(f"{i}: opinion or rumor word {BANNED.search(shown).group(0)!r}")
        if not d["terms"]:
            f.append(f"{i}: no terms line")
        miss = unquoted_numbers(d)
        if miss:
            f.append(f"{i}: number(s) {miss} in the terms have no quote behind them (terms_quote)")
    return f


def text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()


def read(*p):
    return io.open(os.path.join(SITE, "acquisitions", *p, "index.html"), encoding="utf-8").read()


def page_checks(deals, plant=False):
    f = []
    hub = read()
    if plant:
        hub = hub.replace(" still open, ", " still open, 9", 1)
    c = collections.Counter(d["status"] for d in deals)
    m = re.search(r"holds (\d+) mergers and acquisitions.*?: (\d+) still open, (\d+) closed and (\d+) ended", text(hub))
    want = [len(deals), c["announced"], c["closed"], c["ended"]]
    if not m or [int(x) for x in m.groups()] != want:
        f.append(f"hub counts {m and m.groups()} are not the file's {want}")
    rows = dict(re.findall(r'<tr data-deal-row="([^"]+)">(.*?)</tr>', hub, re.S))
    by = {d["id"]: d for d in deals}
    # a deal first announced after it closed says so, or its two days read as an error (Gilead / Tentarix, 2027-01-01)
    for d in deals:
        if d["status"] == "closed" and len(d["closed"]) == 10 and d["closed"] < d["announced"]:
            y = max(B.FIRST_YEAR, int(d["announced"][:4]))
            m = re.search(rf'id="{d["id"]}".*?</div>', read(str(y)), re.S)
            if not m or "before it was announced" not in m.group(0):
                f.append(f"{d['id']}: closed before its announcement and the card does not say so")
    need = {d["id"] for d in deals if d["status"] != "closed"} | \
        {d["id"] for d in sorted((d for d in deals if d["status"] == "closed"), key=B.last_day, reverse=True)[:B.RECENT_CLOSED]}
    if set(rows) != need:
        f.append(f"hub rows differ from the file: missing {sorted(need - set(rows))[:5]}, extra {sorted(set(rows) - need)[:5]}")
    for i, r in rows.items():
        if i in by and B.short(by[i]["announced"]) not in text(r) and by[i]["status"] != "ended":
            f.append(f"hub row {i} lost its announcement day")
    cards = collections.Counter()
    for p in glob.glob(os.path.join(SITE, "acquisitions", "20*", "index.html")):
        y = os.path.basename(os.path.dirname(p))
        doc = io.open(p, encoding="utf-8").read()
        for i, body in re.findall(r'<div class="deal" id="([^"]+)"[^>]*>(.*?)</div>', doc, re.S):
            cards[i] += 1
            d, t = by.get(i), text(body)
            if not d:
                f.append(f"{y}: entry {i} is not in the file")
                continue
            if text(d["terms"]) not in t or text(B.status_words(d)) not in t or d["announced_source"]["url"] not in html.unescape(body):
                f.append(f"{y}: entry {i} does not show the file's terms, status and source")
            if not B.year_path(d).startswith(f"/acquisitions/{y}#"):
                f.append(f"{i} is on /acquisitions/{y}, its links go to {B.year_path(d)}")
    miss = [d["id"] for d in deals if cards[d["id"]] != 1]
    if miss:
        f.append(f"{len(miss)} deal(s) without exactly one full entry: {miss[:5]}")
    with io.open(os.path.join(SITE, "acquisitions", "data", "biotech-acquisitions.csv"), encoding="utf-8") as fh:
        got = list(csv.reader(fh))
    if got[0] != B.COLUMNS or sorted(r[0] for r in got[1:]) != sorted(by):
        f.append("the CSV does not hold one row per deal")
    # the pages that name a deal
    n = 0
    st = {B.year_path(d): text(B.title_of(d) + ". " + B.status_words(d)) for d in deals}
    for sub in ("ticker", "fda-decision", "pdufa"):
        for p in glob.glob(os.path.join(SITE, sub, "*", "index.html")):
            doc = io.open(p, encoding="utf-8").read()
            if B.MB not in doc:
                continue
            n += 1
            blk = B.BLOCK.findall(doc)
            if len(blk) != 1:
                f.append(f"{p}: {len(blk)} deal blocks")
                continue
            for u in re.findall(r'href="(/acquisitions/20\d\d#[^"]+)"', blk[0]):
                if u not in st:
                    f.append(f"{p}: names a deal that is not in the file ({u})")
                else:
                    d = next(x for x in deals if B.year_path(x) == u)
                    if text(B.status_words(d)) not in text(blk[0]):
                        f.append(f"{p}: shows an old status for {d['id']}")
    return f, n


def main():
    deals, today = B.load(), eastern_today()
    f = data_checks(deals, today)
    n = 0
    if not os.path.isfile(os.path.join(SITE, "acquisitions", "index.html")):
        # the site build writes the pages before the guards run: missing pages there are a failed build
        if os.environ.get("GITHUB_ACTIONS"):
            f.append("/acquisitions was not built")
    else:
        g, n = page_checks(deals, plant=os.environ.get("PLANT") == "1")
        f += g
    # *.csv is ignored by git: without its own "git add -f" line the rebuild drops the download and its link is a 404 live
    wf = io.open(os.path.join(os.path.dirname(SITE), ".github", "workflows", "pdufa-rebuild.yml"), encoding="utf-8").read()
    if "git add -f pdufa_site_src/acquisitions/data/biotech-acquisitions.csv" not in wf:
        f.append("the workflow does not force-add biotech-acquisitions.csv")
    for x in f[:40]:
        print("FAIL", x)
    print(f"{'FAIL' if f else 'PASS'}: {len(deals)} deals, {n} pages name one, {len(f)} problem(s)")
    return 1 if f else 0


def test_acquisitions():
    assert main() == 0


if __name__ == "__main__":
    sys.exit(main())
