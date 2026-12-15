# -*- coding: utf-8 -*-
"""cite_box.py -- one "Cite this page" box, the same on every data page that offers one (Dec 15 2026, search plan E).

A writer, a journalist or an AI answer that wants to quote one of pdufa.bio's counts needs three things on the page:
a citation line it can copy, the date the data is as of, and the primary source the count was read from. This builds
that box. It states facts only: the page name, the as-of date, the source and the address. No ranking, no rate.

    from cite_box import cite_box
    cite_box("FDA Complete Response Letter database", "/crl", "November 18, 2026 (openFDA release)",
             '<a href="https://open.fda.gov/apis/transparency/completeresponseletters/">openFDA transparency/crl</a>',
             csv_path="/crl/data/crl-letters.csv")
"""
import datetime as dt
import html

BASE = "https://www.pdufa.bio"
MON = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
       "November", "December"]


def long_date(iso):
    """'2026-11-18' -> 'November 18, 2026'; anything else is returned as given."""
    try:
        d = dt.date.fromisoformat(str(iso)[:10])
    except ValueError:
        return str(iso)
    return f"{MON[d.month - 1]} {d.day}, {d.year}"


def cite_box(name, path, as_of, source_html, csv_path=None):
    """The box's HTML. name and as_of are plain text (escaped here); source_html is trusted HTML from the builder."""
    url = BASE + path
    n, a = html.escape(name), html.escape(as_of)
    data = (f' The rows behind it: <a href="{html.escape(csv_path)}">{html.escape(csv_path.rsplit("/", 1)[-1])}</a>, '
            f'free under CC BY 4.0 with credit to pdufa.bio.' if csv_path else "")
    return (f'<div data-cite style="margin:26px 0 8px;padding:12px 15px;border:1px solid #294d80;border-radius:10px;'
            f'background:#0b1626;font-size:13.5px;line-height:1.6;color:#a7bcd9">'
            f'<b style="color:#e3ba5e">Cite this page</b><br>'
            f'<span data-cite-line style="color:#f2f6fc">pdufa.bio, &ldquo;{n}.&rdquo; Data as of {a}. '
            f'<a href="{url}">{url}</a></span><br>'
            f'Primary source: {source_html}. Please credit pdufa.bio and link this page.{data}</div>')
