# -*- coding: utf-8 -*-
"""test_home_countdown_static.py -- the home board's countdown cells are true in the raw HTML on any day it is read.

2026-12-28 (OMW). Each "Next FDA decisions" card printed its countdown as a number baked at build time
(<span class="cd"><b>2</b><i>days</i></span>). The page's hydrator recounted it in the browser, but a crawler, an AI
answer engine or an outside auditor reading a cached copy saw the build day's number: an audit read "6 days" for a
Dec 30 goal on Dec 28. build_home_board.cd_cell now ships the goal date itself:

    <span class="cd" data-due="2026-12-30"><b><time datetime="2026-12-30" ...>Dec 30</time></b><i>2026</i></span>

and the hydrator (build_home_board.HYDRATOR, kept in index.html between /*CDH:B*/ and /*CDH:E*/) turns it into the
count from the viewer's Eastern day. This fails if:

  1. cd_cell does not print the planted dates as "Mon D" over the year, with data-due and <time datetime> set;
  2. a day-dated card on the built home page has a bare day count, no data-due, or a data-due / <time> / shown date
     that differs from the card's own "PDUFA YYYY-MM-DD" or from an open PDUFA row of that ticker in the dataset;
  3. a window or "not announced" card carries data-due (it has no day to count);
  4. the hydrator is missing from index.html, differs from build_home_board.HYDRATOR, does not read data-due, or does
     not count in America/New_York;
  5. the page carries build_freshness_stamp's generic [data-due] recount, which would flatten the <b>/<i> cell;
  6. (with node) the hydrator, run on planted cells with the clock set to 2026-12-28 Eastern, does not give
     "2 days", "1 day", "0 today", "0 due", or touches a window cell.

PLANT=count puts a bare count back in one card, PLANT=wrongdate moves one card's data-due a day, PLANT=nohydrator
drops the hydrator; each must FAIL.

    python tests/test_home_countdown_static.py      (fix: python build_home_board.py)
"""
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
SITE = os.path.join(HERE, "pdufa_site_src")
HOME = os.path.join(SITE, "index.html")
DATASET = os.path.join(SITE, "api", "v1", "dataset.mjs")
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
CARD = re.compile(r'<a class="row" href="/[^"]*">.*?</a>', re.S)
CELL = re.compile(r'<span class="cd"(?: data-due="([^"]*)")?><b>(.*?)</b><i>([^<]*)</i></span>', re.S)
DATED = re.compile(r'<time datetime="(\d{4}-\d{2}-\d{2})"[^>]*>([A-Z][a-z]{2} \d{1,2})</time>$')
OPEN = ("upcoming", "awaiting", "under review", "pending", "")


def shown(iso):
    y, m, d = (int(x) for x in iso.split("-"))
    return f"{MON[m - 1]} {d}", str(y)


def open_days():
    """{(ticker, day)} of PDUFA rows in the dataset that are not decided or withdrawn."""
    out = set()
    src = io.open(DATASET, encoding="utf-8", errors="replace").read()
    for r in json.loads(src[src.index("["):src.rindex("]") + 1]):
        if r.get("type") != "PDUFA" or str(r.get("st") or "").lower() in ("decided", "withdrawn"):
            continue
        out.add((r.get("t"), str(r.get("d") or "")[:10]))
    return out


def run_hydrator(js):
    """Run the hydrator in node on planted cells, the clock at 2026-12-28 11:00 AM Eastern. None if node is absent."""
    node = shutil.which("node")
    if not node:
        return None
    harness = r"""
var RealDate = Date, FIX = RealDate.UTC(2026, 11, 28, 16, 0, 0);   // 16:00 UTC = 11:00 AM EST
Date = function(a){ if(arguments.length===0) return new RealDate(FIX); return new (Function.prototype.bind.apply(RealDate,[null].concat([].slice.call(arguments))))(); };
Date.UTC = RealDate.UTC; Date.prototype = RealDate.prototype;
function el(txt){ return {textContent: txt}; }
function cell(due, rowText){
  var b = el('?'), i = el('?');
  var cd = {getAttribute: function(k){ return k==='data-due' ? due : null; },
            querySelector: function(s){ return s==='b' ? b : (s==='i' ? i : null); }};
  return {b: b, i: i, row: {textContent: rowText, querySelector: function(s){ return s==='span.cd' ? cd : null; }}};
}
var cases = [cell('2026-12-30','PDUFA 2026-12-30'), cell('2026-12-29','PDUFA 2026-12-29'),
             cell('2026-12-28','PDUFA 2026-12-28'), cell('2026-12-20','PDUFA 2026-12-20'),
             cell(null,'PDUFA window Q1 2027'), cell(null,'PDUFA 2027-01-10')];
var attrs = {};
global.document = {querySelectorAll: function(){ return cases.map(function(c){ return c.row; }); },
                   documentElement: {setAttribute: function(k,v){ attrs[k]=v; }}};
eval(require('fs').readFileSync(0, 'utf8'));
console.log(JSON.stringify({out: cases.map(function(c){ return c.b.textContent + ' ' + c.i.textContent; }), attrs: attrs}));
"""
    with tempfile.TemporaryDirectory() as td:
        hp = os.path.join(td, "h.js")
        io.open(hp, "w", encoding="utf-8").write(harness)
        p = subprocess.run([node, hp], input=js, capture_output=True, text=True, timeout=60)
    if p.returncode != 0:
        return {"error": (p.stderr or p.stdout)[-400:]}
    return json.loads(p.stdout.strip().splitlines()[-1])


def main():
    plant = os.environ.get("PLANT", "")
    import build_home_board as H
    fails = []

    # 1. the cell builder on planted dates
    for iso, want_b, want_i in (("2026-12-30", "Dec 30", "2026"), ("2027-01-10", "Jan 10", "2027"),
                                ("2027-02-01", "Feb 1", "2027")):
        c = H.cd_cell(iso)
        m = CELL.fullmatch(c)
        if not m or m.group(1) != iso or not DATED.match(m.group(2)) or DATED.match(m.group(2)).groups() != (iso, want_b) \
                or m.group(3) != want_i:
            fails.append(f"cd_cell({iso}) = {c!r}; want data-due and <time datetime> {iso} showing {want_b!r} over {want_i!r}")

    doc = io.open(HOME, encoding="utf-8", errors="replace").read()
    a, b = doc.find('<div class="list">'), doc.find('<div class="decs">')
    board = doc[a:b] if a >= 0 and b > a else ""
    if plant == "count":
        board = CELL.sub('<span class="cd"><b>6</b><i>days</i></span>', board, count=1)
    if plant == "wrongdate":
        board = re.sub(r'data-due="(\d{4}-\d{2})-(\d{2})"', lambda m: f'data-due="{m.group(1)}-{int(m.group(2)) % 28 + 1:02d}"',
                       board, count=1)
    if plant == "nohydrator":
        doc = doc.replace(H.HYDRATOR_B, "")
    opened = open_days()

    # 2 and 3. every card on the Next FDA decisions list
    days = windows = 0
    for card in CARD.findall(board):
        tk = re.search(r'<span class="tk">([A-Z.]+)(?=[\s<])', card)
        tk = tk.group(1) if tk else "?"
        cell = CELL.search(card)
        if not cell:
            fails.append(f"home {tk}: card has no countdown cell")
            continue
        due, inner, small = cell.groups()
        day = re.search(r"· PDUFA (\d{4}-\d{2}-\d{2})</span>", card)
        if not day:
            windows += 1
            if due:
                fails.append(f"home {tk}: a window or undated card carries data-due={due!r}")
            continue
        days += 1
        day = day.group(1)
        if re.fullmatch(r"\s*-?\d+\s*", inner):
            fails.append(f"home {tk} {day}: the raw cell is a bare day count ({inner}/{small}), wrong on any other day")
            continue
        t = DATED.match(inner)
        if due != day or not t or t.group(1) != day or (t.group(2), small) != shown(day):
            fails.append(f"home {tk} {day}: cell {cell.group(0)!r} does not carry the card's goal date "
                         f"(want data-due and datetime {day}, showing {shown(day)[0]!r} over {shown(day)[1]!r})")
        if (tk, day) not in opened:
            fails.append(f"home {tk} {day}: no open PDUFA row of {tk} on {day} in the dataset")
    if not days:
        fails.append("home: no day-dated card found on the Next FDA decisions list")

    # 4 and 5. the hydrator
    i, j = doc.find(H.HYDRATOR_B), doc.find(H.HYDRATOR_E)
    js = doc[i:j + len(H.HYDRATOR_E)] if i >= 0 and j > i else ""
    if not js:
        fails.append("index.html: no countdown hydrator between /*CDH:B*/ and /*CDH:E*/ (python build_home_board.py)")
    elif js != H.HYDRATOR:
        fails.append("index.html: the countdown hydrator differs from build_home_board.HYDRATOR (python build_home_board.py)")
    for need in ("America/New_York", "data-due", "data-cd-hydrated", "querySelectorAll('a.row')"):
        if need not in H.HYDRATOR:
            fails.append(f"build_home_board.HYDRATOR: does not use {need}")
    if "querySelectorAll('[data-due]')" in doc:
        fails.append("index.html: carries the generic [data-due] recount, which writes over the cell's <b>/<i>")

    # 6. the hydrator's own output
    res = run_hydrator(H.HYDRATOR)
    want = ["2 days", "1 day", "0 today", "0 due", "? ?", "13 days"]
    if res is None:
        print("  note: node not found; the hydrator's output was not run")
    elif "error" in res:
        fails.append(f"HYDRATOR did not run in node: {res['error']}")
    elif res["out"] != want or res["attrs"].get("data-cd-hydrated") != "1":
        fails.append(f"HYDRATOR on 2026-12-28 Eastern gave {res['out']}, want {want}")

    print(f"home board: {days} dated card(s), {windows} window card(s); hydrator "
          f"{'run in node' if res and 'out' in res else 'not run'}")
    for f in fails:
        print("  FAIL", f)
    if fails:
        print(f"FAIL: {len(fails)} problem(s)  (fix: python build_home_board.py)")
        return 1
    print("PASS: every dated card ships its goal date in the raw HTML, and the hydrator counts it in Eastern time")
    return 0


if __name__ == "__main__":
    sys.exit(main())
