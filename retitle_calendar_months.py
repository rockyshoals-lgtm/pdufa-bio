# -*- coding: utf-8 -*-
"""retitle_calendar_months.py -- month calendar pages say in their title how many FDA decision dates they hold.

Audit 2026-10-24 (Bing). For "upcoming PDUFA dates November 2026" Bing ranks /calendar and /calendar/2026/november
first and third, but the month page's title was "November 2026 FDA PDUFA Calendar" with a generic description, while
the competing results lead with a count ("PDUFA Dates November 2026: 17 FDA Decisions"). The count we can state is the
number of dated rows the page itself lists, so that is the number used: title, description, og:title,
og:description, twitter:title. Idempotent; pages without rows are left alone.

    python retitle_calendar_months.py [--dry-run]
"""
import argparse
import glob
import html
import io
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
          "november", "december"]


def sub_meta(doc, attr, name, value):
    v = html.escape(value, quote=True)
    return re.sub(r'(<meta ' + attr + r'="' + re.escape(name) + r'" content=")[^"]*(")',
                  lambda m: m.group(1) + v + m.group(2), doc, count=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    changed = 0
    for p in sorted(glob.glob(os.path.join(SITE, "calendar", "20[0-9][0-9]", "*", "index.html"))):
        month, year = os.path.basename(os.path.dirname(p)), os.path.basename(os.path.dirname(os.path.dirname(p)))
        if month not in MONTHS:
            continue
        doc = io.open(p, encoding="utf-8", errors="replace").read()
        n = len(re.findall(r'<a class="row"', doc))
        if not n:
            continue
        mname = month.capitalize()
        # 2026-11-21 (round 4): Bing Copilot read this month's decided rows (marked with a tick) as still upcoming. The
        # count now says how many already have a decision, in the chip, the description and the FAQ answer.
        # Red team 2026-11-21: a withdrawn application (MRK I-DXd, October) wears data-dec too, but nothing was decided;
        # it is counted apart. The description stays under the 160-character budget (test_meta_lengths).
        wd = len(re.findall(r'<a class="row" data-dec="1" data-wd="1"', doc))
        dec = len(re.findall(r'<a class="row" data-dec="1"', doc)) - wd
        pend = n - dec - wd
        parts = (f"{pend} awaiting a decision, {dec} decided" + (f", {wd} withdrawn" if wd else "")) if (dec or wd) else ""
        split = f" ({parts})" if parts else ""
        title = f"{mname} {year} PDUFA Calendar: {n} FDA Decision Date{'s' if n != 1 else ''} | pdufa.bio"
        desc = (f"{n} FDA PDUFA date{'s' if n != 1 else ''} in {mname} {year}" + (f": {parts}" if parts else "")
                + ". Each row gives company, ticker, drug and its primary source.")
        new = re.sub(r"<title>[^<]*</title>", f"<title>{html.escape(title, quote=False)}</title>", doc, count=1)
        new = sub_meta(new, "name", "description", desc)
        new = sub_meta(new, "property", "og:title", title)
        new = sub_meta(new, "property", "og:description", desc)
        new = sub_meta(new, "name", "twitter:title", title)
        new = sub_meta(new, "name", "twitter:description", desc)
        # Red team 2026-11-01: the visible count chip and the FAQ answer were written once at page creation and
        # never again -- /calendar/2027/february said "1 PDUFA dates" and "currently tracks 1" over three rows,
        # while its title said 3. Every number on the page is now the same number.
        new = re.sub(r'<span class="count">[^<]*</span>',
                     f'<span class="count">{n} PDUFA date{"s" if n != 1 else ""}'
                     + (f' &middot; {parts}' if parts else '') + '</span>', new, count=1)
        new = re.sub(r"currently tracks \d+ FDA PDUFA decisions? with dates? in ([A-Z][a-z]+ \d{4})"
                     r"(?: \(\d+ (?:still pending|with no decision yet|awaiting a decision), \d+ (?:already )?decided(?:, \d+ withdrawn)?\))?",
                     lambda m: (f"currently tracks {n} FDA PDUFA decision{'s' if n != 1 else ''} with "
                                f"date{'s' if n != 1 else ''} in {m.group(1)}{split}"), new)
        # 2026-12-24 (SEO thread): the tracked AI question "upcoming PDUFA dates this month" is answered by the count,
        # which sat in a chip after the intro; the intro now opens with it. Same numbers as the title and the chip.
        lead = (f"{n} FDA PDUFA date{'s' if n != 1 else ''} fall{'' if n != 1 else 's'} in {mname} {year}"
                + (f": {parts}" if parts else "") + ".")
        if "<!--MCNT:B-->" in new:
            new = re.sub(r"<!--MCNT:B-->.*?<!--MCNT:E-->", lambda m: f"<!--MCNT:B-->{lead}<!--MCNT:E--> ", new, count=1,
                         flags=re.S)
        else:
            new = re.sub(r'(<div class="sub">)(PDUFA target dates for [A-Z][a-z]+ \d{4}, each row linked to its primary '
                         r'source\.)', lambda m: f"{m.group(1)}<!--MCNT:B-->{lead}<!--MCNT:E--> {m.group(2)}", new, count=1)
        new = re.sub(r"<!--MCNT:E-->  ", "<!--MCNT:E--> ", new)
        if new != doc:
            changed += 1
            if not a.dry_run:
                io.open(p, "w", encoding="utf-8").write(new)
            print(f"  /calendar/{year}/{month}: {title}")
    print(f"calendar month titles: {changed} page(s) written" + (" [dry run]" if a.dry_run else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
