"""2026-12-16 (SEO thread): /crl/{year}/{month} descriptions name each CRL on the page. Every name and ticker or
company in the description must be printed on the page itself (its title or body), every day given must be a day the page prints, and
no name may be cut."""
import datetime as dt
import glob
import html
import os
import re

SITE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pdufa_site_src")
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
ITEM = re.compile(r"(?:: |, )([^,(]+?) \(([^,)]+)(?:, [a-zA-Z ]+ ([A-Z][a-z]{2}) (\d+))?\)")


def _body(s):
    b = s[s.find("<body"):]
    b = re.sub(r"<script.*?</script>|<style.*?</style>", "", b, flags=re.S)
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", b))).lower()


def test_month_descriptions_name_only_what_the_page_shows():
    pages = sorted(glob.glob(os.path.join(SITE, "crl", "20*", "*", "index.html")))
    assert pages
    problems = []
    for p in pages:
        s = open(p, encoding="utf-8").read()
        d = html.unescape(re.search(r'<meta name="description" content="([^"]*)"', s).group(1))
        if len(d) > 160 or "…" in d:
            problems.append((p, "length or cut", d))
        if not d.startswith("FDA complete response letters in "):
            continue
        title = html.unescape(re.search(r"<title>(.*?)</title>", s, re.S).group(1)).lower()
        body, y = _body(s) + " " + title, int(p.split(os.sep + "crl" + os.sep)[1][:4])
        for name, who, mon, day in ITEM.findall(", " + d.split(": ", 1)[1]):
            for x in (name, who):
                if x.lower() not in body:
                    problems.append((p, "not on page", x))
            if mon:
                iso = f"{y}-{MON.index(mon) + 1:02d}-{int(day):02d}"
                if iso not in body and dt.date.fromisoformat(iso).strftime("%B %-d, %Y").lower() not in body:
                    problems.append((p, "day not on page", iso))
    assert not problems, problems[:10]
