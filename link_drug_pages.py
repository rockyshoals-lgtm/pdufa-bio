# -*- coding: utf-8 -*-
"""link_drug_pages.py -- every page that lists a drug's PDUFA date or FDA decision links that drug's own page
(SEO thread, 2026-12-23).

Google index read 2026-12-23: of 11 /drug/ pages inspected, only /drug/asundexian was indexed; vanrafia, zenddmya,
kladglo, lorundrostat, orladeyo, namodenoson and abelacimab were "Discovered - currently not indexed" (never crawled),
and all /drug/ pages together drew 1 Google impression in 14 days. In the repo HTML no hub (home, /calendar and its
months, /decisions, /fda-decisions-today, this week, /condition/*, /fda-approvals/drugs) and no /pdufa/ or
/fda-decision/ page linked a single /drug/ page; the drug pages were reachable only from /sitemap, /drug, /readouts
and their alphabetical neighbours. Google reads that as "not important" and leaves them uncrawled.

The match is never guessed. A drug page's own "Catalyst history" (build_drug_pages.py) already lists the /pdufa/ and
/fda-decision/ pages of that drug's catalysts; this reverses that list:

  * an event or decision page that a drug page lists gets one line, "Drug page: <name>", linking it back;
  * any other page whose rows (<a class="row">) link such event or decision pages gets one block naming the drug
    pages of those rows, in row order, leaving out drugs the page already links.

Only indexable drug pages with their own canonical are linked, by the name in their <h1>. One marker-bounded block per
page (<!--DRUGLNK:BEGIN--> ... <!--DRUGLNK:END-->), placed before the related/browse links; rewritten each run, so a
drug page the build removed is never linked. A page with nothing to add loses the block. Idempotent.

Run after every writer of drug, event, decision and hub pages and after retarget_event_links.py (one URL per event),
before unredirect_internal_links.py and the sitemap. Guard: tests/test_drug_pages_linked.py.

    python link_drug_pages.py [--site DIR] [--check]
"""
import argparse
import glob
import html
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
BASE = "https://www.pdufa.bio"
B, E = "<!--DRUGLNK:BEGIN-->", "<!--DRUGLNK:END-->"
BLOCK = re.compile(re.escape(B) + r".*?" + re.escape(E), re.S)
H1 = re.compile(r"<h1[^>]*>(.*?)</h1>", re.S)
CANON = re.compile(r'<link rel="canonical" href="([^"]+)"')
NOINDEX = re.compile(r'<meta[^>]+name="robots"[^>]+content="[^"]*noindex', re.I)
# ends at the next heading or marker-bounded block; inline markers inside a row (<!--PV:B-->, the provenance badge
# added after this step) must not cut it short, or a rebuild's guard reads fewer rows than this step linked
HIST = re.compile(r"<h2>Catalyst history</h2>(.*?)(?=<h2|<!--[A-Z0-9_]+:BEGIN-->|<section|<nav|<div class=\"legal\"|$)",
                  re.S)
# a Catalyst history row of the drug's own FDA catalyst (not a readout or conference row)
EVENT_HREF = re.compile(r'<a class="row" href="(/(?:pdufa|fda-decision)/[^"#?]+)"><span class="t">'
                        r'(?:FDA decision|FDA action|PDUFA|Application withdrawn) ')
ROW_HREF = re.compile(r'<a class="row"[^>]*?href="(/(?:pdufa|fda-decision)/[^"#?]+)"')
DRUG_HREF = re.compile(r'href="/drug/([^"/#?]+)"')
ANCHORS = ("<!--RELATED:BEGIN-->", "<!--SITELINKS:BEGIN-->", '<div class="legal">', "<footer")
SKIP_DIRS = ("drug", "_pdufa_bak8", "_pdufa_xbak", "api", "lib", "fonts", "feed")
COLLAPSE_AT = 12

NOTE = 'class="note pd-dl" style="margin:16px 0 4px;font-size:13px;color:#94a9c9"'
LBL = 'style="color:#cfe0f5"'
STYLE = "<style>.pd-dl a{color:#9ec5ff;text-decoration:none}.pd-dl a:hover{text-decoration:underline}</style>"
# a decided event page names its decision page in the decided banner (link_decision_event_page.py's source)
DECBAN = re.compile(r'<!--DECBAN:BEGIN-->.*?href="(/fda-decision/[^"#?]+)".*?<!--DECBAN:END-->', re.S)


def _read(p):
    return io.open(p, encoding="utf-8", errors="replace").read()


def _write(p, s):
    with io.open(p, "w", encoding="utf-8", newline="") as f:
        f.write(s)


def _text(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def page_path(site, p):
    rel = os.path.relpath(os.path.dirname(p), site).replace(os.sep, "/")
    return "/" if rel == "." else "/" + rel


def drug_map(site):
    """{event or decision path: [(drug slug, name), ...]} from each indexable drug page's Catalyst history."""
    names, owners = {}, {}
    for p in sorted(glob.glob(os.path.join(site, "drug", "*", "index.html"))):
        slug = os.path.basename(os.path.dirname(p))
        doc = _read(p)
        c = CANON.search(doc)
        if not c or c.group(1).rstrip("/") != f"{BASE}/drug/{slug}" or NOINDEX.search(doc[:20000]):
            continue
        h = H1.search(doc)
        m = HIST.search(doc)
        if not h or not m:
            continue
        names[slug] = _text(h.group(1))
        for href in EVENT_HREF.findall(m.group(1)):
            if os.path.exists(os.path.join(site, href.strip("/"), "index.html")):
                owners.setdefault(href, [])
                if slug not in owners[href]:
                    owners[href].append(slug)
    # SAME is filled here, so every caller of block_for (the guard tests too) dedupes the same way main() does
    SAME.clear()
    for href, v in owners.items():
        for s_ in v:
            SAME.setdefault(s_, set()).add(href)
    return {k: [(s, names[s]) for s in v] for k, v in owners.items()}


def _parts(name):
    """('enspryng', 'satralizumab') from "Enspryng (satralizumab-mwge)": the name and its bracketed second name, lower
    case, without a biologic's four-letter suffix."""
    m = re.match(r"\s*([^()]+?)\s*(?:\(([^()]+)\))?\s*$", name)
    norm = lambda x: re.sub(r"-[a-z]{4}$", "", (x or "").strip().lower())  # noqa: E731
    return (norm(m.group(1)), norm(m.group(2))) if m else (norm(name), "")


SAME = {}   # slug -> set of event/decision pages its Catalyst history lists; filled by drug_map()


GENERIC_WORDS = {"hydrochloride", "sodium", "potassium", "calcium", "acetate", "sulfate", "citrate", "phosphate",
                 "mesylate", "maleate", "tartrate", "fumarate", "succinate", "bromide", "chloride", "vaccine",
                 "formerly", "inhalation", "injection", "insulin", "autoleucel", "vedotin", "deruxtecan", "release",
                 "extended", "acting", "subcutaneous", "intravenous", "ophthalmic", "topical", "solution", "tablets",
                 "capsules", "powder", "suspension", "emulsion", "liposomal", "combination", "recombinant"}


def _gen_words(s):
    return {w for w in re.findall(r"[a-z]{6,}", str(s or "").lower()) if w not in GENERIC_WORDS}


def one_per_drug(pairs):
    """2026-12-25 (outside audit, Day 20): a brand page and its generic page ("Enspryng (satralizumab-mwge)" and
    "satralizumab (Enspryng)", "Yeztugo (lenacapavir)" and "lenacapavir") list the same decisions, so the home page
    footer linked three drugs twice and counted 11. Two pages are one drug only when one's name is the other's
    bracketed name (or both share a first name) AND their Catalyst histories list exactly the same pages; then the
    brand page stays. Different products that share an ingredient (Wegovy and Rybelsus, Islatravir/lenacapavir and
    Yeztugo, VYVGART and VYVGART Hytrulo) are not one drug and both stay."""
    out = []
    for s, n in pairs:
        a1, a2 = _parts(n)
        hit = None
        for i, (_s, _n) in enumerate(out):
            b1, b2 = _parts(_n)
            named = a1 == b1 or (a2 and a2 == b1) or (b2 and b2 == a1)
            # 2027-01-01 (Day 26 outside audit, checked against the pages): a code-name page and its brand page for one
            # approval ("Anito-cel (anitocabtagene autoleucel)" / "ZENDDMYA (anitocabtagene autoleucel)", "KLADGLO
            # (meloxicam)" / "MR-107A-02 (fast-acting meloxicam)") share their bracketed generic name, not a first name.
            # They are one drug when their brackets share that generic AND, as above, they list exactly the same pages.
            if not named and a2 and b2:
                # red team: one shared long word was enough ("vedotin", "hydrochloride", "insulin" pair unrelated
                # drugs), so two drugs on one combination-approval page could merge. The shorter bracket's distinctive
                # words must all be in the longer one's, with salt, form and class words left out.
                wa, wb = _gen_words(a2), _gen_words(b2)
                named = a2 == b2 or bool(wa and wb and (wa <= wb or wb <= wa))
            if named and SAME.get(s) is not None and SAME.get(s) == SAME.get(_s):
                hit = i
                break
        if hit is None:
            out.append((s, n))
            continue
        # 2027-01-01: on a tie, a brand name wins over a code name with digits ("Welgemda" over "BBP-418")
        rank = lambda nm: (nm[:1].isupper(), "(" in nm, not re.search(r"\d", _parts(nm)[0]))  # noqa: E731
        if rank(n) > rank(out[hit][1]):
            out[hit] = (s, n)
    return out


def block_for(path, doc, owners):
    """The block's HTML for one page (stripped of any old block), or '' when there is nothing to add."""
    have = set(DRUG_HREF.findall(doc))
    mine = owners.get(path)
    if not mine and path.startswith("/pdufa/"):
        m = DECBAN.search(doc)
        mine = owners.get(m.group(1)) if m else None
    own = one_per_drug([d for d in (mine or []) if d[0] not in have])
    if own:
        links = " &middot; ".join(f'<a href="/drug/{s}">{html.escape(n)}</a>' for s, n in own)
        word = "Drug page" if len(own) == 1 else "Drug pages"
        return f"{B}{STYLE}<p {NOTE}><b {LBL}>{word}:</b> {links}.</p>{E}"
    seen, out = set(have), []
    for href in ROW_HREF.findall(doc):
        for s, n in owners.get(href, []):
            if s not in seen:
                seen.add(s)
                out.append((s, n))
    out = one_per_drug(out)
    if not out:
        return ""
    links = " &middot; ".join(f'<a href="/drug/{s}">{html.escape(n)}</a>' for s, n in out)
    if len(out) == 1:
        return f"{B}{STYLE}<p {NOTE}><b {LBL}>Drug page for the drug listed here:</b> {links}.</p>{E}"
    head = f"Drug pages for the {len(out)} drugs listed here"
    if len(out) < COLLAPSE_AT:
        return f"{B}{STYLE}<p {NOTE}><b {LBL}>{head}:</b> {links}.</p>{E}"
    return (f'{B}{STYLE}<details {NOTE}><summary style="cursor:pointer;color:#cfe0f5;font-weight:700">{head}</summary>'
            f'<p style="margin:6px 0 0;line-height:1.9">{links}.</p></details>{E}')


def place(doc, blk):
    doc = BLOCK.sub("", doc)
    if not blk:
        return doc
    for a in ANCHORS:
        i = doc.find(a)
        if i >= 0:
            return doc[:i] + blk + doc[i:]
    i = doc.rfind("</body>")
    return doc[:i] + blk + doc[i:] if i >= 0 else doc


def pages(site):
    for p in glob.glob(os.path.join(site, "**", "index.html"), recursive=True):
        rel = os.path.relpath(p, site).replace(os.sep, "/")
        if rel.split("/")[0] in SKIP_DIRS and rel != "index.html":
            continue
        yield p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", default=SITE)
    ap.add_argument("--check", action="store_true", help="report what would change; write nothing")
    a = ap.parse_args()
    owners = drug_map(a.site)
    linked = {s for v in owners.values() for s, _ in v}
    changed = with_block = 0
    for p in sorted(pages(a.site)):
        doc = _read(p)
        noidx = bool(NOINDEX.search(doc[:20000]))
        if noidx and B not in doc:
            continue
        blk = "" if noidx else block_for(page_path(a.site, p), BLOCK.sub("", doc), owners)
        new = place(doc, blk)
        with_block += B in new
        if new != doc:
            changed += 1
            if not a.check:
                _write(p, new)
    print(f"link_drug_pages: {len(owners)} event/decision pages map to {len(linked)} drug pages; "
          f"{with_block} pages carry the block; {changed} {'would change' if a.check else 'changed'}")


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass
    main()
