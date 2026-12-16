# -*- coding: utf-8 -*-
"""CI guard: the /crl meta description names the newest Complete Response Letter in the FDA's release.

2026-12-16 (OMW item 7): Bing showed /crl 1.4K times in three months for 12 clicks (0.88%), much of it for month
queries such as "fda complete response letter october 2026". build_crl_hub.newest_crl_desc now says the letters are
filed by year and, since 2024, by month, and names the newest released CRL. This checks the RENDER against the
corpus FILE: the count equals the title's, the named letter is the newest record openFDA types COMPLETE RESPONSE,
its date is that letter's date, and the description fits the 158-character limit and says nothing beyond that.
"""
import datetime as dt
import html
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, "pdufa_site_src")
sys.path.insert(0, HERE)
from capture_crl_corpus import newest_corpus  # noqa: E402
CORPUS = newest_corpus() or os.path.join(HERE, "CRL_corpus_openFDA_2026-08-29.json")


def _newest_cr():
    raw = json.load(io.open(CORPUS, encoding="utf-8"))
    recs = raw if isinstance(raw, list) else raw.get("records") or raw.get("results")
    best = None
    for r in recs:
        m = re.match(r"(\d{2})/(\d{2})/(\d{4})", str(r.get("letter_date") or ""))
        if not m or not str(r.get("file_name") or "").lower().endswith(".pdf"):
            continue
        if str(r.get("letter_type") or "") != "COMPLETE RESPONSE":
            continue
        d = dt.date(int(m.group(3)), int(m.group(1)), int(m.group(2)))
        if best is None or d > best[0]:
            best = (d, str(r.get("company_name") or "").strip())
    return best


def test_crl_hub_description_names_newest_released_crl():
    p = os.path.join(SITE, "crl", "index.html")
    if not (os.path.exists(p) and os.path.exists(CORPUS)):
        return
    doc = io.open(p, encoding="utf-8", errors="replace").read()
    desc = html.unescape(re.search(r'<meta name="description" content="([^"]*)"', doc).group(1))
    og = html.unescape(re.search(r'<meta property="og:description" content="([^"]*)"', doc).group(1))
    title_n = re.search(r"<title>FDA Complete Response Letter Database: (\d+) Released CRLs", doc).group(1)
    assert len(desc) <= 158, desc
    assert og == desc, (og, desc)
    assert desc.startswith(f"FDA complete response letter database: {title_n} FDA-released CRLs (openFDA)"), desc
    # month pages run from January 2024; the snippet must not claim month filing for the whole corpus
    assert "since 2024 by month" in desc, desc
    assert os.path.exists(os.path.join(SITE, "crl", "2024", "january", "index.html"))
    m = re.search(r"Newest(?:: (?P<co>.+?),)?(?: letter dated)? (?P<mon>[A-Z][a-z]{2}) (?P<d>\d{1,2}), (?P<y>\d{4})\.$", desc)
    if not m:
        return          # fallback sentence with no newest letter is allowed
    newest = _newest_cr()
    assert newest, "corpus has no Complete Response Letter"
    d, co = newest
    assert (m.group("mon"), int(m.group("d")), int(m.group("y"))) == (d.strftime("%b"), d.day, d.year), (desc, d)
    if m.group("co"):
        assert co.startswith(m.group("co")), (m.group("co"), co)
