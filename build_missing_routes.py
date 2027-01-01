# -*- coding: utf-8 -*-
"""build_missing_routes.py -- the list of pages that exist, for the function that answers an address that does not.

2026-12-31 (David: "optimize for seo, bing, and ai citations index as much as possible"): in the seven days to Dec 31,
about 5,900 requests to www.pdufa.bio got a bare Vercel "404: NOT_FOUND" page with no link on it. Many were AI
assistants and search tools guessing an address for a page we have: /calendar/2026, /advisory-committees,
/calendar/2027-01, /ticker/svra, /fda-decision/gild-2026-12-21, /calendar` with the backtick still on.
vercel.json now sends an address nothing else serves to api/missing.mjs, which redirects it when exactly one page of
ours fits (api/_missing.mjs holds the rules) and otherwise answers a real 404 page with links.

This writes api/_routes.json: every page path in the built site. Left out: pages marked noindex, pages a vercel.json
redirect takes away, and private trees (leading underscore). Run after the last page writer; idempotent.
Guard: tests/test_missing_addresses.py.

    python build_missing_routes.py [--check]
"""
import io
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
OUT = os.path.join(SITE, "api", "_routes.json")
NOINDEX = re.compile(r'<meta[^>]+name=["\']robots["\'][^>]+content=["\'][^"\']*noindex', re.I)


def literal_redirects():
    cfg = json.load(io.open(os.path.join(SITE, "vercel.json"), encoding="utf-8"))
    return {r["source"].rstrip("/") or "/" for r in cfg.get("redirects") or []
            if not r.get("has") and not re.search(r"[:*(]", r["source"])}


def routes():
    gone, out = literal_redirects(), []
    for root, dirs, files in os.walk(SITE):
        dirs[:] = sorted(d for d in dirs if not d.startswith(("_", ".")) and not (root == SITE and d in ("api", "lib", "fonts")))
        if "index.html" not in files:
            continue
        rel = os.path.relpath(root, SITE).replace(os.sep, "/")
        path = "/" if rel == "." else "/" + rel
        if path in gone:
            continue
        with io.open(os.path.join(root, "index.html"), encoding="utf-8", errors="replace") as f:
            head = f.read(20000).split("</head>", 1)[0]
        if not NOINDEX.search(head):
            out.append(path)
    return sorted(out)


def body():
    return json.dumps(routes(), ensure_ascii=False, indent=0) + "\n"


def main():
    new = body()
    old = io.open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
    if "--check" in sys.argv:
        print("current" if new == old else "STALE: run python build_missing_routes.py")
        return 0 if new == old else 1
    if new != old:
        io.open(OUT, "w", encoding="utf-8", newline="\n").write(new)
    print(f"missing-address routes: {new.count(chr(10)) - 2} pages{'' if new != old else ' (unchanged)'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
