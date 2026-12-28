# -*- coding: utf-8 -*-
"""build_breadcrumbs.py -- BreadcrumbList on every indexable page, sitewide, daily.

Sitelinks groundwork (owner request 2026-08-11): the sub-links Bing and Google show under a
dominant result are not paid and cannot be requested -- the engines pick them when they are
confident about a site's hierarchy. Breadcrumb structured data is one of the signals they read.
The audit found the LEAF pages carry BreadcrumbList (848 of 1455, via the per-event injectors)
while the HUB tier -- /readouts, /drug, /tickers, /conferences, /adcomm, /screener,
/runup-by-year, /developers, /sls, /learn/* -- mostly does not. Those hubs are precisely the
pages an engine would surface as sitelinks.

The rule: every indexable index.html carries exactly one BreadcrumbList, derived from its URL
path with human section labels, leaf name from the page's own <h1>. Idempotent via the BC:BEGIN
marker; pages that already carry a BreadcrumbList from another builder are left alone (one
breadcrumb per page -- duplicates are schema spam). noindex pages are skipped: structured data
on a page we ask engines not to index is noise.

The homepage gets a WebSite node (site name + url) instead of a breadcrumb -- a one-item trail
is meaningless, but the WebSite node is what lets engines display the site name confidently.

    python build_breadcrumbs.py [--dry-run]
"""
import argparse, html, json, os, re, sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
BASE = "https://www.pdufa.bio"

LABELS = {
    "calendar": "PDUFA Calendar", "decisions": "FDA Decisions", "fda-decision": "FDA Decisions",
    "readouts": "Trial Readouts", "readout": "Trial Readouts", "drug": "Drug Index",
    "tickers": "Stocks", "ticker": "Stocks", "pdufa": "PDUFA Calendar",
    "conferences": "Conferences", "adcomm": "Advisory Committees", "screener": "Screener",
    "research": "Research", "developers": "API", "sls": "SLS Tracker", "learn": "Learn",
    "runup-by-year": "Run-up by Year", "condition": "Conditions", "about": "About",
    "corrections": "Corrections", "methodology": "Methodology", "account": "Account", "verified": "Verification ledger",
    "pricing": "Pricing", "search": "Search", "login": "Sign in", "crl": "Complete Response Letters",
}
# Path segments that map to a real hub page get a link. A segment with no page of its own either
# points at the section's hub (HUB_FOR) or is left out of the trail: Google rejects a BreadcrumbList
# whose non-last ListItem has no "item" URL (Search Console "Missing field 'item'", 2026-12-03).
HUB_FOR = {"pdufa": "calendar"}   # /pdufa/<TICKER> pages are listed on /calendar
try:                              # paths served by a vercel.json rewrite (no cleanUrls on this site)
    REWRITES = {r.get("source") for r in json.load(open(os.path.join(SITE, "vercel.json"),
                                                         encoding="utf-8")).get("rewrites", [])}
except Exception:
    REWRITES = set()


def _h1_text(raw):
    t = html.unescape(re.sub(r"<[^>]+>", " ", raw))
    t = re.sub(r"\s+", " ", t).strip()
    return re.sub(r"\s+([:,.;])", r"\1", t)        # "...CLL/SLL : Oct 2" left by a removed span


def leaf_name(doc, fallback, decision=False):
    m = re.search(r"<h1[^>]*>(.*?)</h1>", doc, re.S)
    if m:
        t = _h1_text(m.group(1))
        if 2 <= len(t) <= 110:
            return t
        # 2026-12-24: a decision page whose h1 runs past 110 characters (ENTYVIO's two pediatric uses) fell back to
        # the slug ("Tak 2026 12 21"). Cut the indication from its span instead ("FDA approval for ..." -> "FDA approval"), keeping drug, outcome and date.
        if decision:
            t = _h1_text(re.sub(r'(<span class="g">)(.*?)( for .*?)?(</span>)', r"\1\2\4", m.group(1), count=1, flags=re.S))
            if 2 <= len(t) <= 110:
                return t
    return fallback


def crumb_for(rel, doc):
    """BreadcrumbList dict for a page at rel path like 'drug/dtx401/index.html'."""
    segs = rel.replace("\\", "/").split("/")[:-1]      # drop index.html
    items = [{"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"}]
    pos = 2
    for i, s in enumerate(segs):
        last = i == len(segs) - 1
        pretty = LABELS.get(s.lower(), re.sub(r"[-_]+", " ", s).strip().title())
        if last:
            pretty = leaf_name(doc, pretty, decision=segs[0] == "fda-decision")
        entry = {"@type": "ListItem", "position": pos, "name": pretty}
        target = "/".join(segs[:i + 1])
        if not last and os.path.exists(os.path.join(SITE, target, "index.html")):
            entry["item"] = f"{BASE}/{target}"
        elif not last and target == "fda-decision":
            entry["item"] = f"{BASE}/decisions"          # the decisions archive is the section's hub
        elif not last and target == "crl/company":
            entry["name"] = "By company"                  # 2026-11-22: /crl/company/<slug> pages hang off /crl/companies
            entry["item"] = f"{BASE}/crl/companies"
        elif not last and target == "crl/phrase":
            entry["name"] = "By term"                     # 2026-11-23: /crl/phrase/<slug> pages hang off /crl/phrases
            entry["item"] = f"{BASE}/crl/phrases"
        elif not last and target == "crl/letter":
            entry["name"] = "Letters"                     # 2026-11-23: /crl/letter/<slug> pages are listed on /crl
            entry["item"] = f"{BASE}/crl"
        elif not last and target in HUB_FOR:
            entry["item"] = f"{BASE}/{HUB_FOR[target]}"
        elif not last and "/" + target in REWRITES:
            entry["item"] = f"{BASE}/{target}"         # e.g. /pricing is served from pricing.html
        elif last:
            entry["item"] = f"{BASE}/{target}"
        if "item" not in entry:
            continue                                     # no page to link: leave the crumb out
        items.append(entry)
        pos += 1
    if len(items) < 2:
        return None
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": items}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    added = kept = skipped_noindex = 0
    for root, _, files in os.walk(SITE):
        if "index.html" not in files:
            continue
        p = os.path.join(root, "index.html")
        rel = os.path.relpath(p, SITE).replace("\\", "/")
        doc = open(p, encoding="utf-8", errors="replace").read()

        if re.search(r'<meta[^>]+name="robots"[^>]+noindex', doc):
            skipped_noindex += 1
            continue

        if rel == "index.html":
            if '"WebSite"' not in doc:
                ws = {"@context": "https://schema.org", "@type": "WebSite",
                      "name": "pdufa.bio", "url": BASE + "/",
                      "alternateName": "PDUFA FDA Calendar"}
                block = ('<!--BC:BEGIN--><script type="application/ld+json">'
                         + json.dumps(ws, separators=(",", ":")) + "</script><!--BC:END-->")
                if not a.dry_run:
                    open(p, "w", encoding="utf-8").write(
                        doc.replace("</head>", block + "</head>", 1))
                added += 1
                print("  WebSite node -> / (homepage)")
            else:
                kept += 1
            continue

        # 2026-12-03: three pages carried piles of EMPTY marker pairs (291 on
        # /pdufa/MRK-ifinatamab-deruxtecan, one more per rebuild). The marker search below took the
        # first, empty pair as "the" block and kept a stale link-less breadcrumb. Drop them first.
        if "<!--BC:BEGIN--><!--BC:END-->" in doc:
            doc = doc.replace("<!--BC:BEGIN--><!--BC:END-->", "")
            if not a.dry_run:
                open(p, "w", encoding="utf-8").write(doc)

        if "BreadcrumbList" in doc:
            # 2026-10-04 red team: 29 decision pages built from the VERA template carried VERA's own
            # BreadcrumbList ("VERA FDA decision : Jul 7, 2026", item /fda-decision/VERA-2026-07-07).
            # A marker block whose last item is not THIS page is replaced, never kept.
            own = f"{BASE}/" + "/".join(rel.split("/")[:-1])
            bm = re.search(r"<!--BC:BEGIN-->.*?<!--BC:END-->", doc, re.S)
            if bm and '"BreadcrumbList"' in bm.group(0):
                items = re.findall(r'"item":"([^"]+)"', bm.group(0))
                names = re.findall(r'"name":"((?:[^"\\]|\\.)*)"', bm.group(0))
                want = crumb_for(rel, doc)
                want_name = want["itemListElement"][-1]["name"] if want else None
                if items and (items[-1] != own or (want_name and names and json.loads('"' + names[-1] + '"') != want_name)
                              or (want and json.dumps(want, separators=(",", ":")) not in bm.group(0))):
                    crumb = crumb_for(rel, doc)
                    if crumb is not None:
                        block = ('<!--BC:BEGIN--><script type="application/ld+json">'
                                 + json.dumps(crumb, separators=(",", ":")) + "</script><!--BC:END-->")
                        if not a.dry_run:
                            open(p, "w", encoding="utf-8").write(doc[:bm.start()] + block + doc[bm.end():])
                        added += 1
                        print(f"  replaced a foreign breadcrumb on /{rel[:-11]} (was {items[-1]})")
                        continue
            kept += 1
            continue
        crumb = crumb_for(rel, doc)
        if crumb is None:
            continue
        block = ('<!--BC:BEGIN--><script type="application/ld+json">'
                 + json.dumps(crumb, separators=(",", ":")) + "</script><!--BC:END-->")
        if not a.dry_run:
            open(p, "w", encoding="utf-8").write(doc.replace("</head>", block + "</head>", 1))
        added += 1

    print(f"breadcrumbs/WebSite added: {added}; already carried one: {kept}; "
          f"noindex skipped: {skipped_noindex}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
