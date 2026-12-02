# -*- coding: utf-8 -*-
"""CI guard: the /fda-approval-decisions-this-week title gives a searcher a reason to click, on a quiet week too.

WHY (2026-12-02): Bing shows "fda approval decision biotech" at 1.1K impressions and 0 clicks for this page. On a week
with nothing decided or due, its title read "...(Nov 30 to Dec 6, 2026): 0 decided, 0 due", which tells the searcher
there is nothing here. build_weekly_decisions.title_counts now names the tickers decided or due and, when nothing is
still due this week, the next day-dated goal date. Checks:

  1. title_counts on fixed cases (quiet week, decided only, decided and due, nothing ahead, more than 3 tickers);
  2. the built page's title never reads "0 decided, 0 due", and a quiet-week title names the next goal date when the
     dataset has one.

Plants (must FAIL): PLANT=old (the page title as it read on Dec 1); PLANT=long (the 107-character Dec 2 title that
fix_meta_lengths.py cut in CI).

  3. the built title fits fix_meta_lengths.TITLE_HARD, so the later trim step never cuts the next goal date off.

    python tests/test_weekly_title.py
"""
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import build_weekly_decisions as b  # noqa: E402

PAGE = os.path.join(HERE, "pdufa_site_src", "fda-approval-decisions-this-week", "index.html")


def test_weekly_title():
    R = lambda t, d="2026-12-12": {"t": t, "d": d}  # noqa: E731
    cases = [(([], [], [R("VNDA")]), "none decided or due; next VNDA Dec 12"),
             (([R("CYTK"), R("TEVA")], [], [R("VNDA")]), "2 decided (CYTK, TEVA); next VNDA Dec 12"),
             (([R("CYTK")], [R("GSK")], [R("VNDA")]), "1 decided (CYTK), 1 due (GSK)"),
             (([], [], []), "none decided or due"),
             (([R(x) for x in "ABCDE"], [], []), "5 decided (A, B, C +2)")]
    bad = [f"title_counts{args} = {b.title_counts(*args)!r}, expected {want!r}"
           for args, want in cases if b.title_counts(*args) != want]
    # 2026-12-02 run 671: the quiet-week title was 107 characters, fix_meta_lengths.py (later in the rebuild) cut
    # anything over its TITLE_HARD at the last "; ", and the page shipped without "; next VNDA Dec 12". With room
    # given, the answer must fit and keep the next goal date.
    head = "FDA approval decisions this week (Nov 30 to Dec 6, 2026): "
    room = b.TITLE_MAX - len(head) - len(" | pdufa.bio")   # 30
    fit = [(([], [], [R("VNDA")]), "no decisions; next VNDA Dec 12"),
           (([R("CYTK"), R("TEVA")], [], [R("VNDA")]), "2 decided; next VNDA Dec 12"),
           (([R("CYTK"), R("TEVA")], [R("GSK")], [R("VNDA")]), "2 decided, 1 due"),
           (([R("CYTK")], [R("GSK")], [R("VNDA")]), "1 decided (CYTK), 1 due (GSK)")]
    bad += [f"title_counts{args}, room={room} = {b.title_counts(*args, room=room)!r}, expected {want!r}"
            for args, want in fit if b.title_counts(*args, room=room) != want]
    # Red team: a 22-character span ("Dec 14 to Dec 20, 2026") leaves 29, and the dataset has 5-letter tickers (RHHBY);
    # the quiet week must still name the next goal date at every span from 2026 to 2028, tickers of 1 to 6 letters.
    import datetime as _dt
    m = _dt.date(2026, 1, 5)
    while m.year < 2029:
        s_ = m + _dt.timedelta(days=6)
        hd = f"FDA approval decisions this week ({b.short(m)} to {b.short(s_)}, {s_.year}): "
        rm = b.TITLE_MAX - len(hd) - len(" | pdufa.bio")
        for tk in ("V", "VNDA", "RHHBY", "ABCDEF"):
            for d in ("2027-01-05", "2027-12-25"):
                got = b.title_counts([], [], [R(tk, d)], room=rm)
                if "; next " not in "; " + got or len(hd + got + " | pdufa.bio") > b.TITLE_MAX:
                    bad.append(f"quiet week {hd!r}, next {tk} {d}: {got!r}")
        m += _dt.timedelta(days=7)
    import fix_meta_lengths as fm
    if b.TITLE_MAX != fm.TITLE_HARD:
        bad.append(f"build_weekly_decisions.TITLE_MAX {b.TITLE_MAX} != fix_meta_lengths.TITLE_HARD {fm.TITLE_HARD}")
    doc = io.open(PAGE, encoding="utf-8", errors="replace").read()
    title = re.search(r"<title>(.*?)</title>", doc, re.S).group(1)
    if os.environ.get("PLANT") == "old":
        title = "FDA approval decisions this week (Nov 30 to Dec 6, 2026): 0 decided, 0 due | pdufa.bio"
    if os.environ.get("PLANT") == "long":
        title = "FDA approval decisions this week (Nov 30 to Dec 6, 2026): none decided or due; next VNDA Dec 12 | pdufa.bio"
    import html as _h
    if len(_h.unescape(title)) > fm.TITLE_HARD:
        bad.append(f"title is {len(_h.unescape(title))} characters; fix_meta_lengths.py will cut it: {title!r}")
    if re.search(r": 0 decided, 0 due", title):
        bad.append(f"page title says nothing is here: {title!r}")
    if "none decided or due" in title and "; next " not in title:
        src = io.open(os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs"), encoding="utf-8").read()
        rows = json.loads(src[src.index("["):src.rindex("]") + 1])
        today = b.eastern_today().isoformat()
        if any(r.get("type") == "PDUFA" and r.get("dp") == "day" and str(r.get("d") or "") > today
               and str(r.get("st") or "").lower() not in ("decided", "withdrawn") for r in rows):
            bad.append(f"quiet-week title names no next goal date: {title!r}")
    assert not bad, "weekly decisions title:\n  " + "\n  ".join(bad)


if __name__ == "__main__":
    test_weekly_title()
    print("OK weekly decisions title")
