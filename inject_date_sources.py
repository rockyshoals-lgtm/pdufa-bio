# -*- coding: utf-8 -*-
"""inject_date_sources.py -- the company or FDA source beside each upcoming PDUFA goal date.

2027-01-01. Writers quote these pages by date (Tim Howland's daily briefing credits /calendar/2027/january), and each
row's source sat one click away on its event page. Bing's AI answer for "pdufa calendar" had moved to a page that opens
on a table of the next dates, while /calendar opened on November 2026. Three blocks, one record (the dataset the event
pages are built from):

  /calendar                   the next NEXT_N goal dates, in a table: date, drug, company, source
  /calendar/{year}/{month}    each date still ahead that month, with the sentence its source states it in, and the link
  /calendar/{year}            every dated goal still ahead that year, folded: date, drug, company, source

A row is printed only when the dataset holds an https source for it AND a source sentence that states its goal date
(tests/test_date_sources.py re-reads the built pages). Quotes are the record's own words, shortened only at the ends and
marked with an ellipsis where cut. Dates, drugs and links; no outcome, no odds. Idempotent; --strip removes the blocks.

    python inject_date_sources.py [--strip] [--dry-run]
"""
import argparse
import glob
import html
import io
import json
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402

B, E = "<!--DSRC:B-->", "<!--DSRC:E-->"
BLOCK = re.compile(re.escape(B) + ".*?" + re.escape(E), re.S)
NEXT_N = 12
HOLD_HUBS = True   # see main(): /calendar and /calendar/{year} tables wait for the Jan 5/7/21 search reads
MAXQ = 190
MON = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
       "December"]
# A source sentence lifted from slides or a bullet list has no full stops to cut at: where its own clause starts. Each
# start is checked against the stored sentence, so it can only shorten it.
CLAUSE = {"/pdufa/CGEM-zipalertinib": "Zipalertinib NDA for relapsed", "/pdufa/PHVS-deucrictibant-ir": "FDA PDUFA goal",
          "/pdufa/ARQT-zoryve": "FDA accepted sNDA for ZORYVE cream 0.05%",
          # red team Jan 1, 2027: the stored sentence joins a headline and a separate line with " - " (BridgeBio), or
          # drops the source's quotation marks and trademark sign (Apnimed); start at the words the source prints.
          "/pdufa/BBIO-encaleret": "PDUFA target action date of",
          "/pdufa/APMD-ad109": "assigned a PDUFA target action date of"}
# the company as it writes itself, where the dataset's vendor spelling differs
COMPANY = {"INSMED": "Insmed", "Biomarin Pharmaceutical": "BioMarin", "Merck &": "Merck", "Shionogi &": "Shionogi",
           "Bristol-Myers Squibb": "Bristol Myers Squibb", "COMPASS Pathways": "Compass Pathways",
           "Karyopharm Therapeutics": "Karyopharm"}
esc = lambda s: html.escape(str(s or "").strip(), quote=True)


def nice(iso, year=True):
    y, m, d = (int(x) for x in iso.split("-"))
    return f"{MON[m - 1]} {d}" + (f", {y}" if year else "")


def date_rx(iso):
    """The goal date as a source writes it: 'January 10, 2027', 'Jan. 10, 2027', '9 February 2027'."""
    y, m, d = (int(x) for x in iso.split("-"))
    mo = rf"(?:{MON[m - 1]}|{MON[m - 1][:3]}\.?)"
    return re.compile(rf"(?:{mo}\s+{d}(?:st|nd|rd|th)?,?\s+{y}|\b{d}(?:st|nd|rd|th)?\s+{mo},?\s+{y})", re.I)


def quote_part(q, iso, clause=""):
    """The part of the source sentence around the goal date, at most MAXQ characters, cut only at word ends and marked
    where cut; '' when the sentence does not state the date."""
    q = re.sub(r"\s+", " ", str(q or "")).strip().strip("\u201c\u201d\"")
    if clause and clause in q:
        q = q[q.index(clause):]
    m = date_rx(iso).search(q)
    if not m:
        return ""
    if clause:
        return q[:m.end()] + ("" if m.end() >= len(q) else "\u2026")
    # the sentence (or bullet) the date sits in
    a = max((x.end() for x in re.finditer(r"(?<=[a-z0-9)\]%])[.;]\s+(?=[A-Z])|\s[\u2022\u25cf]\s*|\s\|\s", q[:m.start()])), default=0)
    tail = re.search(r"(?<!U\.S)[.;](?=\s+[A-Z]|$)|\s[\u2022\u25cf]\s", q[m.end():])
    b = m.end() + (tail.start() + (1 if q[m.end() + tail.start()] == "." else 0) if tail else len(q) - m.end())
    if b - a > MAXQ:                       # keep the date: room before it first, then after
        b = min(b, max(m.end(), a + MAXQ))
        if b < len(q) and not q[b - 1:b] == "." and q[b:b + 1].strip():
            b = max(m.end(), q.rfind(" ", 0, b))
        if b - a > MAXQ:
            a = q.find(" ", b - MAXQ) + 1
    out = q[a:b].strip().rstrip(",")
    pre = "" if a == 0 or re.match(r"[A-Z0-9]", out) and re.search(r"[.;|\u2022\u25cf]\s*$", q[:a]) else "\u2026"
    post = "" if b >= len(q) or out.endswith(".") else "\u2026"
    return pre + out.replace("target action data of", "target action data [sic] of") + post   # Sarepta's own typo


def source_label(src, company):
    """'Genentech press release 2026-09-09' -> 'Genentech press release, Sep 9, 2026'; notes in brackets dropped."""
    s = re.sub(r"\s*\([^()]*\)?", "", str(src or "")).strip()
    s = re.sub(r",? (?:Inc|Ltd|Corp)\.(?= )", "", s)
    s = re.sub(r",?\s*\d{1,2}:\d{2}\s*(?:AM|PM)?\s*ET\b", "", s)
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})|([A-Z][a-z]+) (\d{1,2}), (\d{4})", s)
    when = ""
    if m:
        when = (f"{MON[int(m.group(2)) - 1][:3]} {int(m.group(3))}, {m.group(1)}" if m.group(1) else
                f"{m.group(4)[:3]} {m.group(5)}, {m.group(6)}")
        s = s[:m.start()]
    s = re.split(r"[;,']| Ex\.", s)[0].strip()
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r" exhibit [\d.]+$", "", s)
    if not s or s.lower().startswith("company filing"):
        s = f"{company} filing"
    return s + (f", {when}" if when else "")


def load_uses():
    """{event page: what the application was filed for}, as the month pages already print it ("Filed for ...")."""
    USE.clear()
    for p in sorted(glob.glob(os.path.join(SITE, "calendar", "*", "*", "index.html"))):
        for href, use in re.findall(r'<a class="row"[^>]*href="(/pdufa/[^"]+)"(?:(?!</a>).)*?<bdi>(.*?)</bdi>',
                                    io.open(p, encoding="utf-8").read(), re.S):
            USE[href] = html.unescape(re.sub(r"<[^>]+>", "", use)).strip()


USE = {}


def rows(today):
    load_uses()
    p = os.path.join(SITE, "api", "v1", "dataset.mjs")
    src = io.open(p, encoding="utf-8").read()
    out = []
    for r in json.loads(src[src.index("["):src.rindex("]") + 1]):
        d = str(r.get("d") or "")
        if r.get("type") != "PDUFA" or str(r.get("dp") or "day") != "day" or d < today:
            continue
        if str(r.get("st") or "").lower() in ("decided", "withdrawn"):
            continue
        x, url = r.get("_d") or {}, str(r.get("url") or "")
        link = str(x.get("source_url") or "")
        q = quote_part(x.get("source_quote"), d, CLAUSE.get(url, ""))
        if not link.startswith("https://") or not q or not url.startswith("/pdufa/") \
                or not os.path.exists(os.path.join(SITE, url.strip("/"), "index.html")):
            print(f"  not listed (no source sentence with its date on file): {d} {r.get('t')} {url}")
            continue
        name = re.sub(r"\s*\((?:s?NDA|s?BLA)\)$", "", re.split(r"\s+-\s+|:\s", str(r.get("name") or ""))[0].strip())
        out.append({"d": d, "t": str(r.get("t") or ""), "co": short_co(r.get("company")), "drug": name, "url": url,
                    "src": link, "label": source_label(x.get("source"), short_co(r.get("company"))), "q": q, "use": USE.get(url, "")})
    return sorted(out, key=lambda r: (r["d"], r["t"], r["url"]))


def short_co(c):
    c = re.sub(r"\s*\([^)]*\)", "", str(c or "")).strip()
    for _ in range(2):
        c = re.sub(r"(?:,? &? ?|[,.]?\s+)(?:Inc|LLC|Ltd|Limited|Corp|Corporation|Co|plc|PLC|N\.?V|S\.?A|AG|A/S|Holding AG|Company)\.?$", "",
                   c).strip().rstrip(",")
    return COMPANY.get(c, c)


CELL = "padding:8px 10px 8px 0;border-top:1px solid var(--line);vertical-align:top"
HEAD = "text-align:left;font-weight:600;color:var(--mut2);padding:0 10px 6px 0"


def table(rs, quotes=False, year=True):
    h = ["Goal date", "Drug and use filed for", "Company", "Source and what it says" if quotes else "Source"]
    tr = []
    for r in rs:
        tr.append("<tr>"
                  f'<td style="{CELL};white-space:nowrap"><time datetime="{r["d"]}">{nice(r["d"], year)}</time></td>'
                  f'<td style="{CELL}"><a href="{esc(r["url"])}" style="color:#6fb6ff">{esc(r["drug"])}</a>'
                  + (f'<div style="font-size:12.5px;color:var(--mut2)">{esc(r["use"])}</div>' if r["use"] else "") + '</td>'
                  f'<td style="{CELL}">{esc(r["co"])} ({esc(r["t"])})</td>'
                  + f'<td style="{CELL}"><a href="{esc(r["src"])}" rel="noopener" style="color:#6fb6ff">{esc(r["label"])}</a>'
                  + (f'<div style="font-size:12.5px;color:var(--mut2)">&ldquo;{esc(r["q"])}&rdquo;</div>' if quotes else "")
                  + '</td>'
                  "</tr>")
    return ('<div style="overflow-x:auto"><table style="border-collapse:collapse;width:100%;font-size:13.5px;color:#dce7f7">'
            f'<thead><tr>{"".join(f"<th scope=col style={chr(34)}{HEAD}{chr(34)}>{x}</th>" for x in h)}</tr></thead>'
            f'<tbody>{"".join(tr)}</tbody></table></div>')


NOTE = ('<p style="font-size:12.5px;color:var(--mut2);margin:8px 0 0">A PDUFA goal date is the FDA\u2019s target for '
        'finishing its review; the agency can act earlier, and a date can move.</p>')
WRAP = '<section style="margin:18px 0 22px">'


def main_block(rs):
    rs = rs[:NEXT_N]
    if not rs:
        return ""
    return (f'{B}{WRAP}<h3 id="next-dates" style="font-size:15px;margin:0 0 8px">Next {len(rs)} FDA decision dates, '
            f'each with its source</h3>{table(rs)}{NOTE}</section>{E}')


def month_block(rs, y, m):
    if not rs:
        return ""
    n = len(rs)
    return (f'{B}{WRAP}<h2 id="sources" style="font-size:17px;margin:0 0 8px">Where {"each" if n > 1 else "the"} '
            f'{MON[m - 1]} {y} date comes from</h2>{table(rs, quotes=True, year=False)}{NOTE}</section>{E}')


def year_block(rs, y):
    if not rs:
        return ""
    return (f'{B}<details id="sources" style="margin:18px 0 22px"><summary style="cursor:pointer;font-size:17px;'
            f'font-weight:700;color:#eef4fc;padding:6px 0">Every dated {y} goal with its source: {len(rs)} rows</summary>'
            f'{table(rs, year=False)}{NOTE}</details>{E}')


def put(doc, block, anchors):
    doc = BLOCK.sub("", doc)
    if not block:
        return doc
    for a in anchors:
        i = doc.find(a)
        if i >= 0:
            return doc[:i] + block + doc[i:]
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--strip", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    today = eastern_today().isoformat()
    rs = [] if a.strip else rows(today)
    cal = os.path.join(SITE, "calendar")
    # HOLD_HUBS (red team, Jan 1, 2027): /calendar and /calendar/{year} stay as they are until the search readings in
    # handoff/search-plan.md are taken (home title and Google "pdufa calendar" on Jan 5; /calendar/2027 for "pdufa dates
    # 2027" and "pdufa calendar 2027" on Jan 7 and Jan 21). A table at the top of either would confound those reads.
    # Set HOLD_HUBS = False after the Jan 21 read, with the revert rule in search-plan.md recorded first. While held, the
    # strip still removes any block already on those pages.
    held = HOLD_HUBS and not a.strip
    jobs = [(os.path.join(cal, "index.html"), "" if held else main_block(rs), ["<!--SEARCH:BEGIN-->"])]
    for y in sorted(d for d in os.listdir(cal) if re.fullmatch(r"\d{4}", d)):
        yp = os.path.join(cal, y, "index.html")
        jobs.append((yp, "" if held else year_block([r for r in rs if r["d"][:4] == y], y),
                     ["<!--YFAQ:BEGIN-->", "<!--TICKERIDX:BEGIN-->"]))
        for i, mn in enumerate(MON, 1):
            jobs.append((os.path.join(cal, y, mn.lower(), "index.html"),
                         month_block([r for r in rs if r["d"][:7] == f"{y}-{i:02d}"], y, i),
                         ["<!--MPF:BEGIN-->", "<!--TICKERIDX:BEGIN-->"]))
    wrote = miss = 0
    for p, block, anchors in jobs:
        if not os.path.exists(p):
            continue
        doc = io.open(p, encoding="utf-8", newline="").read()
        new = put(doc, block, anchors)
        if new is None:
            miss += 1
            print(f"  NO PLACE for the source table on {os.path.relpath(p, SITE)}")
            continue
        if new != doc:
            wrote += 1
            if not a.dry_run:
                io.open(p, "w", encoding="utf-8", newline="").write(new)
    print(f"date sources: {len(rs)} upcoming goal dates with a source; {wrote} page(s) {'would change' if a.dry_run else 'written'}")
    return 1 if miss else 0


if __name__ == "__main__":
    sys.exit(main())
