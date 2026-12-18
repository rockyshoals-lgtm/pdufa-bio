# -*- coding: utf-8 -*-
"""CI guard: the application-type pill and "filed for" line say only what the sourced dataset fields say.

2026-12-06 (Gemini plan, David: "can we do it and remain factual?"). The homepage cards and the calendar rows show
NDA / BLA / sNDA / sBLA and "filed for ..." on open PDUFA rows, from _d.app_type and _d.filed_indication, which the
publish gate (test_pdufa_publish_gate.py) ties to a primary-source quote. This fails if:

  1. a pill or "filed for" names a type or indication other than its dataset row's sourced field;
  2. a row with no sourced field shows one anyway, or a pill sits on a row that is not an open PDUFA goal;
  3. a calendar page with pills has no legend line, or the homepage list has none.

    python tests/test_app_type_pills.py      (PLANT=wrong / PLANT=home swap a pill's type and must FAIL)
"""
import glob
import html
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, "pdufa_site_src")
sys.path.insert(0, HERE)
import app_type_labels as APL  # noqa: E402

AP = re.compile(r'<span class="apl"[^>]*>(.*?)</span>(?=<!--APT:E-->|</span>)', re.S)
PILL = re.compile(r'<abbr class="apl-t"[^>]*>([^<]*)</abbr>')
FI = re.compile(r'filed for <bdi>(.*?)</bdi>', re.S)


def rows():
    src = io.open(os.path.join(SITE, "api", "v1", "dataset.mjs"), encoding="utf-8").read()
    return json.loads(src[src.index("["):src.rindex("]") + 1])


def check_line(where, ap, r, bad):
    at, fi = APL.fields((r or {}).get("_d")) if r else (None, None)
    pill = PILL.search(ap)
    fm = FI.search(ap)
    got_at = html.unescape(pill.group(1)) if pill else None
    got_fi = html.unescape(fm.group(1)) if fm else None
    if r is None:
        bad.append(f"{where}: application-type line on a row that is not one open PDUFA goal")
        return
    if got_at != at:
        bad.append(f"{where}: pill {got_at!r}, sourced app_type {at!r}")
    if got_fi != fi:
        bad.append(f"{where}: filed for {got_fi!r}, sourced filed_indication {fi!r}")


def main():
    plant = os.environ.get("PLANT", "")
    ds = rows()
    bad, n = [], 0
    # calendar pages
    for p in [os.path.join(SITE, "calendar", "index.html")] + sorted(glob.glob(os.path.join(SITE, "calendar", "*", "index.html"))) \
            + sorted(glob.glob(os.path.join(SITE, "calendar", "*", "*", "index.html"))):
        if not os.path.exists(p):
            continue
        doc = io.open(p, encoding="utf-8", errors="replace").read()
        rel = os.path.relpath(p, SITE)
        if plant == "wrong":
            doc = re.sub(r'(<abbr class="apl-t"[^>]*>)BLA<', r"\1sBLA<", doc, count=1)
        seen = 0
        if doc.count("<!--APT:B-->") != doc.count("<!--APT:E-->"):
            bad.append(f"{rel}: unbalanced APT markers (python shape_calendar.py --undo && python shape_calendar.py)")
        for m in re.finditer(r'<a class="row"[^>]*\bhref="([^"]+)"[^>]*>(.*?)</a>', doc, re.S):
            href, body = m.group(1), m.group(2)
            day = re.search(r'<div class="t">[^<]*?(\d{4}-\d{2}-\d{2})', body)
            r = APL.open_row(ds, url=href, date=day.group(1) if day else None) if href.startswith("/pdufa/") else None
            a = AP.search(body)
            if body.count("<!--APT:B-->") > 1:
                bad.append(f"{rel} {href}: more than one application-type line on the row")
            if a:
                seen += 1
                n += 1
                check_line(f"{rel} {href}", a.group(1), r, bad)
            elif r is not None and any(APL.fields(r.get("_d"))):
                bad.append(f"{rel} {href}: sourced application type or indication not shown (python shape_calendar.py)")
        if seen and 'class="aplg"' not in doc:
            bad.append(f"{rel}: pills without the legend line")
    # homepage cards
    home = io.open(os.path.join(SITE, "index.html"), encoding="utf-8", errors="replace").read()
    if plant == "home":
        home = re.sub(r'(<abbr class="apl-t"[^>]*>)(s?)(NDA|BLA)<', lambda m: m.group(1) + ("" if m.group(2) else "s") + m.group(3) + "<", home, count=1)
    lst = home[home.find('<div class="list">'):]
    lst = lst[:lst.find("</div>")]
    for m in re.finditer(r'<a class="row" href="([^"]+)">(.*?)</a>', lst, re.S):
        href, body = m.group(1), m.group(2)
        a = AP.search(body)
        r = APL.open_row(ds, url=href) if href.startswith("/pdufa/") else None
        if a:
            n += 1
            check_line(f"home {href}", a.group(1), r, bad)
        elif r is not None and any(APL.fields(r.get("_d"))):
            bad.append(f"home {href}: sourced application type or indication not shown (python build_home_board.py)")
    if '<div class="list">' in home and 'class="apl"' in lst and 'class="aplg"' not in home:
        bad.append("home: pills without the legend line")
    print(f"application-type lines checked: {n}")
    if bad:
        print("FAIL:\n  " + "\n  ".join(bad[:40]))
        return 1
    print("  PASS: every pill and filed-for line matches its sourced dataset field")
    return 0


def test_app_type_pills():
    assert main() == 0


if __name__ == "__main__":
    sys.exit(main())
