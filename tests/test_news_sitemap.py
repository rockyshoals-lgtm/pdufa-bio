# -*- coding: utf-8 -*-
"""The news sitemap lists only indexable decision pages first published in the last two days (Eastern), each with its
NewsArticle headline and an article image (2026-12-20, Bing News readiness; build_news_sitemap.py writes it).

    python tests/test_news_sitemap.py
"""
import datetime as dt
import io
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "pdufa_site_src")
sys.path.insert(0, ROOT)
from site_dates import eastern_today  # noqa: E402

NS = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9", "n": "http://www.google.com/schemas/sitemap-news/0.9"}
path = os.path.join(SITE, "sitemap-news.xml")
if not os.path.exists(path):
    print("FAIL test_news_sitemap: pdufa_site_src/sitemap-news.xml missing (python build_news_sitemap.py)")
    sys.exit(1)
root = ET.parse(path).getroot()
today = eastern_today()
lo = today - dt.timedelta(days=2)     # one day of slack for a run that crosses Eastern midnight
bad = []
for u in root.findall("s:url", NS):
    loc = u.findtext("s:loc", namespaces=NS) or ""
    pub = u.findtext("n:news/n:publication_date", namespaces=NS) or ""
    title = u.findtext("n:news/n:title", namespaces=NS) or ""
    m = re.match(r"https://www\.pdufa\.bio/fda-decision/([A-Z]{1,6}-\d{4}-\d{2}-\d{2})$", loc)
    if not m:
        bad.append(f"{loc}: not a decision page"); continue
    doc = io.open(os.path.join(SITE, "fda-decision", m.group(1), "index.html"), encoding="utf-8").read()
    ld = re.search(r'<script type="application/ld\+json" id="ld-article">(.*?)</script>', doc, re.S)
    art = json.loads(ld.group(1).replace("<\\/", "</")) if ld else {}
    if 'name="robots" content="noindex' in doc:
        bad.append(f"{loc}: noindex page listed")
    if art.get("datePublished") != pub or art.get("headline") != title:
        bad.append(f"{loc}: sitemap {pub!r}/{title!r} != page NewsArticle {art.get('datePublished')!r}/{art.get('headline')!r}")
    if not (lo.isoformat() <= pub <= today.isoformat()):
        bad.append(f"{loc}: published {pub}, older than two days")
    if not art.get("image"):
        bad.append(f"{loc}: NewsArticle has no image")
robots = io.open(os.path.join(SITE, "robots.txt"), encoding="utf-8").read()
if "Sitemap: https://www.pdufa.bio/sitemap-news.xml" not in robots:
    bad.append("robots.txt does not name sitemap-news.xml")
if bad:
    print(f"FAIL test_news_sitemap: {len(bad)} problem(s); fix: python build_news_sitemap.py")
    print("\n".join("  " + b for b in bad))
    sys.exit(1)
print(f"OK test_news_sitemap: {len(root.findall('s:url', NS))} new decision page(s) listed, each matching its NewsArticle")
