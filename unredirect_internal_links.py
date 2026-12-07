# -*- coding: utf-8 -*-
"""Internal links go straight to the page that serves, never through a redirect.

WHY (2026-12-06): a walk of every rendered page found 30 pages linking a URL that pdufa_site_src/vercel.json
permanently redirects: 16 pages link /ticker/SLS (308 -> /sls), 13 link /ticker/VKTX (308 -> /vktx), 3 link
/ticker/QNCX (308 -> /ticker/IRLA), and a few drug pages link a retired alias. vercel.json also carried two
redirect chains (/company/sellas-life -> /ticker/SLS -> /sls, /company/viking -> /ticker/VKTX -> /vktx). Each hop
costs a crawler a request and passes a link through a redirect instead of to the page, and Bing's Site Scan flags
both. The page generators each build /ticker/<TK> or /drug/<slug> links on their own, so the repair is one pass
after the last link writer instead of a change in every generator:

  1. every href to a literal redirect source (site-relative or https://www.pdufa.bio absolute) is rewritten to
     the final internal destination, keeping any #fragment or ?query;
  2. every literal redirect in vercel.json whose destination is itself a literal redirect source points at the
     final destination instead (one hop).

Left alone on purpose: /corrections and /changelog, which name retired URLs as history; redirects whose final
destination is off-site; pattern sources (":slug", "(.*)"), which this cannot evaluate. A loop is reported and
left as it is.

    python unredirect_internal_links.py            # rewrite in place
    python unredirect_internal_links.py --check    # report only; exit 1 if anything would change

tests/test_no_links_through_redirects.py runs --check against the built site.
"""
import argparse
import io
import json
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
VJ = os.path.join(SITE, "vercel.json")
PATTERN = re.compile(r"[:*(]")
HISTORY_PAGES = ("corrections", "changelog")   # top-level directories whose links to old URLs are the point
# Anchors only: a <link rel="canonical"> names the page itself and stays as its own guards set it.
HREF = re.compile(r'(<a\b[^>]*?\shref=")((?:https://www\.pdufa\.bio)?)(/[^"#?]*)([^"]*)(")')


def _key(path):
    return path.rstrip("/") or "/"


def redirect_map(cfg):
    """{source: destination} for every literal redirect source."""
    out = {}
    for r in cfg.get("redirects") or []:
        src, dst = str(r.get("source") or ""), str(r.get("destination") or "")
        if src and dst and not PATTERN.search(src):
            out.setdefault(_key(src), dst)
    return out


def final(path, red):
    """The internal URL that `path` ends at after every literal redirect, or None if it leaves the site or loops."""
    seen = []
    cur = path
    while _key(cur.split("#", 1)[0].split("?", 1)[0]) in red:
        k = _key(cur.split("#", 1)[0].split("?", 1)[0])
        if k in seen or len(seen) > 8:
            return None
        seen.append(k)
        cur = red[k]
        if not cur.startswith("/"):
            return None
    return cur if seen else path


def _pages(site):
    for root, dirs, files in os.walk(site):
        rel = os.path.relpath(root, site).replace("\\", "/")
        if rel == ".":
            dirs[:] = [d for d in dirs if d not in HISTORY_PAGES]
        dirs[:] = [d for d in dirs if not d.startswith("_") and not d.startswith(".")]
        for f in files:
            if f.endswith(".html"):
                yield os.path.join(root, f)


def fix_html(doc, red):
    """Return (new_doc, [(old, new), ...])."""
    changes = []

    def sub(m):
        path = m.group(3)
        if _key(path) not in red:
            return m.group(0)
        dst = final(path, red)
        if not dst or _key(dst) == _key(path):
            return m.group(0)
        # A redirect that carries its own fragment or query wins over the link's; otherwise keep the link's.
        tail = "" if ("#" in dst or "?" in dst) else m.group(4)
        changes.append((path, dst))
        return m.group(1) + m.group(2) + dst + tail + m.group(5)

    return HREF.sub(sub, doc), changes


def collapse_chains(cfg, red):
    """Point every literal redirect at its final internal destination. Returns [(source, old, new)]."""
    out = []
    for r in cfg.get("redirects") or []:
        src, dst = str(r.get("source") or ""), str(r.get("destination") or "")
        if not src or PATTERN.search(src) or not dst.startswith("/"):
            continue
        if _key(dst.split("#", 1)[0].split("?", 1)[0]) not in red:
            continue
        fin = final(dst, red)
        if fin and _key(fin) != _key(dst) and _key(fin) != _key(src):
            out.append((src, dst, fin))
            r["destination"] = fin
    return out


def run(site=SITE, check=False):
    vj = os.path.join(site, "vercel.json")
    raw = io.open(vj, encoding="utf-8").read()
    cfg = json.loads(raw)
    red = redirect_map(cfg)
    loops = sorted(k for k in red if red[k].startswith("/") and final(k, red) is None)
    chains = collapse_chains(cfg, red)
    pages = {}
    for p in _pages(site):
        rel = os.path.relpath(p, site).replace("\\", "/")
        route = "/" + (rel[: -len("index.html")] if rel.endswith("index.html") else rel[: -len(".html")])
        if _key(route) in red:
            continue        # a page behind a redirect is never served; leave it exactly as its builder wrote it
        doc = io.open(p, encoding="utf-8", errors="replace").read()
        new, ch = fix_html(doc, red)
        if ch:
            pages[p] = ch
            if not check:
                io.open(p, "w", encoding="utf-8", newline="").write(new)
    if chains and not check:
        out = json.dumps(cfg, indent=1, ensure_ascii=False) + ("\n" if raw.endswith("\n") else "")
        io.open(vj, "w", encoding="utf-8", newline="").write(out)
    return pages, chains, loops


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="report only; exit 1 if anything would change")
    a = ap.parse_args()
    pages, chains, loops = run(check=a.check)
    links = sum(len(v) for v in pages.values())
    verb = "would rewrite" if a.check else "rewrote"
    print(f"internal links through a redirect: {verb} {links} link(s) on {len(pages)} page(s); "
          f"{len(chains)} redirect chain(s) {'found' if a.check else 'collapsed'}")
    for p, ch in sorted(pages.items())[:20]:
        rel = os.path.relpath(p, SITE).replace("\\", "/")
        print(f"  {rel}: " + ", ".join(sorted({f'{o} -> {n}' for o, n in ch})))
    for s, o, n in chains:
        print(f"  vercel.json {s}: {o} -> {n}")
    for k in loops:
        print(f"  ::warning::redirect loop at {k}, left as it is")
    return 1 if a.check and (pages or chains) else 0


if __name__ == "__main__":
    sys.exit(main())
