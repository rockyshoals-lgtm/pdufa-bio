# -*- coding: utf-8 -*-
"""inject_copy_markdown.py -- a "Copy as Markdown" button on every open PDUFA event page (2026-12-06).

Analysts, writers and answer engines quote these pages. The button copies a short Markdown note built from the same
records as /calendar/upcoming-pdufa.csv (build_upcoming_csv.records), so the two can never disagree: drug, sponsor and
ticker, the goal day, or the month, quarter or year it is known to (never an invented day) or "Not announced", status, the source of
the date, and the application type and filed indication only where the publish gate holds a source sentence for them,
with that source and the day it was read. It ends with the canonical pdufa.bio URL and "Source: pdufa.bio".

Pages whose event is no longer open lose the block. Without JavaScript the button stays hidden (nothing to press that
does nothing); if the browser refuses the clipboard, the note is shown, selected, for the reader to copy. Idempotent;
marker block <!--MDCOPY:B--> ... <!--MDCOPY:E-->, placed just before "Key facts". The rebuild runs it after the last
event-page writer and again after quarantine. tests/test_copy_markdown.py.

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
       "outline-offset:2px}.mdc-s{font-size:12.5px;color:var(--mut2,#6b7280)}"
       ".mdc-p{white-space:pre-wrap;font-size:12.5px;padding:8px 10px;border:1px solid var(--line,#8a8f98);"
       "border-radius:6px;margin:6px 0 0;max-width:100%;overflow:auto}")

JS = ("(function(){var b=document.querySelector('[data-mdc]'),t=document.getElementById('mdc-src'),"
      "s=document.querySelector('.mdc-s'),p=document.querySelector('.mdc-p');if(!b||!t)return;b.hidden=false;"
      "function say(m){if(!s)return;s.textContent='';setTimeout(function(){s.textContent=m;},50);}"
      "function no(){say('Copy blocked by the browser; the text is shown below to select');"
      "if(p){p.textContent=t.textContent;p.hidden=false;p.focus();var r=document.createRange();r.selectNodeContents(p);"
      "var g=window.getSelection();g.removeAllRanges();g.addRange(r);}}"
      "b.addEventListener('click',function(){var v=t.textContent;function ok(){say('Copied');}"
      "if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(v).then(ok,no);}"
      "else{var a=document.createElement('textarea');a.value=v;a.setAttribute('readonly','');a.style.position="
      "'fixed';a.style.opacity='0';document.body.appendChild(a);a.select();var c=false;try{c=document.execCommand('copy');}"
      "catch(e){}document.body.removeChild(a);c?ok():no();}});})();")


def md(s):
    """Plain text made safe for Markdown: no stray emphasis, links or HTML (< and > become entities)."""
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    s = re.sub(r"([\\`*_\[\]#|])", r"\\\1", s)
    return s.replace("<", "&lt;").replace(">", "&gt;")


def human_day(d):
    y, m, dd = d.split("-")
    return f"{MONTHS[int(m) - 1]} {int(dd)}, {y}"


def markdown(x):
    drug, tk, co = md(x["drug"]), md(x["ticker"]), md(x["company"])
    if x["date"]:
        when, head = human_day(x["date"]), "FDA PDUFA goal date " + human_day(x["date"])
    elif x["date_precision"] == "not_announced":
        when, head = "Not announced", "FDA PDUFA goal date not announced"
    else:
        when = f"{md(x['window'])} (known to the {x['date_precision']} only, no day)"
        head = "FDA PDUFA goal date in " + md(x["window"])
    glab = "PDUFA goal date"
    if x.get("_expected_by"):
        # 2027-01-02 (OMW): the company said only that it expects an FDA decision by this day (goal_wording.py)
        head = md(x["_expected_by"])
        glab = "FDA decision expected by (company's words, not a stated PDUFA goal date)"
    lines = [f"**{drug} ({tk}): {head}**", "", f"- Sponsor: {co} ({tk})", f"- {glab}: {when}",
             f"- Status: {md(x['status'])}"]
    if x["date_source_url"]:
        what = "the review status" if x["date_precision"] == "not_announced" else "the date"
        lines.append(f"- Source for {what}: <{x['date_source_url']}>")
    if x["application_type"]:
        lines.append(f"- Application type: {md(x['application_type'])}")
    if x["filed_for"]:
        lines.append(f"- Filed for: {md(x['filed_for'])}")
    if x["label_source_url"] and x["label_source_url"] != x["date_source_url"]:
        lines.append(f"- Source for the application type and use: <{x['label_source_url']}>")
    if x["labels_checked_at"]:
        lines.append(f"- Application type and use last read from their source: {md(x['labels_checked_at'])}")
    lines += ["", f"Source: pdufa.bio, <{x['pdufa_bio_page']}>. Facts only, not investment advice."]
    return "\n".join(lines) + "\n"


def block(x):
    # textContent of a <script type="text/plain"> is read verbatim, so nothing in it may close or comment the script.
    # md() turns every "<" in the text into &lt;; the only "<" left open autolinks, whose URLs https() vetted.
    body = markdown(x)
    if re.search(r"</|<!", body):
        return ""
    return (f'{B}<style>{CSS}</style><div class="mdc"><button type="button" class="mdc-b" data-mdc hidden>'
            f'Copy as Markdown</button><span class="mdc-s" role="status" aria-live="polite"></span></div>'
            f'<pre class="mdc-p" tabindex="-1" hidden></pre>'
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
            # 2026-12-09: before the Add to calendar block when a page has one (build_pdufa_ics.py puts it after this
            # one), so the two scripts never swap the blocks back and forth on each run
            for anchor, after in (("<!--ICS:B-->", False), ("<h2>Key facts</h2>", False), ("<!--SRC:END-->", True)):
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
