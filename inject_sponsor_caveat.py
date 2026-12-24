# -*- coding: utf-8 -*-
"""Render the sponsor's own caveat, verbatim, on the event page that will rank for it.

Audit 2026-09-06 ORDER 2 residual: Scholar Rock's August 21 statement -- that Catalent
Indiana is being removed from the apitegromab BLA under FDA guidance and review will
progress solely with the second fill-finish facility -- sat in the dataset's
`_d.sponsor_caveat` and rendered nowhere. The slug page is the one that ranks for
"apitegromab pdufa date"; a reader arriving there deserves what the company itself said
about the review, in the company's words.

House rule, one owner per field: `sponsor_caveat` is written by the ingest scripts and
rendered ONLY here. Marker-bounded (<!--CAVEAT:BEGIN/END-->) and idempotent. The quote
is passed through verbatim -- never paraphrased, never summarised, never given a verb it
did not have.
"""
import html as _html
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
B, E = "<!--CAVEAT:BEGIN-->", "<!--CAVEAT:END-->"


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", str(s or "").lower()).strip("-")


def main():
    src = io.open(os.path.join(SITE, "api", "v1", "dataset.mjs"), encoding="utf-8",
                  errors="replace").read().replace("\x00", "")
    rows = json.loads(src[src.index("["):src.rindex("]") + 1])
    n = 0
    for r in rows:
        d = r.get("_d") or {}
        caveat = str(d.get("sponsor_caveat") or "").strip()
        if not caveat or r.get("type") != "PDUFA":
            continue
        tk = str(r.get("t") or "").upper()
        company = str(r.get("company") or "the sponsor").strip()
        # 2026-12-08 (COGT): a caveat may carry its own source; the row's source is often an older filing
        url = str(d.get("sponsor_caveat_url") or d.get("source_url_2") or d.get("source_url") or r.get("url") or "")
        label = str(d.get("sponsor_caveat_source") or d.get("source") or "the company's release")
        block = (
            f'{B}<div style="background:#0c1d38;border:1px solid #1e3a63;border-radius:12px;'
            f'padding:13px 15px;margin:12px 0"><b style="color:#e3ba5e">What the sponsor '
            f'said about the review</b><div style="color:#9db3d4;font-size:13.5px;'
            f'margin-top:6px;line-height:1.65">{_html.escape(company)}, in its own words: '
            f'&ldquo;{_html.escape(caveat)}&rdquo;'
            # 2026-12-23 (OMW, Compass COMP360): a second verbatim fragment from the same release, introduced as the
            # company's report of what the FDA said, so two statements need not be fused into one quote.
            + (f'. It also said the FDA &ldquo;{_html.escape(str(d.get("sponsor_caveat_2")).strip())}&rdquo;.'
               if str(d.get("sponsor_caveat_2") or "").strip() else "")
            + (f' <a href="{_html.escape(url)}" rel="nofollow" style="color:#9ec5ff">'
               f'{_html.escape(label)}</a>.' if url.startswith("http") else "")
            + "</div></div>" + E)

        # every event page for this application: the bare ticker and the drug slug
        # 2026-12-08 (COGT): when the row names its own event page, use it, not a slug guessed from the drug
        # name -- /pdufa/COGT-bezuclastinib is a different application's decision page (Ekitna, GIST).
        cands = [os.path.join(SITE, "pdufa", tk, "index.html")]
        own = str(r.get("url") or "")
        nm = slugify(re.split(r"\s*[-(]", str(r.get("name") or ""))[0])
        if own.startswith("/pdufa/"):
            cands.append(os.path.join(SITE, own.strip("/"), "index.html"))
        elif nm:
            cands.append(os.path.join(SITE, "pdufa", f"{tk}-{nm}", "index.html"))
        for p in cands:
            if not os.path.isfile(p):
                continue
            doc = io.open(p, encoding="utf-8", errors="replace").read()
            # 2026-12-24 (SEO thread): the quote goes AFTER the page's own date line and its source, so the first
            # thing under the heading answers "<drug> pdufa date". On /pdufa/CMPS-comp360-trd and
            # /pdufa/BHVN-vyglxia-troriluzole-sca the box sat between the heading and "FDA decision (PDUFA) target
            # Jul 4, 2027", so the page's first line was the sponsor's review remark, not the date.
            base = (doc.split(B, 1)[0] + doc.split(E, 1)[1]) if (B in doc and E in doc) else doc
            m_sub = re.search(r'<div class="sub">.*?</div>', base, re.S)
            if "<!--SRC:END-->" in base:
                new = base.replace("<!--SRC:END-->", "<!--SRC:END-->" + block, 1)
            elif m_sub:
                new = base[:m_sub.end()] + block + base[m_sub.end():]
            else:
                # Audit 2026-09-07 item 5 root cause: /pdufa/{TICKER} index pages are
                # regenerated from a bare shell by build_pdufa_ticker_index.py, which in CI
                # ran AFTER this step (wiping the block) and leaves neither anchor above
                # until the freshness stamp runs later still. </h1> is on every page.
                anchor = ('<h2 id="the-story">' if '<h2 id="the-story">' in base
                          else "<!--FRESH:END-->" if "<!--FRESH:END-->" in base
                          else "</h1>" if "</h1>" in base else None)
                if not anchor:
                    continue
                new = (base.replace(anchor, block + anchor, 1)
                       if anchor.startswith("<h2") else base.replace(anchor, anchor + block, 1))
            if new != doc:
                io.open(p, "w", encoding="utf-8").write(new)
                n += 1
                print(f"  caveat rendered on {os.path.relpath(p, SITE)}")
    print(f"sponsor caveats: {n} page(s) updated")
    print(f"sponsor caveat calendar tags: {tag_calendar(rows)} calendar page(s) updated")
    return 0


CB, CE = "<!--SCAV:", "-->"
# \s* not ' ': a calendar label pass can drop the space before the tag, and a remover that missed it doubled the tag
# on /calendar and /calendar/2026/december (2026-12-08 rebuild); every copy goes, then exactly one is written back.
# The tag is its own line (display:block): fix_calendar_row_labels.py rewrites the label text up to the first tag and
# drops the space, which ran the label into the tag ("(SUMMIT)Cogent expects ...").
_CAL_OLD = re.compile(r'\s*<span class="scav"><!--SCAV:[^>]*--><span[^>]*>[^<]*</span></span>')


def tag_calendar(rows):
    """2026-12-08 (COGT): a short calendar-row tag from `_d.sponsor_caveat_cal`, for a sponsor statement that bears on
    the date itself (Cogent: the Dec 30, 2026 goal date is expected to be extended, no new date given). The row's date
    is NOT changed; inject_goal_date_moves.py owns real moves. The row is a link to the event page, which carries the
    quote and the release link (a link cannot nest inside the row's <a>). Same pages and row anchor as the goal-date
    tag; the date in the tag is ISO, not prose (see inject_goal_date_moves.py on Bing printing prose dates). Idempotent:
    every tag is removed first, so a row whose field is cleared loses its tag."""
    import glob
    tags = {}
    for r in rows:
        d = r.get("_d") or {}
        txt = str(d.get("sponsor_caveat_cal") or "").strip()
        url = str(r.get("url") or "")
        if txt and r.get("type") == "PDUFA" and url.startswith("/pdufa/"):
            tags[url] = (str(r.get("id") or ""), txt)
    n = 0
    for cp in ([os.path.join(SITE, "calendar", "index.html")]
               + sorted(glob.glob(os.path.join(SITE, "calendar", "20[0-9][0-9]", "index.html")))
               + sorted(glob.glob(os.path.join(SITE, "calendar", "20[0-9][0-9]", "*", "index.html")))):
        doc = io.open(cp, encoding="utf-8", errors="replace").read()
        out = _CAL_OLD.sub("", doc)
        for url, (rid, txt) in tags.items():
            rx = re.compile(r'(<a class="row" href="' + re.escape(url) + r'"[^>]*>\s*<div class="t">.*?<div class="d">)(.*?)(</div>)', re.S)
            out = rx.sub(lambda m: m.group(1) + m.group(2) + f' <span class="scav">{CB}{_html.escape(rid)}{CE}'
                         f'<span style="display:block;margin-top:2px;color:#f0c86a;font-size:11.5px">{_html.escape(txt)}</span></span>' + m.group(3),
                         out, count=1)
        if out != doc:
            io.open(cp, "w", encoding="utf-8").write(out)
            n += 1
    n += tag_home(rows, tags)
    return n


def short_caveat(txt):
    """The clause of a calendar tag that is about the date ("Cogent expects this PDUFA date to be extended (release
    2026-12-07)"), for places with room for one clause."""
    parts = [x.strip() for x in txt.split(";") if x.strip()]
    for x in reversed(parts):
        if re.search(r"\b(?:date|extend|delay|move)", x, re.I):
            return x
    return parts[-1] if parts else txt


def prose_note(clause):
    """'Cogent expects this PDUFA date to be extended (release 2026-12-07)' -> '... extended, per its release of
    December 7, 2026', so the clause can sit in one pair of parentheses after a date in prose."""
    def human(m):
        y, mo, dd = m.group(1).split("-")
        return f", per its release of {MONTHS[int(mo) - 1]} {int(dd)}, {y}"
    out = re.sub(r"\s*\(release (\d{4}-\d{2}-\d{2})\)", human, clause)
    return out.replace('"', "'").replace("<", "").replace(">", "").replace("(", "").replace(")", "")


_HOME_OLD = re.compile(r'<span class="scav"><!--SCAV:[^>]*--><span[^>]*>[^<]*</span></span>')


def tag_home(rows, tags):
    """2026-12-24 (OMW sweep of open rows): the homepage led its "Next FDA decisions" board and its "What are the next
    FDA PDUFA dates?" answer with COGT, December 30, 2026, without Cogent's own word (release of December 7, 2026)
    that it expects the date to be extended; /calendar and the event page carried it. The board row gets the same tag
    as the calendar row, and the answer names the caveat after the date. The date itself is not changed."""
    p = os.path.join(SITE, "index.html")
    if not os.path.exists(p):
        return 0
    doc = io.open(p, encoding="utf-8", errors="replace").read()
    out = _HOME_OLD.sub("", doc)
    byurl = {str(r.get("url") or ""): r for r in rows}
    for url, (rid, txt) in tags.items():
        # last child of the card's middle column, which closes just before the sparkline: the .dg line must stay followed
        # by its own </span> or the application-type line (tests/test_open_dates_visible.py)
        rx = re.compile(r'(<a class="row" href="' + re.escape(url) + r'"[^>]*>(?:(?!</a>).)*?)(</span><svg class="spk")', re.S)
        out = rx.sub(lambda m: m.group(1) + f'<span class="scav">{CB}{_html.escape(rid)}{CE}'
                     f'<span style="display:block;margin-top:2px;color:#f0c86a;font-size:11.5px">{_html.escape(txt)}</span></span>'
                     + m.group(2), out, count=1)
        r = byurl.get(url) or {}
        d, tk = str(r.get("d") or ""), str(r.get("t") or "").upper()
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) and tk:
            y, mo, dd = d.split("-")
            when = f"{MONTHS[int(mo) - 1]} {int(dd)}, {y}"
            note = prose_note(short_caveat(txt))
            rx = re.compile(r"(" + re.escape(when) + r": [^.<\"]{1,160}? \(" + re.escape(tk) + r"\))((?: \([^()<\"]*\))?)(?=[.,;])")
            out = rx.sub(lambda m: m.group(1) + f" ({note})", out)
    if out != doc:
        io.open(p, "w", encoding="utf-8").write(out)
        return 1
    return 0


MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]


if __name__ == "__main__":
    sys.exit(main())
