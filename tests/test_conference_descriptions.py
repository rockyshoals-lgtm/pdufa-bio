"""Each /conference page's description says only what the page itself prints (2026-12-16, SEO thread).

The snippet names the meeting's next dated steps from the organiser's own list ("Next: abstracts due Jan 26").
Every step must be a row the page prints under "Key dates", on that day, in words that row supports; a meeting's
name never carries its year twice ("ESMO Congress 2027 2027"); the snippet stays within Bing's cut.
"""
import glob
import html
import os
import re

SITE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pdufa_site_src")
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONF = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
        "November", "December"]
WORDS = {"abstracts due": ("deadline", "close", "due"),
         "abstract submission opens": ("open",),
         "abstract titles posted": ("title",),
         "abstracts released": ("released", "available", "posted"),
         "abstract embargo lifts": ("embargo",)}


def pages():
    return sorted(glob.glob(os.path.join(SITE, "conference", "*", "index.html")))


def desc(doc):
    m = re.search(r'<meta name="description" content="([^"]*)"', doc)
    return html.unescape(m.group(1)) if m else ""


def key_rows(doc):
    m = re.search(r"<h2>Key dates for .*?</h2><div class=\"card\">(.*?)<div class=\"note\"", doc, re.S)
    if not m:
        return []
    rows = re.findall(r'font-weight:700">(.*?)</div><div style="color:#cfe0f5">(.*?)</div>', m.group(1), re.S)
    return [(html.unescape(re.sub(r"<[^>]+>", "", w)), html.unescape(t)) for w, t in rows]


def test_next_steps_are_printed_key_dates():
    checked = 0
    for p in pages():
        doc = open(p, encoding="utf-8", errors="replace").read()
        d = desc(doc)
        m = re.search(r"Next: (.*?)\.(?: |$)", d)
        if not m:
            continue
        year = re.search(r": [A-Z][a-z]{2} \d+(?:-[A-Z]?[a-z]{0,2} ?\d+)?, (\d{4})", d).group(1)
        rows = key_rows(doc)
        assert rows, f"{p}: description names next steps but the page prints no Key dates"
        for step in m.group(1).split("; "):
            sm = re.fullmatch(r"(.+) ([A-Z][a-z]{2}) (\d{1,2})(?:, (\d{4}))?", step)
            assert sm, f"{p}: cannot read step {step!r}"
            lab, mon, day, y = sm.group(1), sm.group(2), int(sm.group(3)), sm.group(4) or year
            full = f"{MONF[MON.index(mon)]} {day}, {y}"
            hit = [t for w, t in rows if w.startswith(full)]
            assert hit, f"{p}: {step!r} -- no Key dates row on {full}"
            ok = [t for t in hit if any(k in t.lower() for k in WORDS[lab]) and not t.lower().startswith("late")]
            assert ok, f"{p}: {step!r} -- no regular (not late-breaking) row on {full} supports the label: {hit}"
            checked += 1
    assert checked >= 15, f"only {checked} steps checked; did the descriptions change shape?"


def test_no_doubled_year_and_length():
    for p in pages():
        doc = open(p, encoding="utf-8", errors="replace").read()
        d = desc(doc)
        assert len(d) <= 160, f"{p}: description {len(d)} chars"
        assert not re.search(r"\b(20\d\d) \1\b", d), f"{p}: doubled year in description: {d}"
        h1 = re.sub(r"<[^>]+>", "", re.search(r"<h1>(.*?)</h1>", doc, re.S).group(1))
        assert not re.search(r"\b(20\d\d)\s*\1\b", h1), f"{p}: doubled year in h1: {h1}"
        t = re.search(r"<title>(.*?)</title>", doc, re.S).group(1)
        assert not re.search(r"\b(20\d\d) \1\b", t), f"{p}: doubled year in title: {t}"
