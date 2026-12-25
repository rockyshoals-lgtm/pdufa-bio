# -*- coding: utf-8 -*-
"""Fit a page <title> to Bing's 70-character limit without dropping the names that earn the click.

2026-12-07 (SEO thread): 1,579 of 3,505 indexable titles ran past 70 characters, 680 of them under /crl. A builder
lists its title forms richest first (company, drug, ticker, application, date); fit() keeps the first that fits.
Every form must be a fact the page itself shows. short_company() trims only legal-form words ("Inc.", "LLC",
"Company Limited"), never a word of the name itself, so "Sun Pharma Advanced Research Company Limited" reads
"Sun Pharma Advanced Research".

tests/test_crl_title_length.py holds every /crl page to TITLE_LIMIT.
"""
import re

TITLE_LIMIT = 70
BRAND = " | pdufa.bio"

_LEGAL = re.compile(
    r"(?:,?\s+(?:Inc\.?|Incorporated|LLC|L\.L\.C\.?|Ltd\.?|Company Limited|Limited|Co\.,? Ltd\.?|Co\.|Corp\.?|Corporation|"
    r"GmbH|AG|A/S|ApS|AB|SA|S\.A\.?|S\.p\.A\.?|SpA|plc|PLC|B\.V\.?|BV|N\.V\.?|NV|LP|L\.P\.?|Pty|KG|KK|K\.K\.?|"
    r"USA|U\.S\.A\.?|US|\(USA\)|\(US\))\.?)+\s*$")


def short_company(name):
    """Drop trailing legal-form words; keep the name. 'Revance Therapeutics, Inc.' -> 'Revance Therapeutics'."""
    s = re.sub(r"\s+", " ", str(name or "")).strip().rstrip(",")
    s = re.split(r"\s+d/b/a/?\s+", s, flags=re.I)[0]     # "Heritage Pharmaceuticals Inc. d/b/a/ Avet ..." -> legal name
    s = re.split(r",\s+an?\s+(?=[a-z])", s)[0]           # "Actavis LLC, an indirect wholly-owned subsidiary ..." -> "Actavis LLC"
    s = re.sub(r"\s*\((?:formerly|f/k/a|fka)\b[^)]*\)\s*$", "", s, flags=re.I)   # "IRulya Therapeutics Inc. (formerly Quince ...)"
    prev = None
    while prev != s:
        prev = s
        s = _LEGAL.sub("", s).strip().rstrip(",").strip()
        if re.search(r"(?:&|\band)$", s, re.I):   # "Merck & Co., Inc." -> "Merck & Co.", never "Merck &"
            s = re.sub(r",?\s+(?:Inc\.?|Incorporated|LLC|Ltd\.?|Limited|Corp\.?|Corporation|plc|PLC)\.?$", "", prev).strip().rstrip(",")
            break
    return s or str(name or "").strip()


_AP = {"January": "Jan.", "February": "Feb.", "August": "Aug.", "September": "Sept.", "October": "Oct.",
       "November": "Nov.", "December": "Dec."}


def short_date(pretty_date):
    """'September 26, 2017' -> 'Sept. 26, 2017' (AP style: March to July keep their spelling)."""
    s = str(pretty_date or "")
    for m, ab in _AP.items():
        if s.startswith(m + " "):
            return ab + s[len(m):]
    return s


_DANGLING = {"of", "and", "the", "for", "fur", "für", "de", "du", "di", "la", "le", "et", "und", "y", "a", "&"}


def clip_words(s, n):
    """At most n characters, cut at a word boundary (no ellipsis: the page carries the full name)."""
    s = str(s or "").strip()
    if len(s) <= n:
        return s
    cut = s[:n + 1].rsplit(" ", 1)[0].rstrip(" ,;:-(&")
    while " " in cut and cut.rsplit(" ", 1)[1].lower() in _DANGLING:   # never end on "of", "fur", "and"
        cut = cut.rsplit(" ", 1)[0].rstrip(" ,;:-(&")
    # 2026-12-25 (OMW letter-page sample): "3M Health Care (Infection Prevention Division)" was cut to
    # "3M Health Care (Infection": a cut inside a parenthesis drops the whole parenthesis instead.
    if cut.count("(") > cut.count(")"):
        cut = cut[:cut.rindex("(")].rstrip(" ,;:-(&")
    return cut if cut else s[:n]


def fit(forms, limit=TITLE_LIMIT):
    """The first form within the limit; else the shortest one (the guard then names the page)."""
    forms = [f for f in forms if f]
    for f in forms:
        if len(f) <= limit:
            return f
    return min(forms, key=len) if forms else ""
