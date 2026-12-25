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


def _stop(q):
    """The full stop after a quoted sentence, unless the quote already ends with its own."""
    return "" if str(q).rstrip().endswith((".", "!", "?")) else "."


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", str(s or "").lower()).strip("-")


def _adcom_box(d):
    """2026-12-25 (OMW, Biohaven): an advisory committee meeting the FDA has noticed in the Federal Register for this
    application, in the notice's own words (`adcom_agenda_quote`, `adcom_source_quote`), boxed apart from the sponsor's
    words because it is the FDA's notice, not the company's. Only while the meeting is still ahead (Eastern date)."""
    url = str(d.get("adcom_source_url") or "")
    agenda = str(d.get("adcom_agenda_quote") or "").strip()
    when = str(d.get("adcom_source_quote") or "").strip()
    day = str(d.get("adcom_date") or "")
    try:
        from zoneinfo import ZoneInfo
        import datetime as _dt
        today = _dt.datetime.now(ZoneInfo("America/New_York")).date().isoformat()
    except Exception:
        today = ""
    if not (url.startswith("https://www.federalregister.gov/") and agenda and when and day >= today):
        return ""
    return (f'<div style="background:#0c1d38;border:1px solid #1e3a63;border-radius:12px;padding:13px 15px;margin:12px 0">'
            f'<b style="color:#e3ba5e">FDA advisory committee meeting</b><div style="color:#9db3d4;font-size:13.5px;'
            f'margin-top:6px;line-height:1.65">The FDA&#x27;s Federal Register notice: &ldquo;{_html.escape(agenda)}&rdquo;'
            f'{_stop(agenda)} &ldquo;{_html.escape(when)}&rdquo;{_stop(when)} An advisory committee gives advice; the FDA '
            f'is not bound by it. <a href="{_html.escape(url)}" rel="nofollow" style="color:#9ec5ff">Federal Register '
            f'notice</a>.</div></div>')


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
            # 2026-12-24 (OMW, Organogenesis): `sponsor_caveat_2_lead` replaces "the FDA" when the second fragment is
            # the company's own statement, not its report of the FDA's ("It also said: ...").
            # 2026-12-24 (upkeep red team): no second full stop after a quote that already ends with one
            # ('remediation.". It also said').
            + (f'{_stop(caveat)} It also said{_html.escape(str(d.get("sponsor_caveat_2_lead", " the FDA")))} '
               f'&ldquo;{_html.escape(str(d.get("sponsor_caveat_2")).strip())}&rdquo;'
               f'{_stop(str(d.get("sponsor_caveat_2")))}'
               if str(d.get("sponsor_caveat_2") or "").strip() else "")
            # 2026-12-24 (OMW, Compass COMP360): a third verbatim fragment of the same release, the company's own
            # statement ("It also said: ..."), when the release states a third fact about the review.
            + (f' It also said{_html.escape(str(d.get("sponsor_caveat_3_lead", ":")))} '
               f'&ldquo;{_html.escape(str(d.get("sponsor_caveat_3")).strip())}&rdquo;'
               f'{_stop(str(d.get("sponsor_caveat_3")))}'
               if str(d.get("sponsor_caveat_3") or "").strip() else "")
            + (f' <a href="{_html.escape(url)}" rel="nofollow" style="color:#9ec5ff">'
               f'{_html.escape(label)}</a>.' if url.startswith("http") else "")
            + "</div></div>" + _adcom_box(d) + E)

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
    print(f"sponsor caveat drug pages: {drug_pages(rows)} page(s) updated")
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


def date_caveat(r):
    """The few words a list of next dates may carry for a row whose sponsor said something about that DATE
    (2026-12-24, COGT: "Cogent expects this date to be extended, per its release of December 7, 2026"), or "".

    Tied to the date it is about: only while the row's own date is the one the sponsor's statement names (Cogent's
    release names December 30, 2026). If the row moves to a new date, the note goes, until a statement about the new
    date is recorded. Tied to nothing else on the page (no sparkline, no price data)."""
    d = (r or {}).get("_d") or {}
    cal = str(d.get("sponsor_caveat_cal") or "").strip()
    # 2026-12-24 (ORGO): the date may be named in the second fragment ("... expected to be extended from April 24, 2027")
    full = str(d.get("sponsor_caveat") or "") + " " + str(d.get("sponsor_caveat_2") or "")
    day = str((r or {}).get("d") or "")
    if not cal or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day) or not re.search(r"\bextend", cal, re.I):
        return ""
    y, mo, dd = day.split("-")
    if f"{MONTHS[int(mo) - 1]} {int(dd)}, {y}" not in full:
        return ""
    who = str(r.get("company") or r.get("t") or "").split()[0]
    when = str(d.get("sponsor_caveat_date") or "")
    rel = ""
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", when):
        ry, rm, rd = when.split("-")
        # name the source by its kind: a 10-Q is not a release (2026-12-24, ORGO)
        km = re.search(r"\b(10-Q|10-K|8-K|6-K|20-F)\b", str(d.get("sponsor_caveat_source") or ""))
        kind = km.group(1) if km else "release"
        rel = f", per its {kind} of {MONTHS[int(rm) - 1]} {int(rd)}, {ry}"
    return f"{who} expects this date to be extended{rel}"


_HOME_OLD = re.compile(r'<span class="scav"><!--SCAV:[^>]*--><span[^>]*>[^<]*</span></span>')


def _mid_end(doc, start):
    """Index of the </span> that closes the first <span class="mid"> at or after start (the card's middle column)."""
    i = doc.find('<span class="mid">', start)
    if i < 0:
        return -1
    depth, j = 0, i
    for m in re.finditer(r"<span\b|</span>", doc[i:]):
        depth += 1 if m.group(0) == "<span" else -1
        if depth == 0:
            return i + m.start()
    return -1


def tag_home(rows, tags):
    """2026-12-24 (OMW sweep of open rows): the homepage led its "Next FDA decisions" board with COGT, December 30,
    2026, without Cogent's own word (release of December 7, 2026) that it expects the date to be extended; /calendar
    and the event page carried it. The board row gets the same tag as the calendar row, as the last line of the card's
    middle column (after the application-type line, whatever else the card holds, sparkline or not), and only while
    the row is on the date the statement is about (date_caveat). The "What are the next FDA PDUFA dates?" answer is
    written by sync_home_event_schema.py, which runs later and carries the same note. The date itself is not changed."""
    p = os.path.join(SITE, "index.html")
    if not os.path.exists(p):
        return 0
    doc = io.open(p, encoding="utf-8", errors="replace").read()
    out = _HOME_OLD.sub("", doc)
    byurl = {str(r.get("url") or ""): r for r in rows}
    for url, (rid, txt) in tags.items():
        if not date_caveat(byurl.get(url)):
            continue
        k = out.find(f'<a class="row" href="{url}"')
        if k < 0:
            continue
        e = _mid_end(out, k)
        a_end = out.find("</a>", k)
        if e < 0 or (a_end >= 0 and e > a_end):
            continue
        out = (out[:e] + f'<span class="scav">{CB}{_html.escape(rid)}{CE}<span style="display:block;margin-top:2px;'
               f'color:#f0c86a;font-size:11.5px">{_html.escape(txt)}</span></span>' + out[e:])
    if out != doc:
        io.open(p, "w", encoding="utf-8").write(out)
        return 1
    return 0


MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]



DB, DE = "<!--DCAVEAT:BEGIN:{}-->", "<!--DCAVEAT:END:{}-->"


def _block(r):
    """The same quote box as the event page's, for one row (without its markers)."""
    d = r.get("_d") or {}
    caveat = str(d.get("sponsor_caveat") or "").strip()
    company = str(r.get("company") or "the sponsor").strip()
    url = str(d.get("sponsor_caveat_url") or d.get("source_url_2") or d.get("source_url") or r.get("url") or "")
    label = str(d.get("sponsor_caveat_source") or d.get("source") or "the company's release")
    c2 = str(d.get("sponsor_caveat_2") or "").strip()
    c3 = str(d.get("sponsor_caveat_3") or "").strip()
    return ('<div style="background:#0c1d38;border:1px solid #1e3a63;border-radius:12px;padding:13px 15px;margin:12px 0">'
            '<b style="color:#e3ba5e">What the sponsor said about the review</b><div style="color:#9db3d4;'
            f'font-size:13.5px;margin-top:6px;line-height:1.65">{_html.escape(company)}, in its own words: '
            f'&ldquo;{_html.escape(caveat)}&rdquo;'
            + (f'{_stop(caveat)} It also said{_html.escape(str(d.get("sponsor_caveat_2_lead", " the FDA")))} '
               f'&ldquo;{_html.escape(c2)}&rdquo;{_stop(c2)}' if c2 else "")
            + (f' It also said{_html.escape(str(d.get("sponsor_caveat_3_lead", ":")))} &ldquo;{_html.escape(c3)}&rdquo;'
               f'{_stop(c3)}' if c3 else "")
            + (f' <a href="{_html.escape(url)}" rel="nofollow" style="color:#9ec5ff">{_html.escape(label)}</a>.'
               if url.startswith("http") else "")
            + "</div></div>" + _adcom_box(d))


def drug_pages(rows):
    """2026-12-24 (upkeep red team, ORGO): /drug/amnuvx carried none of Organogenesis's words while /ticker/ORGO and
    the event page did. Every drug page that lists an upcoming row with a sponsor statement gets the same quote box,
    under the page's opening paragraph (which states the date), and, where the statement is about that date
    (date_caveat), the FAQ's "PDUFA date is <day>." answer carries the short note. Decided rows are left to their
    event pages. Marker-bounded per row and idempotent; build_drug_pages.py runs before this step in CI."""
    import glob
    drug = sorted(glob.glob(os.path.join(SITE, "drug", "*", "index.html")))
    n = 0
    for r in rows:
        d = r.get("_d") or {}
        own = str(r.get("url") or "")
        if (not str(d.get("sponsor_caveat") or "").strip() or r.get("type") != "PDUFA"
                or str(r.get("st") or "") == "Decided" or not own.startswith("/pdufa/")):
            continue
        b, e = DB.format(r.get("id")), DE.format(r.get("id"))
        block = b + _block(r) + e
        note = date_caveat(r)
        for p in drug:
            doc = io.open(p, encoding="utf-8", errors="replace").read()
            if f'href="{own}"' not in doc:
                continue
            base = (doc.split(b, 1)[0] + doc.split(e, 1)[1]) if (b in doc and e in doc) else doc
            i = base.find("<!--FRESH:END-->")
            j = base.find("</p>", i) if i >= 0 else -1
            if j < 0:
                h = base.find("</h1>")
                if h < 0:
                    continue
                at = h + len("</h1>")
            else:
                at = j + len("</p>")
            new = base[:at] + block + base[at:]
            if note:
                y, mo, dd = str(r.get("d")).split("-")
                day = f"{MONTHS[int(mo) - 1][:3]} {int(dd)}, {y}"
                sent = note[0].upper() + note[1:] + "."
                new = re.sub(re.escape(f"PDUFA date is {day}.") + r"(?! " + re.escape(sent) + ")",
                             f"PDUFA date is {day}. {sent}", new)
            if new != doc:
                io.open(p, "w", encoding="utf-8").write(new)
                n += 1
                print(f"  caveat rendered on {os.path.relpath(p, SITE)}")
    return n

if __name__ == "__main__":
    sys.exit(main())
