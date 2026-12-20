# -*- coding: utf-8 -*-
"""build_news_sitemap.py -- a news sitemap of decision pages first published in the last two days (Eastern).

2026-12-20 (David: "Can you do Bing pubhub"). Bing PubHub, the old way to apply to Bing News, is retired; Bing News
now finds publishers on its own and reads the usual signals: NewsArticle structured data with true dates, an article
image, fresh sitemaps and IndexNow. pdufa.bio already had the NewsArticle block on every indexable decision page
(inject_decision_article_schema.py), og:image on indexable pages and IndexNow on every rebuild
(ping_search_engines.py). This adds the missing piece: /sitemap-news.xml in the news-sitemap format (Google's
schema, which Bing also reads), listing only decision pages whose datePublished is today or yesterday, Eastern
(RULE 1), with the page's own headline. It is listed in sitemap_index.xml while it holds a URL, and robots.txt
names it. An empty file is valid and is written on quiet days. Facts only; titles are the pages' own.

    python build_news_sitemap.py [--dry-run]
"""
import datetime as dt
import glob
import html
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402

BASE = "https://www.pdufa.bio"
OUT = os.path.join(SITE, "sitemap-news.xml")
INDEX = os.path.join(SITE, "sitemap_index.xml")
ROBOTS = os.path.join(SITE, "robots.txt")
LD = re.compile(r'<script type="application/ld\+json" id="ld-article">(.*?)</script>', re.S)
DRY = "--dry-run" in sys.argv
X = lambda s: html.escape(str(s), quote=False)


def entries(today):
    lo = (today - dt.timedelta(days=1)).isoformat()
    out = []
    for p in sorted(glob.glob(os.path.join(SITE, "fda-decision", "*", "index.html"))):
        doc = io.open(p, encoding="utf-8", errors="replace").read()
        if re.search(r'<meta name="robots" content="noindex', doc):
            continue
        m = LD.search(doc)
        if not m:
            continue
        try:
            art = json.loads(m.group(1).replace("<\\/", "</"))
        except ValueError:
            continue
        pub = str(art.get("datePublished") or "")[:10]
        # a held page's committed copy (quarantine_leads.py) can predate the article image; news surfaces want one
        if not (lo <= pub <= today.isoformat()) or not art.get("headline") or not art.get("image"):
            continue
        loc = art.get("mainEntityOfPage") or f"{BASE}/fda-decision/{os.path.basename(os.path.dirname(p))}"
        out.append((pub, loc, art["headline"]))
    return sorted(out, reverse=True)


def main():
    today = eastern_today()
    rows = entries(today)
    body = "".join(f"<url><loc>{X(loc)}</loc><news:news><news:publication><news:name>pdufa.bio</news:name>"
                   f"<news:language>en</news:language></news:publication>"
                   f"<news:publication_date>{pub}</news:publication_date><news:title>{X(t)}</news:title>"
                   f"</news:news></url>" for pub, loc, t in rows)
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
           'xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">' + body + "</urlset>\n")
    idx = io.open(INDEX, encoding="utf-8").read()
    idx = re.sub(r"<sitemap><loc>[^<]*/sitemap-news\.xml</loc>.*?</sitemap>", "", idx)
    if rows:
        idx = idx.replace("</sitemapindex>", f"<sitemap><loc>{BASE}/sitemap-news.xml</loc>"
                                             f"<lastmod>{rows[0][0]}</lastmod></sitemap></sitemapindex>")
    rob = io.open(ROBOTS, encoding="utf-8").read()
    line = f"Sitemap: {BASE}/sitemap-news.xml"
    if line not in rob:
        rob = rob.rstrip("\n") + "\n" + line + "\n"
    if not DRY:
        io.open(OUT, "w", encoding="utf-8", newline="\n").write(xml)
        io.open(INDEX, "w", encoding="utf-8", newline="\n").write(idx)
        io.open(ROBOTS, "w", encoding="utf-8", newline="\n").write(rob)
    print(f"news sitemap: {len(rows)} decision page(s) first published {today - dt.timedelta(days=1)} to {today} "
          f"(Eastern){' [dry run]' if DRY else ''}")
    for pub, loc, t in rows:
        print(f"  {pub}  {loc}  {t}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
