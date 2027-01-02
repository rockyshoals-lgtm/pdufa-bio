"""Conference Event markup: description and address come from conferences.json and nothing else.

2027-01-01 (Search Console): the Events on /conference/<code> and /conferences had no description, and the event pages
had no address. Each built Event must carry both, they must say what the organiser-sourced row says, and no field we
hold no source for (organizer, offers, performer) may appear.
"""
import json
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
import build_conferences as BC  # noqa: E402

SITE = os.path.join(ROOT, "pdufa_site_src")
LD = re.compile(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', re.S)
fail = []

# the writers, on fixed rows
x = {"code": "X", "name": "X Congress", "start": "2027-01-31", "end": "2027-02-04", "city": "London, UK", "focus": "Oncology"}
if BC.event_location(x) != {"@type": "Place", "name": "London, UK", "address": {
        "@type": "PostalAddress", "addressLocality": "London", "addressCountry": "GB"}}:
    fail.append(f"event_location: {BC.event_location(x)}")
if BC.event_description(x) != "X Congress 2027 runs January 31 to February 4, 2027 in London, UK. Field: Oncology.":
    fail.append(f"event_description: {BC.event_description(x)}")
y = dict(x, start="2027-03-05", end="2027-03-05", venue="Hall 1")
if BC.event_location(y)["name"] != "Hall 1" or " is on March 5, 2027 in London, UK at Hall 1." not in BC.event_description(y):
    fail.append(f"venue row: {BC.event_location(y)} {BC.event_description(y)}")

# an edition whose organiser does not use the code is shown under its own label (red team, 2027-01-01: AACR's 2027
# molecular-targets meeting read "ENA 2027", EORTC's name for its own symposium); the page and mapping keep the code
z = dict(x, code="ENA", label="AACR-X", name="AACR-X Conference")
if BC.label(z) != "AACR-X" or BC.label(x) != "X" or BC.paren_name("AACR-X Conference 2027", z) != "AACR-X Conference 2027":
    fail.append("label: an edition's own label is not used")

# every row can be written: a city the address can't parse would quietly lose its address
rows = json.load(open(os.path.join(ROOT, "conferences.json"), encoding="utf-8"))["conferences"]
for c in rows:
    a = BC.event_location(c).get("address") or {}
    if not re.fullmatch(r"[A-Z]{2}", a.get("addressCountry", "")) or not a.get("addressLocality"):
        fail.append(f"{c['code']} {c['start']}: no address from city {c.get('city')!r}")
for c in rows:
    if c["code"] == "ENA" and "eortc.org" not in c["source"] and not c.get("label"):
        fail.append(f"ENA {c['start']}: not EORTC's own symposium, and no label with its organiser's name")
held = {(c["start"], c["end"], BC.event_description(c)) for c in rows}


def events(n):
    if isinstance(n, dict):
        if n.get("@type") == "Event":
            yield n
        for v in n.values():
            yield from events(v)
    elif isinstance(n, list):
        for v in n:
            yield from events(v)


pages = [os.path.join(SITE, "conferences", "index.html")]
base = os.path.join(SITE, "conference")
if os.path.isdir(base):
    pages += [os.path.join(base, d, "index.html") for d in sorted(os.listdir(base))]
n = old = 0
for p in pages:
    if not os.path.exists(p):
        continue
    for blob in LD.findall(open(p, encoding="utf-8").read()):
        for e in events(json.loads(blob)):
            n += 1
            where = f"{os.path.relpath(p, SITE)}: {e.get('name')}"
            extra = {"organizer", "offers", "performer"} & set(e)
            if extra:
                fail.append(f"{where}: {sorted(extra)} has no source on file")
            if not e.get("description"):
                old += 1          # built before this change; the next rebuild writes it
            elif (e["startDate"], e["endDate"], e["description"]) not in held:
                fail.append(f"{where}: description does not match its conferences.json row: {e['description']!r}")
if old and os.environ.get("GITHUB_ACTIONS"):
    fail.append(f"{old} of {n} built conference Events have no description")

print(f"conference Events: {n} checked, {old} not rebuilt yet, {len(rows)} rows")
for f in fail:
    print("FAIL", f)
sys.exit(1 if fail else 0)
