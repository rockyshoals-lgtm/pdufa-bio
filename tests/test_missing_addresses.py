# -*- coding: utf-8 -*-
"""CI guard: an address nothing serves goes to the one page that fits, or to a real 404 with links (2026-12-31).

AI assistants guess our addresses (/calendar/2026, /advisory-committees, /ticker/svra) and got a bare error page.
api/missing.mjs answers them from api/_missing.mjs (rules) and api/_routes.json (build_missing_routes.py). Fails if:

  1. _routes.json is not what the builder writes for the built site, so a redirect could land on a missing page;
  2. a listed guess goes anywhere but the page beside it, or a guess with no single answer is redirected at all;
  3. any redirect target is not a page or file of this site, or an address is sent to itself;
  4. vercel.json loses the last "/(.*)" rewrite to /api/missing, or anything follows it;
  5. the build copies on *.vercel.app stop serving the disallow-all robots file, or www starts to.
"""
import io
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, "pdufa_site_src")
sys.path.insert(0, HERE)
import build_missing_routes as B  # noqa: E402

# guess -> where it must go when that page is in the build (None: a 404 whatever is in the build)
CASES = {
    "/calendar/2027-01": "/calendar/2027/january", "/calendar/january-2027": "/calendar/2027/january",
    "/pdufa-calendar/2027/january": "/calendar/2027/january", "/pdufa/2027/january": "/calendar/2027/january",
    "/calendar/2027/january/readouts": "/readouts/2027/january", "/2027": "/calendar/2027",
    "/calendar%60": "/calendar", "/calendar)": "/calendar", "/pdufa-calendar/": "/calendar",
    "/advisory-committees": "/adcomm", "/adcom": "/adcomm", "/crls": "/crl", "/approvals": "/fda-approvals",
    "/approvals/2026/december": "/fda-approvals/2026/december", "/fda-approvals/2026/12": "/fda-approvals/2026/december",
    "/calendar/2026/may": "/decisions/2026", "/calendar/2024": "/decisions", "/decisions/today": "/fda-decisions-today",
    "/this-week": "/fda-approval-decisions-this-week", "/timing": "/research/fda-decision-timing",
    "/device-decisions.csv": "/devices/decisions/data/device-decisions.csv", "/rss.xml": "/feed/decisions.xml",
    "/ticker/azn": "/ticker/AZN", "/stocks/AZN": "/ticker/AZN", "/azn-pdufa": "/ticker/AZN",
    "/what-is-a-pdufa-date": "/learn/what-is-a-pdufa-date",
    "/fda-decision/gild-2026-12-21": "/fda-decision/GILD-2026-12-21",
    "/fda-decision/ALDX-2026-03-17,ALDX,Aldeyra": "/fda-decision/ALDX-2026-03-17",
    "/pdufa/COGT-bezuclastinib-2026-12-30": "/ticker/COGT",      # two bezuclastinib dates: never pick one
    # red team 2027-01-01: an added indication may be another decision; a bare number can be part of a name;
    # a ticker that is an everyday word is not a guess at that company
    "/pdufa/AZN-enhertu-her2-low": "/ticker/AZN", "/pdufa/AZN-enhertu-pdufa-date": "/pdufa/AZN-enhertu",
    "/drug/keytruda-phase-3": "/drug/keytruda", "/stocks/help": "/ticker/HELP", "/aqst": "/ticker/AQST",
    # no single answer, not ours, or a probe
    "/ticker/ZZZZ": None, "/drug/no-such-drug": None, "/drug/r-chop": None, "/january": None, "/terms": None, "/news": None,
    "/help": None, "/edit": None, "/drug/opus-2": None,
    "/wp-login.php": None, "/.env": None, "/api/v1/decisions": None, "//evil.example": None, "/%2F%2Fevil.example": None,
    "/%E0%A4%A": None, "/crl/letter/bla-761215-2021-12-17": None,
}
JS = """
import { readFileSync } from 'node:fs';
import { resolveMissing, FILES } from %s;
const routes = JSON.parse(readFileSync(%s, 'utf8'));
const asked = JSON.parse(readFileSync(0, 'utf8'));
const out = {};
for (const a of asked) out[a] = resolveMissing(a, routes);
console.log(JSON.stringify({ out, files: FILES }));
"""


def run(asked):
    mod = "file://" + os.path.join(SITE, "api", "_missing.mjs").replace(os.sep, "/")
    src = JS % (json.dumps(mod), json.dumps(os.path.join(SITE, "api", "_routes.json")))
    r = subprocess.run(["node", "--input-type=module", "-e", src], input=json.dumps(asked), capture_output=True,
                       text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout)


def test_routes_are_current():
    have = io.open(B.OUT, encoding="utf-8").read()
    assert have == B.body(), "api/_routes.json is stale: run python build_missing_routes.py after the last page writer"


def test_guesses():
    routes = set(B.routes())
    # every event page asked for with its company written small, and with a stray word, as well as the fixed list
    small = {p.lower(): p for p in routes if p != p.lower()}
    got = run(list(CASES) + list(small))
    out, bad = got["out"], []
    for a, want in CASES.items():
        to = (out[a] or {}).get("to")
        if want is None:
            if to:
                bad.append(f"{a} has no single answer but goes to {to}")
        elif want in routes or want in got["files"]:
            if to != want:
                bad.append(f"{a} goes to {to}, not {want}")
    bad += [f"{a} goes to {out[a]}, not {p}" for a, p in small.items() if (out[a] or {}).get("to") != p]
    for a, hit in out.items():
        if hit and (hit["to"] == a or not (hit["to"] in routes or hit["to"] in got["files"])):
            bad.append(f"{a} goes to {hit['to']}, which is itself or no page of this site")
    for f in got["files"]:
        if not os.path.isfile(os.path.join(SITE, *f.strip("/").split("/"))):
            bad.append(f"{f} is offered but is not in the site")
    assert not bad, "; ".join(bad[:12])


def test_vercel_rules():
    v = json.load(io.open(os.path.join(SITE, "vercel.json"), encoding="utf-8"))
    last = v["rewrites"][-1]
    assert last == {"source": "/(.*)", "destination": "/api/missing"}, f"the last rewrite is {last}"
    assert os.path.isfile(os.path.join(SITE, "api", "missing.mjs"))
    rob = [r for r in v["redirects"] if r["source"] == "/robots.txt"]
    assert len(rob) == 1 and rob[0]["destination"] == "/robots-copies.txt" and rob[0]["permanent"] is False
    assert rob[0]["has"] == [{"type": "host", "value": ".*\\.vercel\\.app"}], "the robots rule must name only *.vercel.app"
    copies = io.open(os.path.join(SITE, "robots-copies.txt"), encoding="utf-8").read()
    assert "\nDisallow: /\n" in copies and "Allow" not in copies
    live = io.open(os.path.join(SITE, "robots.txt"), encoding="utf-8").read()
    assert "\nDisallow: /\n" not in live and "\nAllow: /\n" in live, "www's own robots.txt must let crawlers in"


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
    print("PASS")
