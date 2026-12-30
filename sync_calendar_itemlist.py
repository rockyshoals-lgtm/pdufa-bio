# -*- coding: utf-8 -*-
"""sync_calendar_itemlist.py -- the /calendar JSON-LD ItemList is rebuilt from the page's own
still-ahead rows, every build.

Audit 09-06 0840 NEW-1: the ItemList "2026 FDA PDUFA Calendar" was pre-rendered HTML that no CI
step touched. On 2026-09-06 it listed 54 Events against 48 visible ahead rows: 16 decided
applications (camizestrant, rusfertide, oveporexton, Enhertu, ...) were still told to every schema
consumer as EventScheduled, and 9 live rows (SRRK, INCY, RHHBY, GSK, AGIO, CYTK, REGN, CORT, GILD)
were absent. The visible table had been fixed layer by layer; the machine-readable copy of it had
not. "Site knows but does not say", one layer down.

Rule: the ItemList is DERIVED from the rendered rows immediately before it is written, the same way
build_hub_lede.py counts its sentence. It cannot disagree with the table because it is the table.

An "ahead" row is one with an /pdufa/ href, no decision marker (data-dec, checkmark, Approved,
CRL), and a date that is today (Eastern) or later -- or a quarter-only date. That is the same
definition the lede uses for "still ahead", so numberOfItems == the lede's ahead count.

Quarter-only rows carry startDate at month precision (the quarter's last month, which is the
month the page files them under) and say so in `description`; no day is invented.

Owner: this script is the ONLY writer of the /calendar ItemList (grep: numberOfItems). The two
one-off fix_calendar_page*.py scripts are retired from that role.

    python sync_calendar_itemlist.py [--dry-run]
"""
import argparse, html, json, os, re, sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from site_dates import eastern_today, row_ahead, window_end

SITE = os.path.join(HERE, "pdufa_site_src")
PAGE = os.path.join(SITE, "calendar", "index.html")
BASE = "https://www.pdufa.bio"

ROW = re.compile(r'<a class="row"([^>]*)>(.*?)</a>', re.S)
Q_LAST_MONTH = {1: "03", 2: "06", 3: "09", 4: "12"}


def text_of(frag):
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", frag))).strip()


def ahead_rows(doc, today):
    """[(href, ticker, label, iso_or_None, quarter_or_None)] for rows still ahead."""
    out = []
    for attrs, frag in ROW.findall(doc):
        href = re.search(r'href="([^"]+)"', attrs)
        if not href or not href.group(1).startswith("/pdufa/"):
            continue
        if "data-dec" in attrs:
            continue
        t = text_of(frag)
        low = t.lower()
        if "✓" in t or "approved" in low or "crl" in low or "complete response" in low:
            continue
        iso = re.search(r"\d{4}-\d{2}-\d{2}", t)
        # design change 8 red team: the same rule as the lede (site_dates.row_ahead). A past goal date is waiting on
        # the FDA, not ahead; a month or quarter is ahead until it ends; an "(est.)" row has no source and is no goal
        # date. The lede and this list had swapped sets (it held the two (est.) rows and left out the month windows).
        if not row_ahead(t, iso.group(0) if iso else None, today):
            continue
        if iso:
            d, qq = iso.group(0), None
        else:
            if not window_end(t):
                continue
            q = re.search(r"\bQ([1-4])\s+(\d{4})", t)
            mo = re.search(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+(\d{4})\b", t)
            if q:
                d, qq = None, ("Q", int(q.group(1)), q.group(2))
            elif mo:
                d, qq = None, ("M", mo.group(1), mo.group(2))
            else:
                continue
        # "SRRK · 2026-09-30 Apitegromab - (SAPPHIRE)" -> ticker + description
        m = re.match(r"([A-Z][A-Z0-9.\-]*)\s*(?:&middot;|·)\s*(.*)", t)
        ticker = m.group(1) if m else href.group(1).split("/")[2].split("-")[0].upper()
        # 2026-10-18: the row's "goal date moved from ..." tag (inject_goal_date_moves.py) is row furniture, not
        # the event's name; strip it before the name is taken.
        dfrag = re.search(r'<div class="d">(.*?)</div>', frag, re.S)
        desc = text_of(re.sub(r'<span class="(?:dm|scav)">.*?</span></span>', "", dfrag.group(1), flags=re.S)) if dfrag else t
        out.append((href.group(1), ticker, desc, d, qq))
    return out


def dated_rows(doc):
    """/pdufa/ rows whose date this parser can read (an ISO day, or a month or quarter window)."""
    n = 0
    for attrs, frag in ROW.findall(doc):
        if 'href="/pdufa/' not in attrs:
            continue
        t = text_of(frag)
        if re.search(r"\d{4}-\d{2}-\d{2}", t) or window_end(t):
            n += 1
    return n


def grid_year(doc):
    """The last year /calendar's month heads name (2026 for the 2026 grid)."""
    ys = re.findall(r'<div class="mhead">[A-Za-z]+ (\d{4})</div>', doc)
    return max(ys) if ys else "9999"


MONTHS_LONG = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
               "November", "December"]


def build_items(rows):
    items = []
    for pos, (href, ticker, desc, iso, qq) in enumerate(rows, 1):
        name = f"{ticker} — {desc}" if ticker else desc
        if len(name) > 110:
            name = name[:109].rstrip() + "…"
        ev = {"@type": "Event", "name": name, "url": BASE + href,
              "eventAttendanceMode": "https://schema.org/OnlineEventAttendanceMode",
              "eventStatus": "https://schema.org/EventScheduled",
              "location": {"@type": "VirtualLocation", "url": BASE + href}}
        if iso:
            ev["startDate"] = iso
        else:
            kind, w, yr = qq
            if kind == "Q":
                ev["startDate"] = f"{yr}-{Q_LAST_MONTH[w]}"
                ev["description"] = (f"FDA goal date disclosed by the sponsor only as Q{w} {yr}; "
                                     f"no day has been announced.")
            else:
                mi = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"].index(w) + 1
                ev["startDate"] = f"{yr}-{mi:02d}"
                ev["description"] = (f"FDA goal date disclosed only as {MONTHS_LONG[mi - 1]} {yr}; "
                                     f"no day has been announced.")
        items.append({"@type": "ListItem", "position": pos, "item": ev})
    return items


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    doc = open(PAGE, encoding="utf-8", errors="replace").read()
    today = eastern_today().isoformat()
    rows = ahead_rows(doc, today)
    # 2026-12-30 (run 52801999219): Cogent's Dec 30 goal date moved to Mar 30, 2027, leaving no 2026 goal date ahead on
    # the 2026 grid, and this refusal stopped the build. The markup check is that the page still has /pdufa/ rows;
    # zero AHEAD rows at year end is a true state, and the ItemList then lists none (build_hub_lede's year-end sentence).
    # Red team: a /pdufa/ row with no readable date (a date-format change) is still a markup break, so at least one
    # /pdufa/ row must carry an ISO day or a month/quarter window.
    # Zero ahead is accepted only from December of the grid's last year on; earlier in the year it is still refused.
    if not rows and not (dated_rows(doc) and today >= f"{grid_year(doc)}-12-01"):
        print("  REFUSING: 0 ahead rows on /calendar, and it is not year end with dated /pdufa/ rows -- markup changed?")
        sys.exit(2)
    items = build_items(rows)
    il = {"@context": "https://schema.org", "@type": "ItemList",
          "name": "2026 FDA PDUFA Calendar", "numberOfItems": len(items),
          "itemListElement": items}
    block = '<script type="application/ld+json">' + json.dumps(il, ensure_ascii=False) + '</script>'
    pat = re.compile(r'<script type="application/ld\+json">\{"@context":\s*"https://schema.org",\s*'
                     r'"@type":\s*"ItemList",\s*"name":\s*"2026 FDA PDUFA Calendar".*?</script>', re.S)
    new, n = pat.subn(lambda m: block, doc, count=1)
    if n == 0:
        # First time: place it right after the @graph block that carries the BreadcrumbList.
        anchor = re.search(r'</script>', doc[doc.find('"BreadcrumbList"'):])
        i = doc.find('"BreadcrumbList"') + anchor.end()
        new = doc[:i] + block + doc[i:]
    if not a.dry_run:
        open(PAGE, "w", encoding="utf-8").write(new)
    print(f"  /calendar ItemList: {len(items)} items from {len(rows)} ahead rows "
          f"(as of {today} Eastern){' [dry run]' if a.dry_run else ''}")
    for href, ticker, desc, iso, qq in rows:
        print(f"    {ticker:<6} {iso or (('Q%s %s' % qq[1:]) if qq[0] == 'Q' else ('%s %s' % qq[1:])):<10} {href}")
    sync_month_pages(today, a.dry_run)


# 2026-09-19: the month pages (/calendar/2026/september ...) carried an ItemList named
# "<Month> <Year> FDA PDUFA dates" written ONCE by seo_pass14_fixups.py ("if ItemList not in
# page") and never touched again. By 09-19 June/July/August listed decided events as scheduled,
# September listed three decided events (TLX, NUVL, RARE) and omitted the two still ahead,
# November listed 3 of 13, and August's numberOfItems (6) did not even match its own list (4).
# Same owner, same definition of "ahead", same Event items as /calendar, every run.
# Inside a @graph the object carries no "@context" (pass-14 shape); standalone it does.
MONTH_IL = re.compile(r',?\{(?:"@context":\s*"https://schema\.org",\s*)?"@type":\s*"ItemList",\s*'
                      r'"name":\s*"([A-Z][a-z]+ 20\d\d) FDA PDUFA dates".*?"itemListElement":\s*\[[^\]]*\]\}', re.S)
MONTH_IL_BLOCK = re.compile(r'<script type="application/ld\+json">\{"@context":\s*"https://schema\.org",\s*'
                            r'"@type":\s*"ItemList",\s*"name":\s*"[A-Z][a-z]+ 20\d\d FDA PDUFA dates".*?</script>', re.S)


def sync_month_pages(today, dry):
    import glob
    root = os.path.dirname(PAGE)
    for p in sorted(glob.glob(os.path.join(root, "20[0-9][0-9]", "*", "index.html"))):
        doc = open(p, encoding="utf-8", errors="replace").read()
        mm = re.search(r"[\\/](20\d\d)[\\/]([a-z]+)[\\/]index\.html$", p)
        label = f"{mm.group(2).capitalize()} {mm.group(1)}"
        rows = ahead_rows(doc, today)
        items = build_items(rows)
        il = {"@context": "https://schema.org", "@type": "ItemList",
              "name": f"{label} FDA PDUFA dates", "numberOfItems": len(items),
              "itemListElement": items}
        obj = json.dumps(il, ensure_ascii=False)
        gobj = json.dumps({k: v for k, v in il.items() if k != "@context"}, ensure_ascii=False)
        new = MONTH_IL_BLOCK.sub("", doc)                  # one list per page: drop any standalone copy
        if MONTH_IL.search(new):                           # object inside a @graph (pass-14 shape)
            new = MONTH_IL.sub(lambda m: (("," if m.group(0).startswith(",") else "") + gobj) if items else "", new, count=1)
            new = new.replace('"@graph":[,', '"@graph":[')   # removed the first object of a graph
        elif items:
            i = new.find("</head>")
            new = new[:i] + '<script type="application/ld+json">' + obj + '</script>' + new[i:]
        if new != doc:
            if not dry:
                open(p, "w", encoding="utf-8").write(new)
            print(f"  {os.path.relpath(p, os.path.dirname(root))}: month ItemList -> {len(items)} ahead"
                  + (" (removed: none ahead)" if not items else ""))


if __name__ == "__main__":
    main()
