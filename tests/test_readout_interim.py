# -*- coding: utf-8 -*-
"""CI guard (2026-12-25, OMW, upkeep red team): a readout whose window has closed with no topline, but whose company
released interim data before the window closed, says so beside its passed-window label, with the date and (where the
surface can carry a link) the release linked. Jasper's BEACON row read "Window passed, no topline announced" on every
surface although Jasper released updated BEACON data on Jan 8, 2026 (readout_interim.py owns the rule).

Checks: readout_interim on fixtures; the calendar label (also /screener's mark) on fixtures; every builder that prints a
passed-window label calls readout_interim; every dataset row with an interim release has a dated https source and,
once its window has passed, carries the words on /screener. PLANT=1 drops the words from the label and must fail; PLANT=late lets a
release after the window count and must fail. The API (api/v1/_lib.mjs) serves the field and the words.

    python tests/test_readout_interim.py
"""
import datetime as dt
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import readout_interim as ri  # noqa: E402
import build_calendar_feed as bcf  # noqa: E402
import sync_screener_data as ssd  # noqa: E402

DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
PAGE = os.path.join(HERE, "pdufa_site_src", "screener", "index.html")
BUILDERS = ("build_ticker_hubs.py", "build_readout_results.py", "build_readout_months.py", "build_calendar_feed.py")


def main():
    bad = []
    if os.environ.get("PLANT") == "1":
        ri.words = lambda d, fmt, row=None: ""
        bcf._interim_words = ri.words
    elif os.environ.get("PLANT") == "late":   # a release after the window closed must not count
        ri.window_end = lambda row: "9999-12-31"
    ir = {"date": "2026-01-08", "url": "https://example.com/r"}
    if ri.interim({"interim_release": ir}) != ir:
        bad.append("readout_interim: a dated https interim release is not returned")
    for name, d in (("no url", {"interim_release": {"date": "2026-01-08"}}),
                    ("bad date", {"interim_release": {"date": "Jan 2026", "url": "https://x"}}),
                    ("results already released", {"interim_release": ir,
                                                  "resolution": {"state": "sponsor_release", "date": "2026-08-01"}})):
        if ri.interim(d):
            bad.append(f"readout_interim fixture {name}: returned an interim release")
    win = {"d": "2026-07-15", "dp": "month", "dm": "2026-07"}
    if not ri.interim({"interim_release": ir}, win):
        bad.append("readout_interim: a release before the window closed is not returned")
    if ri.interim({"interim_release": dict(ir, date="2026-08-01")}, win):
        bad.append("readout_interim: a release after the window closed (Jul 2026) is returned as interim")
    if ri.window_end({"d": "2027-03-31", "dp": "quarter"}) != "2027-03-31" or ri.window_end(win) != "2026-07-31":
        bad.append("readout_interim.window_end misreads a window")
    T = dt.date(2026, 12, 25)
    row = {"t": "X", "d": "2026-07-15", "dp": "month", "name": "x", "type": "Readout", "st": "Estimated",
           "_d": {"resolution": {"state": "no_topline"}, "interim_release": ir}}
    want = "Window passed, no topline announced; interim data released Jan 8, 2026"
    if ssd.past_mark(row, T) != want:
        bad.append(f"label fixture: {ssd.past_mark(row, T)!r}, want {want!r}")
    if ssd.past_mark(dict(row, d="2027-02-15"), T):
        bad.append("label fixture: a window still open got a mark")
    lib = io.open(os.path.join(HERE, "pdufa_site_src", "api", "v1", "_lib.mjs"), encoding="utf-8").read()
    if "'interim_release'" not in lib or "interimRelease(e)" not in lib:
        bad.append("api/v1/_lib.mjs does not serve interim_release or name it in the live status")
    for b in BUILDERS:
        if "readout_interim" not in io.open(os.path.join(HERE, b), encoding="utf-8").read():
            bad.append(f"{b} prints a passed-window label without readout_interim")
    src = io.open(DATASET, encoding="utf-8").read()
    rows = json.loads(src[src.index("["):src.rindex("]") + 1])
    doc = io.open(PAGE, encoding="utf-8").read()
    n = 0
    for r in rows:
        x = (r.get("_d") or {}).get("interim_release")
        if not x:
            continue
        n += 1
        if not ri.interim(r.get("_d")) and ((r.get("_d") or {}).get("resolution") or {}).get("state") != "sponsor_release":
            bad.append(f"{r.get('id')}: interim release lacks a YYYY-MM-DD date or an https source")
            continue
        if not ri.interim(r.get("_d"), r):
            bad.append(f"{r.get('id')}: interim release {x.get('date')} falls after the window's last day "
                       f"{ri.window_end(r) or '(unreadable)'}")
        mark = ssd.past_mark(r, T)
        # 2026-12-29: /screener keeps 150 days back; a row whose window ended before that is no longer on the page,
        # so its absence is not a fault (the Dec 29 rebuild blocked on readout_jspr_2026-10-15, a Jul 2026 window).
        if mark and "interim data released" in mark and ssd.shown(r) and json.dumps(mark, ensure_ascii=False) not in doc:
            bad.append(f"{r.get('id')}: /screener lacks {mark!r}")
        if mark and ri.interim(r.get("_d")) and "interim data released" not in mark:
            bad.append(f"{r.get('id')}: passed-window label {mark!r} omits the interim release")
    # 2026-12-25 (upkeep red team): a row kept as interim is not reported; readout_reported_manual.json marks a row
    # Reported on the drug pages, /readouts and the guided hubs, which would contradict the interim note.
    man = json.load(io.open(os.path.join(HERE, "readout_reported_manual.json"), encoding="utf-8"))
    rep = {e.get("id") for e in man.get("reported") or []}
    for r in rows:
        if ri.interim(r.get("_d"), r) and r.get("id") in rep:
            bad.append(f"{r.get('id')}: recorded as interim but listed as reported in readout_reported_manual.json")
    if n == 0:
        bad.append("no dataset row records an interim release (JSPR and RYTM should)")
    for b in bad:
        print("FAIL:", b)
    print(f"{n} interim releases checked; {len(bad)} problem(s)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
