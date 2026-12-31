# -*- coding: utf-8 -*-
"""build_calendar_year_hub.py -- /calendar/{next year}: every PDUFA goal date already set beyond /calendar's window.

Audit 2026-11-05 (UX + search). /calendar's live grid ends at December 2026 and had no link to any 2027 month, while
35 sourced 2027 goal dates sat on month pages reachable only by paging through December. The homepage said "tracks 25
upcoming FDA decision dates". A reader -- or a search engine, or an answer engine asked "pdufa dates 2027" -- had no
entry point to more than half the forward calendar.

This writes, for every year after /calendar's last month heading that has month pages:
  /calendar/{YEAR}           a year hub: one quotable sentence, the rows grouped by month (copied from the month
                             pages, so it can never disagree with them), month links
  /calendar  AHEAD block     "Already set for {YEAR}: N FDA goal dates" with month chips, before the company index
Rows are read from the published month pages (same rule as every other count on the site). Idempotent; a page is
rewritten only when its content changes.

    python build_calendar_year_hub.py [--dry-run]
"""
import argparse
import glob
import html
import io
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
CAL = os.path.join(SITE, "calendar")
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402

MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
          "november", "december"]
B, E = "<!--AHEAD:BEGIN-->", "<!--AHEAD:END-->"
ROW = re.compile(r'<a class="row"[^>]*>.*?</a>', re.S)


def rows_on(p, today):
    doc = io.open(p, encoding="utf-8", errors="replace").read()
    g = doc.find('<div class="grid"')
    doc = doc[g:doc.find('<div class="callout">', g)] if g >= 0 else ""
    out = []
    for r in ROW.findall(doc):
        d = re.search(r"(\d{4}-\d{2}-\d{2})", r)
        if "data-dec" in r or (d and d.group(1) < today):
            continue
        out.append((d.group(1) if d else "", r))
    return sorted(out)


def window_rows(y, today):
    """2026-12-22: undecided PDUFA rows of year y whose sponsor gave the goal only as a quarter, half or the year.

    They sit on no month page (a month page lists dated goals), so the year hub was the only place left to list them:
    Zealand's dasiglucagon ("end of the second quarter of 2027") and AstraZeneca's two Q2 2027 goals linked "every 2027
    PDUFA date" from their own pages and were not on it. Listed apart from the dated rows and never counted with them.
    Each links its own event page, which states the period and its source."""
    from site_windows import window_label, NOT_ANNOUNCED_LABEL  # noqa: E402
    p = os.path.join(SITE, "api", "v1", "dataset.mjs")
    src = io.open(p, encoding="utf-8").read()
    out = []
    for r in json.loads(src[src.index("["):src.rindex("]") + 1]):
        if r.get("type") != "PDUFA" or str(r.get("dp") or "day") == "day":
            continue
        if str(r.get("st") or "").lower() in ("decided", "withdrawn") or str(r.get("d") or "")[:4] != y:
            continue
        url = str(r.get("url") or "")
        if not url.startswith("/pdufa/") or not os.path.exists(os.path.join(SITE, url.strip("/"), "index.html")):
            continue
        if window_label(r) == NOT_ANNOUNCED_LABEL:   # no goal stated at all (Novo's Mim8): not a period goal
            continue
        name = re.sub(r"\s+-\s+.*$", "", str(r.get("name") or ""))
        out.append((str(r.get("d")), window_label(r), str(r.get("t") or ""), name, str(r.get("company") or ""), url))
    return sorted(out)


# 2026-12-24 (SEO thread): "pdufa dates 2027" pages that AI answers cite (BiopharmaWatch, Assyro) answer the year's
# questions in their own words: how many, which comes first, which month is busiest, whether a date can move. The year
# hub listed the rows and answered none of them. Every answer is counted from the rows on this page.
_MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _pretty(iso, full=False):
    y_, m_, d_ = iso.split("-")
    return f"{(MONTHS[int(m_) - 1].capitalize() if full else _MON[int(m_) - 1])} {int(d_)}, {y_}"


def _row_parts(r):
    tk = re.search(r'<div class="t">([^<&]+?)\s*(?:&middot;|·)', r)
    d = re.search(r'<div class="d">(.*?)(?:<!--|<span|</div>)', r, re.S)
    nm = html.unescape(re.sub(r"<[^>]+>", "", d.group(1))).strip() if d else ""
    nm = re.split(r"\s+-\s+|:\s", nm)[0].strip()
    return (tk.group(1).strip() if tk else ""), nm


def year_faq(y, months, n, per, n_win, today):
    qa = []
    more = (f" {n_win} more {'is' if n_win == 1 else 'are'} stated only to a quarter or the year." if n_win else "")
    qa.append((f"How many PDUFA dates are set for {y}?",
               f"{n} FDA PDUFA goal date{'s are' if n != 1 else ' is'} set for {y} on a stated day, as of "
               f"{_pretty(today, True)}: {per}.{more}"))
    rows = sorted(r for _, rr in months for r in rr)
    if rows:
        d0 = rows[0][0]
        same = [_row_parts(r) for d, r in rows if d == d0][:3]
        names = "; ".join(f"{nm} ({tk})" if tk else nm for tk, nm in same if nm)
        if names:
            qa.append((f"What is the first PDUFA date of {y}?", f"{_pretty(d0)}: {names}."))
    counts = [(len(rr), m) for m, rr in months if rr]
    if counts:
        top = max(c for c, _ in counts)
        best = [m.capitalize() for c, m in counts if c == top]
        qa.append((f"Which month of {y} has the most PDUFA dates?",
                   (f"{best[0]} {y}, with {top} dates." if len(best) == 1 else
                    f"{', '.join(best[:-1])} and {best[-1]} {y}, with {top} dates each.")))
    qa.append((f"Can a {y} PDUFA date change?",
               "Yes. The FDA can act before the date, and if the company sends a major amendment late in the review, "
               "the FDA can extend the goal by three months (PDUFA VII commitment letter). Each row's event page "
               "records the source of the date and any change."))
    return qa


def faq_html(qa):
    return ('<!--YFAQ:BEGIN--><h2 id="questions" style="font-size:17px;margin:26px 0 6px">Questions</h2>'
            + "".join(f'<h3 style="font-size:15px;margin:14px 0 4px">{html.escape(q)}</h3>'
                      f'<p style="color:var(--mut2);margin:0 0 8px">{html.escape(a)}</p>' for q, a in qa)
            + "<!--YFAQ:END-->")


NEXT_MONTHS = 4


def next_links(y, months):
    """2026-12-31 (daily search routine): none of April 2027's ten decision pages had ever been crawled, and neither the
    home page nor /calendar linked any of them; Google reaches an event page only through its month page. The AHEAD
    block on /calendar now also lists, in plain links, every dated goal of the next NEXT_MONTHS months of year y that has
    rows, so each of those event pages is one link from /calendar. The rows are the month pages' own rows (rows_on: dated,
    undecided, not past), so the list can never disagree with them; only rows that link an existing /pdufa/ page are
    listed. These are plain <a> tags, never <a class="row">, so the /calendar row parsers (ItemList, counts) ignore them."""
    parts = []
    shown = 0
    for m, rr in months:
        if not rr or shown >= NEXT_MONTHS:
            continue
        links = []
        for d, r in rr:
            href = re.search(r'href="(/pdufa/[^"]+)"', r)
            if not href or not os.path.exists(os.path.join(SITE, href.group(1).strip("/"), "index.html")):
                continue
            tk, nm = _row_parts(r)
            label = " &middot; ".join(html.escape(x) for x in (tk, nm) if x) or html.escape(href.group(1).split("/")[-1])
            day = f" ({_MON[int(d[5:7]) - 1]} {int(d[8:10])})" if d else ""
            links.append(f'<a href="{html.escape(href.group(1))}">{label}</a>{day}')
        if not links:
            continue
        shown += 1
        parts.append(f'<p style="margin:6px 0;font-size:13px;line-height:1.7"><b><a href="/calendar/{y}/{m}">'
                     f'{m.capitalize()} {y}</a>:</b> ' + "; ".join(links) + "</p>")
    if not parts:
        return ""
    return ('<div style="margin:12px 0 0"><div style="font-size:12.5px;color:var(--mut2);margin:0 0 2px">Next decision '
            'pages, by goal date:</div>' + "".join(parts) + "</div>")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    today = eastern_today().isoformat()
    main_p = os.path.join(CAL, "index.html")
    main_doc = io.open(main_p, encoding="utf-8").read()
    heads = re.findall(r'<div class="mhead">[A-Za-z]+ (\d{4})</div>', main_doc)
    cal_year = max(heads) if heads else today[:4]
    years = sorted({p.split(os.sep)[-3] for p in glob.glob(os.path.join(CAL, "20[0-9][0-9]", "*", "index.html"))
                    if p.split(os.sep)[-2] in MONTHS and p.split(os.sep)[-3] > cal_year})
    ahead_html = ""
    for y in years:
        months = []
        for i, m in enumerate(MONTHS):
            p = os.path.join(CAL, y, m, "index.html")
            if os.path.exists(p):
                months.append((m, rows_on(p, today)))
        n = sum(len(r) for _, r in months)
        if not n:
            continue
        shell = io.open(os.path.join(CAL, y, months[0][0], "index.html"), encoding="utf-8").read()
        mname0 = f"{months[0][0].capitalize()} {y}"
        per = ", ".join(f"{len(r)} in {m.capitalize()}" for m, r in months if r)
        first = next((r for _, rr in months for r in rr), None)
        lede = (f"pdufa.bio lists {n} FDA PDUFA goal date{'s' if n != 1 else ''} already set for {y}, each taken from "
                f"the sponsor's own SEC filing or press release: {per}. Dates move when the FDA extends a review; "
                f"every row links the event page that records the source and any change.")
        title = f"PDUFA Dates {y}: {n} FDA Decision Dates Already Set | pdufa.bio"
        desc = (f"{n} FDA PDUFA goal dates already announced for {y}, by month, each with company, ticker, drug and "
                f"the sponsor filing that set it. Updated daily.")
        body = []
        for m, rr in months:
            if not rr:
                continue
            body.append(f'<h2 style="font-size:17px;margin:22px 0 6px"><a href="/calendar/{y}/{m}">{m.capitalize()} {y}</a>'
                        f' <span style="color:var(--mut2);font-size:13px;font-weight:400">{len(rr)} date'
                        f'{"s" if len(rr) != 1 else ""}</span></h2><div class="grid">' + "".join(r for _, r in rr) + "</div>")
        win = window_rows(y, today)
        if win:
            body.append(f'<h2 id="windows" style="font-size:17px;margin:22px 0 6px">Stated only to a quarter or the year '
                        f'<span style="color:var(--mut2);font-size:13px;font-weight:400">{len(win)} goal'
                        f'{"s" if len(win) != 1 else ""}</span></h2><div style="font-size:12.5px;color:var(--mut2);'
                        f'line-height:1.6;margin:0 0 8px">These sponsors gave the FDA goal as a period, not a day, so '
                        f'they are not counted in the {n} dates above and are on no month page.</div>'
                        '<ul style="margin:0 0 8px;padding-left:18px;line-height:1.8">'
                        + "".join(f'<li><a href="{html.escape(u)}">{html.escape(t)} &middot; {html.escape(lab)}: '
                                  f'{html.escape(nm)}</a>{" (" + html.escape(co) + ")" if co else ""}</li>'
                                  for _, lab, t, nm, co, u in win) + "</ul>")
        doc = shell
        # January's "Same month" line (inject_month_crosslinks.py) is that month's, not the year's: drop it from the copy.
        doc = re.sub(r"<!--MXL:BEGIN-->.*?<!--MXL:END-->", "", doc, flags=re.S)
        doc = re.sub(r"<title>[^<]*</title>", f"<title>{html.escape(title, quote=False)}</title>", doc, count=1)
        for attr, name, val in (("name", "description", desc), ("property", "og:title", title),
                                ("property", "og:description", desc), ("name", "twitter:title", title),
                                ("name", "twitter:description", desc)):
            doc = re.sub(r'(<meta ' + attr + r'="' + re.escape(name) + r'" content=")[^"]*(")',
                         lambda mm: mm.group(1) + html.escape(val, quote=True) + mm.group(2), doc, count=1)
        url = f"https://www.pdufa.bio/calendar/{y}"
        doc = re.sub(r'(<link rel="canonical" href=")[^"]*(")', rf"\g<1>{url}\g<2>", doc, count=1)
        doc = re.sub(r'(<meta property="og:url" content=")[^"]*(")', rf"\g<1>{url}\g<2>", doc, count=1)
        doc = re.sub(r'<script type="application/ld\+json">.*?</script>', "", doc, flags=re.S)
        ld = {"@context": "https://schema.org", "@graph": [
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": "https://www.pdufa.bio/"},
                {"@type": "ListItem", "position": 2, "name": "Calendar", "item": "https://www.pdufa.bio/calendar"},
                {"@type": "ListItem", "position": 3, "name": f"{y} PDUFA dates", "item": url}]},
            {"@type": "CollectionPage", "name": title.split(" | ")[0], "url": url, "description": desc,
             "hasPart": [{"@type": "WebPage", "name": f"{m.capitalize()} {y} PDUFA dates",
                          "url": f"https://www.pdufa.bio/calendar/{y}/{m}"} for m, rr in months if rr]}]}
        doc = doc.replace("</head>", f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script></head>', 1)
        doc = re.sub(r'<div class="bc">.*?</div>', f'<div class="bc"><a href="/">Home</a> &rsaquo; <a href="/calendar">Calendar</a> '
                     f'&rsaquo; {y}</div>', doc, count=1, flags=re.S)
        doc = re.sub(r"<h1>.*?</h1>", f'<h1>{y} <span class="g">FDA PDUFA dates</span></h1>', doc, count=1, flags=re.S)
        doc = re.sub(r'<div class="sub">.*?</div>', f'<div class="sub">{html.escape(lede)}</div>', doc, count=1, flags=re.S)
        doc = re.sub(r'<div class="pn">.*?</div>', f'<div class="pn"><a href="/calendar">&larr; {cal_year} calendar</a>'
                     f'<a href="/calendar/{y}/{months[0][0]}">{mname0} &rarr;</a></div>', doc, count=1, flags=re.S)
        doc = re.sub(r'<span class="count">[^<]*</span>', f'<span class="count">{n} PDUFA dates</span>', doc, count=1)
        # the month page's own 'PDUFA dates in <Month Year>' sentences (build_month_pdufa_faq.py, between the grid and
        # the callout since #458) are about that month alone: not carried onto the year page. Run 649 failed here.
        doc = re.sub(r"<!--MPF:BEGIN-->.*?<!--MPF:END-->", "", doc, flags=re.S)
        g = doc.index('<div class="grid" style="margin-top:12px">')
        ge = doc.index('</div><div class="callout">', g) + len("</div>")
        faq = year_faq(y, months, n, per, len(win), today)
        doc = doc[:g] + "".join(body) + faq_html(faq) + doc[ge:]
        ld["@graph"].append({"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]})
        doc = re.sub(r'<script type="application/ld\+json">.*?</script>',
                     lambda _m: f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>',
                     doc, count=1, flags=re.S)
        tks = sorted({re.sub(r"\s.*", "", tk) for _, rr in months for _, r in rr
                      for tk in re.findall(r'<div class="t">([A-Z][A-Z./ ]{0,20}?)\s*(?:&middot;|·)', r)
                      for tk in tk.split(" / ")})
        chip = ('<a href="/ticker/{0}" style="display:inline-block;padding:3px 8px;margin:2px;border:1px solid '
                'var(--line);border-radius:7px;font-size:12.5px;text-decoration:none" class="lit">{0}</a>')
        doc = re.sub(r"(<!--TICKERIDX:BEGIN-->.*?<div>)(?:<a href=\"/ticker/[^\"]+\"[^>]*>[^<]*</a>)*(</div>)",
                     lambda mm: mm.group(1) + "".join(chip.format(t) for t in tks) + mm.group(2), doc, count=1, flags=re.S)
        # the month page's FAQ block speaks about one month; the hub has its own lede instead
        doc = re.sub(r"<!--FAQ:BEGIN-->.*?<!--FAQ:END-->", "", doc, flags=re.S)
        out = os.path.join(CAL, y, "index.html")
        old = io.open(out, encoding="utf-8").read() if os.path.exists(out) else ""
        if re.sub(r"<!--FRESH:BEGIN-->.*?<!--FRESH:END-->", "", old, flags=re.S) != \
                re.sub(r"<!--FRESH:BEGIN-->.*?<!--FRESH:END-->", "", doc, flags=re.S) and not a.dry_run:
            io.open(out, "w", encoding="utf-8").write(doc)
            print(f"  /calendar/{y}: {n} dates ({per})")
        chips = "".join(f'<a href="/calendar/{y}/{m}" style="display:inline-block;padding:5px 10px;margin:3px;border:1px solid '
                        f'var(--line);border-radius:8px;font-size:13px;text-decoration:none" class="lit">{m.capitalize()} '
                        f'{y} <b>{len(rr)}</b></a>' for m, rr in months if rr)
        ahead_html += (f'<section style="margin:26px 0 8px;padding-top:14px;border-top:1px solid var(--line)">'
                       f'<h2 style="font-size:16px;margin:0 0 4px"><a href="/calendar/{y}">Already set for {y}: {n} FDA goal '
                       f'date{"s" if n != 1 else ""}</a></h2><div style="font-size:12.5px;color:var(--mut2);line-height:1.6;'
                       f'margin:0 0 8px">Sponsors have announced these {y} PDUFA dates; each month page lists them with '
                       f'their sources.</div><div>{chips}</div>{next_links(y, months)}</section>')
    block = B + ahead_html + E
    new = main_doc
    if B in new:
        new = re.sub(re.escape(B) + ".*?" + re.escape(E), lambda _: block, new, flags=re.S)
    elif "<!--TICKERIDX:BEGIN-->" in new:
        new = new.replace("<!--TICKERIDX:BEGIN-->", block + "<!--TICKERIDX:BEGIN-->", 1)
    if new != main_doc and not a.dry_run:
        io.open(main_p, "w", encoding="utf-8").write(new)
        print("  /calendar: AHEAD block written")
    print(f"year hubs: {', '.join(years) or 'none'}" + (" [dry run]" if a.dry_run else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
