# -*- coding: utf-8 -*-
"""CI guard: the "Copy as Markdown" note on each open PDUFA event page says what the dataset says (2026-12-06).

Fails if an open PDUFA event page lacks the note or carries two, if its text differs from what inject_copy_markdown.py
would write from today's dataset (a stale goal date, status or source), if a page whose event is closed still carries
one, if a note names a goal day for an event known only to a month, quarter or year, if the button can show without
JavaScript, or if the note lacks the canonical page URL or the pdufa.bio attribution.

    python tests/test_copy_markdown.py      (PLANT=day writes a day into a windowed note and must FAIL)
"""
import glob
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import build_upcoming_csv as U  # noqa: E402
import inject_copy_markdown as M  # noqa: E402

NOTE = re.compile(r'<script type="text/plain" id="mdc-src">(.*?)</script>', re.S)


def main():
    bad = []
    recs = [x for x in U.records(U.load_rows(), U.eastern_today()) if x["event"] == "PDUFA goal date"]
    want = {}
    for x in recs:
        f = M.page_file(x["pdufa_bio_page"])
        if f and f not in want:
            want[f] = x
    plant = os.environ.get("PLANT") == "day"
    for f in sorted(glob.glob(os.path.join(M.SITE, "pdufa", "*", "index.html"))):
        doc = io.open(f, encoding="utf-8", errors="replace").read()
        rel = os.path.relpath(f, M.SITE)
        n = doc.count(M.B)
        if f not in want:
            if n:
                bad.append(f"{rel}: event is not open but the page still carries a Copy as Markdown note")
            continue
        x = want[f]
        if n != 1 or doc.count(M.E) != 1:
            bad.append(f"{rel}: {n} Copy as Markdown note(s), want 1 (python inject_copy_markdown.py)")
            continue
        blk = doc.split(M.B, 1)[1].split(M.E, 1)[0]
        m = NOTE.search(blk)
        text = m.group(1) if m else ""
        if plant is True and not x["date"]:
            text = text.replace("PDUFA goal date: ", "PDUFA goal date: December 31, 2026 ", 1)
            plant = "done"
        if text != M.markdown(x):
            bad.append(f"{rel}: note differs from today's dataset (python inject_copy_markdown.py)")
        if not x["date"] and re.search(r"PDUFA goal date: [A-Z][a-z]+ \d{1,2}, \d{4}", text):
            bad.append(f"{rel}: note names a goal day for a {x['date_precision']}-precision event")
        if x["pdufa_bio_page"] not in text or "Source: pdufa.bio" not in text:
            bad.append(f"{rel}: note lacks the canonical URL or the pdufa.bio attribution")
        if not re.search(r'<button type="button" class="mdc-b" data-mdc hidden>', blk):
            bad.append(f"{rel}: the Copy button is not hidden until JavaScript shows it")
    if plant is True:
        bad.append("PLANT=day found no windowed or unannounced note to plant a day on")
    if bad:
        print("FAIL:\n  " + "\n  ".join(bad))
        return 1
    print(f"PASS: Copy as Markdown on {len(want)} open PDUFA event page(s), each matching today's dataset")
    return 0


def test_copy_markdown():
    assert main() == 0


if __name__ == "__main__":
    sys.exit(main())
