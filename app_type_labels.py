# -*- coding: utf-8 -*-
"""Application-type pill and filed-indication line for open PDUFA rows (2026-12-06, Gemini plan, David's go-ahead).

Shown only from fields the publish gate (tests/test_pdufa_publish_gate.py) checks against a primary source:
  _d.app_type + _d.app_type_quote          -> the pill (NDA / BLA / sNDA / sBLA)
  _d.filed_indication + _d.indication_quote -> "filed for ..."
A row missing a field (an acked gap in _publish_gate_ack.json) shows nothing for that field rather than a guess.

Used by build_home_board.py (homepage cards) and mark_calendar_app_types.py (calendar rows).
"""
import html as _html
import re

TYPE_NAMES = {
    "NDA": "New Drug Application",
    "BLA": "Biologics License Application",
    "sNDA": "supplemental New Drug Application",
    "sBLA": "supplemental Biologics License Application",
}

CSS = ('<style id="apt-css">.apl{display:block;font-size:11.5px;line-height:1.4;color:var(--mut2,#94a9c9);'
       'margin-top:2px;overflow:hidden;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2}'
       '.apl .apl-t{display:inline-block;font-family:\'IBM Plex Mono\',ui-monospace,SFMono-Regular,Menlo,monospace;'
       'font-size:10.5px;font-weight:700;line-height:1.35;color:var(--ink,#eef4fc);border:1px solid var(--line,#294d80);'
       'border-radius:5px;padding:0 4px;margin-right:1px;vertical-align:1px;text-decoration:none}'
       '.aplg{margin:10px 2px 0;font-size:11.5px;line-height:1.5;color:var(--mut2,#94a9c9)}'
       '.apl-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}</style>')

LEGEND_TYPES = ("NDA / BLA: an original application, usually for a product not yet approved, sometimes for a new form "
                "or use of an approved one. sNDA / sBLA: a supplement to an approved application, such as a new use or "
                "age group. \u201cFiled for\u201d is our short label for the use the sponsor\u2019s filing or release "
                "names; the sentence itself is on the event page\u2019s source.")
LEGEND_COHORT = ("Cohort: the median decision-day stock move, up or down, for the company\u2019s market-cap tier in our "
                 "run-up study. It is history, not a forecast.")


def esc(s):
    return _html.escape(str(s or ""), quote=True)


def fields(d):
    """(app_type or None, filed_indication or None), each only when its source quote is stored too."""
    d = d or {}
    at = d.get("app_type") if d.get("app_type") in TYPE_NAMES and str(d.get("app_type_quote") or "").strip() else None
    fi = str(d.get("filed_indication") or "").strip()
    fi = fi if fi and str(d.get("indication_quote") or "").strip() else None
    return at, fi


def line(d, tag="span"):
    """The pill and filed-indication line, or "" when the row has neither."""
    at, fi = fields(d)
    if not at and not fi:
        return ""
    bits = []
    if at:
        # the pill shows the abbreviation; a screen reader hears the full name
        bits.append(f'<abbr class="apl-t" title="{esc(TYPE_NAMES[at])}" aria-hidden="true">{esc(at)}</abbr>'
                    f'<span class="apl-sr">{esc(TYPE_NAMES[at])}</span>')
    if fi:
        bits.append(f'filed for <bdi>{esc(fi)}</bdi>')
    elif at:
        bits.append(esc(TYPE_NAMES[at][0].upper() + TYPE_NAMES[at][1:]))
    full = (TYPE_NAMES[at] if at else "") + (", filed for " + fi if fi else "")
    return f'<{tag} class="apl" title="{esc(full)}">{" ".join(bits)}</{tag}>'


def legend(cohort=False):
    txt = LEGEND_TYPES + (" " + LEGEND_COHORT if cohort else "")
    return f'<p class="aplg">{esc(txt)}</p>'


_TOK = re.compile(r"[a-z0-9]{4,}")


def drug_tokens(name):
    return set(_TOK.findall(str(name or "").lower()))


def open_row(rows, tk=None, date=None, url=None, drug=""):
    """The one open PDUFA dataset row behind a card: by url (and day, when given), else by ticker + day + drug."""
    gtok = drug_tokens(drug)
    hits = []
    for r in rows:
        if r.get("type") != "PDUFA" or str(r.get("st") or "").strip().lower() not in ("upcoming", "under review", "awaiting"):
            continue
        rd = str(r.get("d") or "")[:10]
        if url is not None:
            if str(r.get("url") or "") != url or (date and rd != date):
                continue
        else:
            if r.get("t") != tk or rd != date or (gtok and not gtok & drug_tokens(r.get("name"))):
                continue
        hits.append(r)
    return hits[0] if len(hits) == 1 else None
