# -*- coding: utf-8 -*-
"""CI guard: while _conference_size_hold.json says held, no figure of the conference run-up study that rests on
company size is on the site (hold_conference_size_figures.py).

Checked on tag-stripped text of /research/conference-runup (outside its Corrections section, which keeps the dated
history), /research and every /conference/{CODE} page, plus both CSV downloads' headers:
  * a tier with an n or a median next to it ("Nano 108", "nano caps: -7.86% (n=108)", "Small caps: +2.75% before");
  * the "By market-cap tier" / "By company size" headings and the "Point-in-time market-cap mix" table;
  * the FAQ "Which market-cap tier runs up most" (visible or JSON-LD);
  * a cap_tier_pit column in a CSV download;
  * the hero image conference_runup.png (also og:image and the Article JSON-LD image) not being the held image whose
    sha256 _conference_size_hold.json pins, or its alt text naming the tiers.
The study page must also carry the hold note, and must not say sizes are "as of the day of each presentation" (the code
uses the last close before each row's anchor day).

PLANT=1 puts the "By market-cap tier" heading back and must FAIL.

    python tests/test_conference_size_held.py      (fix: python hold_conference_size_figures.py)
"""
import glob
import html
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, "pdufa_site_src")
FLAG = os.path.join(HERE, "_conference_size_hold.json")

PATTERNS = [
    (re.compile(r"(?i)\bBy market-cap tier\b"), "tier table heading"),
    (re.compile(r"\bBy company size \("), "conference 'By company size' block"),
    (re.compile(r"(?i)Point-in-time market-cap mix"), "tier mix table"),
    (re.compile(r"(?i)Which market-cap tier runs up most"), "tier FAQ"),
    (re.compile(r"(?i)\b(?:nano|micro|small|mid|large)[- ]caps?\b:?\s*[+−-]?\d+(?:\.\d+)?%"), "tier with a median"),
    (re.compile(r"(?i)\b(?:Nano|Micro|Small|Mid|Large)\s+\d{2,4}\s+[+−-]\d"), "tier row with n and median"),
    (re.compile(r"(?i)\bpresenters \(n=[\d,]+, point-in-time tiers\)"), "tier tail sentence"),
]


def held():
    try:
        return bool(json.load(io.open(FLAG, encoding="utf-8")).get("held"))
    except (OSError, ValueError):
        return False


def text(h):
    h = re.sub(r"<style.*?</style>", " ", h, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h)))


def main():
    if not held():
        print("conference size figures not held; nothing to check")
        return 0
    bad = []
    study = os.path.join(SITE, "research", "conference-runup", "index.html")
    pages = [study, os.path.join(SITE, "research", "index.html")] + sorted(
        glob.glob(os.path.join(SITE, "conference", "*", "index.html")))
    for p in pages:
        if not os.path.isfile(p):
            continue
        h = io.open(p, encoding="utf-8", errors="replace").read()
        if p == study:
            if os.environ.get("PLANT") == "1":
                h = h.replace("</h1>", "</h1><h2>By market-cap tier</h2>", 1)
            if "data-conf-size-held" not in h:
                bad.append("/research/conference-runup: hold note missing")
            if "as of the day of each presentation" in h:
                bad.append("/research/conference-runup: says 'as of the day of each presentation'")
            h = h.split('<h2 id="corrections">', 1)[0]
        t = text(h)
        rel = "/" + os.path.relpath(os.path.dirname(p), SITE).replace(os.sep, "/")
        for rx, what in PATTERNS:
            m = rx.search(t)
            if m:
                bad.append(f"{rel}: {what}: '{t[max(0, m.start() - 40):m.end() + 40]}'")
    # the hero image (also og:image and the Article JSON-LD image): no builder writes it, so its hash is pinned
    img = json.load(io.open(FLAG, encoding="utf-8")).get("image") or {}
    ip = os.path.join(HERE, img.get("path", "pdufa_site_src/research/conference_runup.png"))
    import hashlib
    if not img.get("sha256") or not os.path.isfile(ip) or hashlib.sha256(open(ip, "rb").read()).hexdigest() != img["sha256"]:
        bad.append("conference_runup.png: not the held image (its by-size panel may be back)")
    sh = io.open(study, encoding="utf-8", errors="replace").read()
    for m in re.finditer(r'<img[^>]*conference_runup\.png[^>]*>', sh):
        if re.search(r"(?i)market-cap tier|by size|nano", m.group(0)):
            bad.append("/research/conference-runup: hero image alt text still names the size tiers")
    for p in glob.glob(os.path.join(SITE, "research", "conference-runup", "*.csv")):
        head = [ln for ln in io.open(p, encoding="utf-8").read().splitlines()[:5] if not ln.startswith("#")]
        if head and "cap_tier_pit" in head[0].split(","):
            bad.append(f"{os.path.basename(p)}: cap_tier_pit column")
    if bad:
        print("FAIL: conference size figures on the site while held:\n  " + "\n  ".join(bad))
        print("  fix: python hold_conference_size_figures.py")
        return 1
    print(f"OK -- no conference by-size figure on {len(pages)} pages and the CSV downloads")
    return 0


if __name__ == "__main__":
    sys.exit(main())
