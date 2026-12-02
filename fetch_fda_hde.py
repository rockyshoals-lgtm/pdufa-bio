#!/usr/bin/env python3
"""fetch_fda_hde.py -- Humanitarian Device Exemption (HDE) approvals from the FDA's own listing, cache only.

2026-11-30 (moat: device decisions). _fda_devices.json holds no HDE row: openFDA's pma.json, which it reads, carries
PMA numbers only, so devices approved as Humanitarian Use Devices (fewer than 8,000 US patients a year) were missing.
The FDA publishes every CDRH HDE approval on one page:

    https://www.fda.gov/medical-devices/hde-approvals/listing-cdrh-humanitarian-device-exemptions

with the columns Approval Date, HDE Number and Docket Number, Device Name, Company Name and Address, and Device
Description / Device Indications. This script reads that table and writes _fda_hde.json. No page reads it yet
(stage 2, after the real rows are red-teamed).

Rules:
  * Every row is one row of the FDA's table: its approval date, its H-number, the device and company as printed,
    and a link to the FDA's HDE database record for that number. Nothing is inferred.
  * A ticker only as fetch_fda_devices.py gives one: an exact one-company SEC name match or a sourced alias.
  * Columns are found by the table's own five headers; a row that cannot be read exactly is counted as unparsed,
    never guessed (see parse()).
  * The cache is NOT replaced when the page cannot be read, when fewer than MIN_ROWS rows parse, when more than
    MAX_BAD of the table's rows do not parse, when a known row (KNOWN) is missing or has another date, device or
    company, or when any committed row is missing from the new pull or has another date (the FDA does not take
    approvals off the list or redate them).

    python fetch_fda_hde.py [--html saved_page.html]
Guard: tests/test_fda_hde_cache.py
"""
import argparse
import html as htmllib
import json
import os
import re
import sys
import time
import urllib.request
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fetch_fda_devices as D  # noqa: E402

OUT = os.path.join(HERE, "_fda_hde.json")
LISTING = "https://www.fda.gov/medical-devices/hde-approvals/listing-cdrh-humanitarian-device-exemptions"
UA = {"User-Agent": "pdufa.bio builder support@pdufa.bio"}   # as fetch_orange_book.py sends to fda.gov
MIN_ROWS = 60
MAX_BAD = 0.15
# rows the FDA's listing and its HDE database both print (read 2026-11-30): date, words in the device name, words in
# the company name. A pull without them, or with them in other columns, is a misread.
# The company is compared after fetch_fda_devices.norm (case, punctuation and legal suffixes dropped), so the check
# fails on an address joined into the name but not on a comma.
KNOWN = {"H190005": ("2019-08-16", "Tether", "Zimmer Biomet Spine, Inc."),
         "H180002": ("2019-05-23", "NovoTTF", "Novocure, Ltd.")}
HEADERS = ["approval date", "hde number", "device name", "company name", "device description"]

P_ROW = re.compile(r"(?is)<tr\b[^>]*>(.*?)</tr>")
P_CELL = re.compile(r"(?is)<t([dh])\b[^>]*>(.*?)</t[dh]>")
P_BREAK = re.compile(r"(?is)<br\s*/?>|</?p\b[^>]*>|</?div\b[^>]*>|</?li\b[^>]*>")
P_SPAN = re.compile(r"(?is)</?span\b[^>]*>")   # a line break in the company cell only (a span inside a name, as
# around a trademark sign, must not split a device name)
P_TAG = re.compile(r"(?s)<[^>]+>")
P_HNUM = re.compile(r"\bH(\d{6})\b")
P_SUPP = re.compile(r"\bH\d{6}\s*/?\s*S\d", re.I)              # a supplement, never an original approval
P_DOCKET = re.compile(r"\bFDA-\d{4}-|\b\d{2,3}M-\d{3,4}\b|\bH\d{6}\b")
MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov",
                                      "dec"], 1)}
P_DATE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
P_DATE2 = re.compile(r"\b(\d{1,2})-([A-Za-z]{3})-(\d{4})\b")                     # 05-Apr-2002
P_DATE3 = re.compile(r"\b([A-Za-z]{3})[a-z]*\.?\s+(\d{1,2}),\s*(\d{4})\b")       # February 14, 1997
# the company cell's first line is an address (no company name printed) when it carries a US state and ZIP, ends in a
# postcode, or is a street address
P_ADDR1 = re.compile(r",\s*[A-Z]{2}\s*\d{5}|\b\d{5}(?:-\d{4})?\s*$|^\d+\s+\S.*\b(?:Street|Avenue|Road|Drive|Boulevard|"
                     r"Parkway|Suite|Lane|Way|Place|Circle|Court)\b|\bP\.?\s?O\.?\s+Box\b", re.I)
# a second line is part of the name only when it ends the way a company name ends ("Neuromodulation Corporation")
P_COWORD = re.compile(r"\b(?:Corporation|Corp|Incorporated|Inc|LLC|L\.L\.C|Ltd|Limited|Company|(?-i:Co)|Division|AB|PLC|GmbH|"
                      r"AG|SA|S\.A|SAS|N\.?V|B\.?V|LP|L\.P|Pty)\.?,?$", re.I)
# a 'City, ST' line is an address, never a second name line: 'Englewood, CO' would end in the company word 'Co'
# (H120003, XVIVO Perfusion, Inc. / Englewood, CO / 80110; red team 2026-11-30 on the first real pull)
P_CITYST = re.compile(r"^[A-Za-z][A-Za-z .'-]*,\s*[A-Z]{2}\.?$")
P_CURRENT = re.compile(r"(?is)Content\s+current\s+as\s+of:?\s*(?:<[^>]+>\s*)*(\d{1,2}/\d{1,2}/\d{4})")


def text(cell_html, spans=False):
    """Cell text, one line per <br>/<p>/<div>/<li> (and <span> when `spans`); the source's own line breaks are only
    spaces."""
    t = P_BREAK.sub("\n", re.sub(r"\s+", " ", cell_html))
    if spans:
        t = P_SPAN.sub("\n", t)
    t = htmllib.unescape(P_TAG.sub(" ", t)).replace("\xa0", " ")
    return "\n".join(" ".join(x.split()) for x in t.split("\n") if x.strip())


def iso(s):
    s = s or ""
    for pat, order in ((P_DATE, "mdy"), (P_DATE2, "dMy"), (P_DATE3, "Mdy")):
        m = pat.search(s)
        if not m:
            continue
        a, b, y = m.groups()
        try:
            if order == "mdy":
                mo, d = int(a), int(b)
            elif order == "dMy":
                mo, d = MONTHS.get(b[:3].lower()), int(a)
            else:
                mo, d = MONTHS.get(a[:3].lower()), int(b)
            return datetime(int(y), mo, d).strftime("%Y-%m-%d") if mo else None
        except (ValueError, TypeError):
            return None
    return None


def company_of(cell):
    """(name, lines) from 'Company Name and Address'. The name is the first line, plus the second only when that one
    ends the way a company name ends (a subsidiary or division printed on two lines); everything after is the
    address. (None, 0) when the first line is itself an address (no company name printed). A two-line name gets no
    ticker (rows_with_tickers), because its second line may be a subsidiary's name."""
    lines = [ln.strip().rstrip(",") for ln in cell.split("\n") if ln.strip()]
    if not lines or P_ADDR1.search(lines[0]):
        return None, 0
    if len(lines) > 1 and P_COWORD.search(lines[1]) and not P_ADDR1.search(lines[1]) \
            and not P_CITYST.match(lines[1]):
        return lines[0] + " " + lines[1], 2
    return lines[0], 1


def header_map(cells):
    vals = [" ".join(text(c).lower().split()) for _, c in cells]
    idx = []
    for h in HEADERS:
        hits = [i for i, v in enumerate(vals) if v.startswith(h)]
        if len(hits) != 1:
            return None
        idx.append(hits[0])
    return idx if len(set(idx)) == 5 else None


def parse(page, today=None):
    """(rows, n_table_rows, bad) from the listing's HTML.

    Columns are found by the table's own header row (all five headers, each once); without it nothing is read.
    Every row with an H-number in any cell, or a date in its first cell, is counted; one that cannot be read
    exactly (short or merged row, no date, a supplement number, an address where the company name should be, a
    docket or H-number inside the device or company name, a date outside 1996..today or before the year in its
    H-number, or a second copy of an H-number with other data) is reported in `bad`, never guessed."""
    today = today or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    rows, n, bad, cols, conflict = {}, 0, [], None, set()
    for tr in P_ROW.findall(page):
        cells = P_CELL.findall(tr)
        if cols is None:
            cols = header_map(cells) if cells else None
            continue
        if not cells:
            if P_HNUM.search(P_TAG.sub(" ", tr)):     # a row whose cells are not closed: counted, never read
                n += 1
                bad.append("cells not closed: " + " ".join(text(tr).split())[:80])
            continue
        vals = [text(c) for _, c in cells]
        flat = " ".join(vals)
        if not P_HNUM.search(flat) and not iso(vals[cols[0]] if len(vals) > cols[0] else ""):
            continue                                  # a repeated header or a note row
        n += 1
        why = ""
        if len(vals) <= max(cols):
            why = "short or merged row"
        else:
            d_cell, h_cell, name_cell, co_cell, ind_cell = (vals[i] for i in cols)
            d, h = iso(d_cell), P_HNUM.search(h_cell)
            name = name_cell.split("\n")[0].strip()
            company, co_lines = company_of(text(cells[cols[3]][1], spans=True))
            if not d or not h:
                why = "no date or no H-number"
            elif P_SUPP.search(h_cell):
                why = "supplement number"
            elif not name or P_DOCKET.search(name):
                why = "device name missing or holds a docket/H-number"
            elif not company or P_DOCKET.search(company):
                why = "no company name before the address"
            else:
                yy = int(h.group(1)[:2])
                hyear = 1900 + yy if yy >= 90 else 2000 + yy
                if not ("1996-01-01" <= d <= today) or int(d[:4]) < hyear:
                    why = f"date {d} outside 1996..today or before H-number year {hyear}"
        if why:
            bad.append(why + ": " + " | ".join(v.replace("\n", " ")[:40] for v in vals[:5]))
            continue
        hid = "H" + h.group(1)
        r = {"id": hid, "decision_date": d, "trade_name": name, "applicant": company, "applicant_lines": co_lines,
             "indication": " ".join(ind_cell.split()) or None}
        key = (d, name, company)
        if hid in rows and (rows[hid]["decision_date"], rows[hid]["trade_name"], rows[hid]["applicant"]) != key:
            if hid not in conflict:
                bad.append(f"two rows for {hid} with different date, device or company (first copy dropped)")
            conflict.add(hid)
            bad.append(f"two rows for {hid} with different date, device or company (this copy dropped)")
        rows.setdefault(hid, r)
    if cols is None:
        print("  fetch_fda_hde: no header row with the five expected columns; nothing read")
    for hid in conflict:
        rows.pop(hid, None)
    return list(rows.values()), n, bad


def rows_with_tickers(parsed, sec, aliases):
    out = []
    for r in parsed:
        one_line = r["applicant"] and r.get("applicant_lines", 1) == 1
        tk, how = (D.ticker_for(r["applicant"], sec, aliases, r.get("decision_date"))
                   if one_line else (None, None))
        out.append(dict(r, pathway="HDE", decision_code="APPR", fda_url=D.HDE_URL.format(id=r["id"]),
                        ticker=tk, ticker_match=how))
    return out


def problems(rows, n, bad, path=OUT):
    """Why this pull must not replace the cache, or ''."""
    if len(rows) < MIN_ROWS:
        return f"only {len(rows)} rows parsed of {n} table rows recognised (at least {MIN_ROWS} expected)"
    if n and len(bad) > MAX_BAD * n:
        return f"{len(bad)} of {n} table rows did not parse"
    by = {r["id"]: r for r in rows}
    for hid, (d, name, co) in KNOWN.items():
        r = by.get(hid)
        if (not r or r["decision_date"] != d or name not in r["trade_name"]
                or D.norm(r["applicant"] or "") != D.norm(co)):
            got = r and (r["decision_date"], r["trade_name"], r["applicant"])
            return f"known row {hid} is {got or 'missing'}, expected {d}, {name}, {co}"
    try:
        old = {r.get("id"): r.get("decision_date") for r in json.load(open(path)).get("rows") or []}
    except Exception:  # noqa: BLE001
        old = {}
    lost = sorted(set(old) - set(by))
    if lost:
        return f"{len(lost)} committed rows missing from this pull ({', '.join(lost[:5])})"
    moved = sorted(k for k, d in old.items() if by[k]["decision_date"] != d)
    if moved:
        return f"{len(moved)} committed rows have another approval date now ({', '.join(moved[:5])})"
    return ""


LAST_ERROR = []   # why the last get() failed, for the run log (www.fda.gov sometimes refuses CI runners)


def get(url):
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001
            LAST_ERROR[:] = [f"{type(e).__name__}: {e}"[:160]]
            if i < 2:
                time.sleep(3 + 4 * i)
    return None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", help="read a saved copy of the listing instead of fetching it")
    a = ap.parse_args(argv)
    page = open(a.html, encoding="utf-8").read() if a.html else get(LISTING)
    if not page:
        why = f" ({LAST_ERROR[0]})" if LAST_ERROR else ""
        print(f"::warning::fetch_fda_hde: the FDA's HDE listing could not be read{why}; cache NOT replaced")
        return 1
    parsed, n, bad = parse(page)
    why = problems(parsed, n, bad)
    for b in bad[:10]:
        print(f"  unparsed row: {b}")
    if why:
        print(f"::warning::fetch_fda_hde: {why}; cache NOT replaced")
        return 1
    rows = rows_with_tickers(parsed, D.sec_index(), D.load_aliases())
    rows.sort(key=lambda r: (r["decision_date"], r["id"]), reverse=True)
    m = P_CURRENT.search(page)
    out = {
        "fetched": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "FDA, Listing of CDRH Humanitarian Device Exemptions",
        "listing_url": LISTING,
        "content_current_as_of": iso(m.group(1)) if m else None,
        "ticker_basis": "exact one-company match to the SEC's current company list, or a sourced alias; a ticker is "
                        "today's listing, not necessarily the listing on the approval date",
        "count": len(rows),
        "unparsed_rows": len(bad),
        "rows": rows,
    }
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(json.dumps(out, ensure_ascii=False, indent=1))
    os.replace(tmp, OUT)
    tk = sum(1 for r in rows if r["ticker"])
    print(f"fetch_fda_hde: {len(rows)} HDE approvals ({rows[-1]['decision_date']} to {rows[0]['decision_date']}), "
          f"{tk} with a ticker, {len(bad)} table rows unparsed; listing current as of {out['content_current_as_of']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
