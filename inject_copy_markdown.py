# -*- coding: utf-8 -*-
"""inject_copy_markdown.py -- a "Copy as Markdown" button on every open PDUFA event page (2026-12-06).

Analysts, writers and answer engines quote these pages. The button copies a short Markdown note that carries only what
the page and /calendar/upcoming-pdufa.csv already state for the event (build_upcoming_csv.records is the one source of
both, so the two can never disagree): drug, sponsor and ticker, the goal day or the stated window (never an invented
day), status, application type and filed indication where the publish gate holds a source sentence for them, the
primary source, the canonical pdufa.bio URL, the date the row was last checked, and "Source: pdufa.bio".

Pages whose event is no longer open lose the block. Without JavaScript the button stays hidden (nothing to press that
does nothing). Idempotent; marker block <!--MDCOPY:B--> ... <!--MDCOPY:E-->, placed just before "Key facts".
tests/test_copy_markdown.py.

    python inject_copy_markdown.py [--dry-run]
"""
import glob
import html
import io
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
sys.path.insert(0, HERE)
import build_upcoming_csv as U  # noqa: E402

B, E = "<!--MDCOPY:B-->", "<!--MDCOPY:E-->"
STRIP = re.compile(re.escape(B) + ".*?" + re.escape(E), re.S)
MONTHS = U.MONTHS

CSS = (".mdc{margin:10px 0 4px;display:flex;gap:10px;align-items:center;flex-wrap:wrap}"
       ".mdc-b{font:inherit;font-size:13px;padding:5px 11px;border:1px solid var(--line,#8a8f98);border-radius:6px;"
       "background:transparent;color:inherit;cursor:pointer}.mdc-b:focus-visible{outline:2px solid currentColor;"
       "outline-offset:2px}.mdc-s{font-size:12.5px;color:var(--mut2,#6b7280)}")

JS = ("(function(){var b=document.querySelector('[data-mdc]'),t=document.getElementById('mdc-src'),"
      "s=document.querySelector('.mdc-s');if(!b||!t)return;b.hidden=false;b.addEventListener('click',function(){"
      "var v=t.textContent;function ok(){if(s)s.textContent='Copied';}function no(){if(s)s.textContent="
      "'Copy failed; select the text from your browser instead';}"
      "if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(v).then(ok,no);}"
      "else{var a=document.createElement('textarea');a.value=v;a.setAttribute('readonly','');a.style.position="
      "'fixed';a.style.opacity='0';document.body.appendChild(a);a.select();try{document.execCommand('copy')?ok():no();}"
      "catch(e){no();}document.body.removeChild(a);}});})();")


def md(s):
    """Plain text made safe for Markdown: no stray emphasis, links or HTML."""
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    return re.sub(r"([\\`*_\[\]<>#|])", r"\\\1", s)


def human_day(d):
    y, m, dd = d.split("-")
    return f"{MONTHS[int(m) - 1]} {int(dd)}, {y}"


def markdown(x):
    drug, tk, co = md(x["drug"]), md(x["ticker"]), md(x["company"])
    when = human_day(x["goal_date"]) if x["goal_date"] else md(x["window"])
    lines = [f"**{drug} ({tk}): FDA PDUFA goal date {when}**", ""]
    lines.append(f"- Sponsor: {co} ({tk})")
    if x["goal_date"]:
        lines.append(f"- PDUFA goal date: {human_day(x['goal_date'])}")
    else:
        lines.append(f"- PDUFA goal date: {when} (window only; no exact day in the source)")
    lines.append(f"- Status: {md(x['status'])}")
    if x["application_type"]:
        lines.append(f"- Application type: {md(x['application_type'])}")
    if x["filed_for"]:
        lines.append(f"- Filed for: {md(x['filed_for'])}")
    if re.match(r"^https://[^\s<>]+$", x["source_url"]):
        lines.append(f"- Primary source: <{x['source_url']}>")
    if x["verified_at"]:
        lines.append(f"- Last checked against the source: {md(x['verified_at'][:10])}")
    lines += ["", f"Source: pdufa.bio, <{x['pdufa_bio_page']}>. Facts only, not investment advice."]
    return "\n".join(lines) + "\n"


def block(x):
    # textContent of a <script type="text/plain"> is read verbatim, so nothing in it may close or comment the script.
    # md() escapes every "<" in the text; the only "<" left open the two autolinks, which never hold "</" or "<!".
    body = markdown(x)
    if re.search(r"</|<!", body):
        return ""
    return (f'{B}<style>{CSS}</style><div class="mdc"><button type="button" class="mdc-b" data-mdc hidden>'
            f'Copy as Markdown</button><span class="mdc-s" role="status" aria-live="polite"></span></div>'
            f'<script type="text/plain" id="mdc-src">{body}</script><script>{JS}</script>{E}')


def page_file(url):
    p = url.replace(U.BASE, "")
    if not p.startswith("/pdufa/") or ".." in p:
        return None
    f = os.path.join(SITE, p.strip("/"), "index.html")
    return f if os.path.exists(f) else None


def main(dry=False):
    recs = [x for x in U.records(U.load_rows(), U.eastern_today()) if x["event"] == "PDUFA goal date"]
    want = {}
    for x in recs:
        f = page_file(x["pdufa_bio_page"])
        if f and f not in want:   # one block per page; the first (earliest) open event on it
            want[f] = x
    changed = placed = 0
    for f in sorted(glob.glob(os.path.join(SITE, "pdufa", "*", "index.html"))):
        doc = io.open(f, encoding="utf-8", errors="replace").read()
        if B not in doc and f not in want:
            continue
        base = STRIP.sub("", doc)
        new = base
        blk = block(want[f]) if f in want else ""
        if blk:
            for anchor, after in (("<h2>Key facts</h2>", False), ("<!--SRC:END-->", True)):
                i = base.find(anchor)
                if i >= 0:
                    j = i + len(anchor) if after else i
                    new = base[:j] + blk + base[j:]
                    placed += 1
                    break
        if new != doc:
            changed += 1
            if not dry:
                io.open(f, "w", encoding="utf-8", newline="").write(new)
    print(f"Copy as Markdown: {placed} of {len(want)} open event page(s) carry it; {changed} file(s) changed"
          + (" (dry run)" if dry else ""))
    return placed, len(want)


if __name__ == "__main__":
    main("--dry-run" in sys.argv)
