# -*- coding: utf-8 -*-
"""Each upcoming goal date in a source table carries the source that states it.

2027-01-01: inject_date_sources.py prints the company or FDA source beside each upcoming PDUFA goal date on /calendar,
/calendar/{year} and /calendar/{year}/{month}. Writers copy these rows, so this re-reads the built pages against the
dataset: same date, drug page, company and link; the quoted words are in the stored source sentence and state the date;
the month and year tables leave no dated goal out; nothing past or decided is listed.

    python tests/test_date_sources.py
"""
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import inject_date_sources as I  # noqa: E402
from site_dates import eastern_today  # noqa: E402


def main():
    bad = []
    # the quoting rules, on fixed sentences
    q = "We grew. The FDA set a PDUFA date of March 3, 2027. Cash was $9 million."
    if I.quote_part(q, "2027-03-03") != "The FDA set a PDUFA date of March 3, 2027.":
        bad.append(f"quote_part: {I.quote_part(q, '2027-03-03')!r}")
    if I.quote_part(q, "2027-03-04") or I.quote_part("PDUFA date of March 30, 2027", "2027-03-03"):
        bad.append("quote_part accepted a sentence that states another day")
    if I.source_label("Dyne 8-K 2026-07-29 (EX-99.1, BLA accepted)", "Dyne") != "Dyne 8-K, Jul 29, 2026":
        bad.append("source_label: " + I.source_label("Dyne 8-K 2026-07-29 (EX-99.1, BLA accepted)", "Dyne"))

    src = open(os.path.join(I.SITE, "api", "v1", "dataset.mjs"), encoding="utf-8").read()
    today = eastern_today().isoformat()
    want = {}
    for r in json.loads(src[src.index("["):src.rindex("]") + 1]):
        if r.get("type") == "PDUFA" and str(r.get("dp") or "day") == "day" and str(r.get("d")) >= today \
                and str(r.get("st") or "").lower() not in ("decided", "withdrawn"):
            want[(r["d"], r["url"])] = r
    norm = lambda s: re.sub(r"\s+", " ", str(s or "")).strip()
    seen, tables, built = {}, 0, False
    for base, _, files in os.walk(os.path.join(I.SITE, "calendar")):
        if "index.html" not in files:
            continue
        rel = os.path.relpath(base, I.SITE).replace(os.sep, "/")
        m = I.BLOCK.search(open(os.path.join(base, "index.html"), encoding="utf-8").read())
        if not m:
            continue
        built, tables = True, tables + 1
        got = set()
        for tr in re.findall(r"<tr><td.*?</tr>", m.group(0), re.S):
            d = re.search(r'datetime="([^"]+)"', tr).group(1)
            links = [html.unescape(u) for u in re.findall(r'href="([^"]+)"', tr)]
            r = want.get((d, links[0]))
            where = f"/{rel}: {d} {links[0]}"
            if d < today:          # the page waits for tonight's rebuild; the day after, the builder drops the row
                continue
            if not r:
                bad.append(f"{where}: no open dated goal like it in the dataset")
                continue
            got.add((d, links[0]))
            x = r.get("_d") or {}
            if len(links) != 2 or links[1] != x.get("source_url"):
                bad.append(f"{where}: links {links[1:]}, dataset source {x.get('source_url')}")
            if f"({html.escape(r['t'])})" not in tr:
                bad.append(f"{where}: ticker {r['t']} missing")
            qm = re.search(r"&ldquo;(.*?)&rdquo;", tr, re.S)
            if "/20" in "/" + rel and rel.count("/") == 2 and not qm:
                bad.append(f"{where}: month page row has no source sentence")
            if qm:
                said = html.unescape(qm.group(1)).strip("\u2026").replace(" [sic]", "")
                if norm(said) not in norm(x.get("source_quote")):
                    bad.append(f"{where}: quoted words are not in the stored sentence: {said!r}")
                if not I.date_rx(d).search(said):
                    bad.append(f"{where}: quoted words do not state {d}")
        ym = re.fullmatch(r"calendar/(\d{4})(?:/([a-z]+))?", rel)
        if ym:
            pre = ym.group(1) + (f"-{[x.lower() for x in I.MON].index(ym.group(2)) + 1:02d}" if ym.group(2) else "")
            left = {k for k in want if k[0].startswith(pre)} - got
            if left:
                bad.append(f"/{rel}: {len(left)} open dated goal(s) missing from the source table: {sorted(left)[:4]}")
        seen[rel] = len(got)
    # a goal date published without a source sentence that states it is a data fault to fix at the row
    for (d, u), r in sorted(want.items()):
        x = r.get("_d") or {}
        if not str(x.get("source_url") or "").startswith("https://") or not I.quote_part(x.get("source_quote"), d, I.CLAUSE.get(u, "")):
            bad.append(f"{d} {r['t']} {u}: no https source with a sentence stating this date")
    if not built and os.environ.get("GITHUB_ACTIONS"):
        bad.append("no calendar page carries a source table; is inject_date_sources.py missing from the chain?")
    if bad:
        print("FAIL:\n  " + "\n  ".join(bad[:40]))
        return 1
    print(f"PASS: {len(want)} open dated goals, {tables} source table(s), {seen.get('calendar', 0)} row(s) on /calendar")
    return 0


if __name__ == "__main__":
    sys.exit(main())
