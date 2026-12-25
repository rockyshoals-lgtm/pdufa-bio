# -*- coding: utf-8 -*-
"""build_guided_readouts.py -- put the company-guided readouts at the top of /readouts.

/readouts opened by saying every date on it is "an estimated primary-completion window from
ClinicalTrials.gov". That was true when CT.gov was the only source. It is no longer true: 57 rows
are dates the company itself stated in an SEC filing, which is a different and much stronger claim,
and burying them among trial-registry estimates throws away the best data on the page.

This injects a "Company-guided" section above the estimates, between markers so it can be
regenerated without duplicating. Each row shows the program, the company, the precision the company
actually used (a quarter is rendered "Q3 2026", never a fabricated day) and links to the filing.

Run after build_readout_results.py.

    python build_guided_readouts.py [--dry-run]
"""
import argparse, datetime as dt, json, os, re, sys
from held_rows import held as _held, held_label as _held_label  # 2026-12-24

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from readout_links import drug_page, pdufa_page  # noqa: E402
SITE = os.path.join(HERE, "pdufa_site_src")
PAGE = os.path.join(SITE, "readouts", "index.html")
DATASET = os.path.join(SITE, "api", "v1", "dataset.mjs")
BEGIN, END = "<!--GUIDED:BEGIN-->", "<!--GUIDED:END-->"


def esc(s):
    return (str(s or "").replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


_MON_FULL = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
             "November", "December"]


def meeting_window(d, dd):
    """'Dec 6\u20139, 2026' for a same-month guided window whose range the row's own sources state, else None."""
    if dd.get("guided_precision") != "window":
        return None
    wm = re.match(r"^(\d{4}-\d{2}-\d{2})\.\.(\d{4}-\d{2}-\d{2})$", str(dd.get("guided_window") or ""))
    if not wm:
        return None
    try:
        a, b = dt.date.fromisoformat(wm.group(1)), dt.date.fromisoformat(wm.group(2))
    except ValueError:
        return None
    if (a.year, a.month) != (b.year, b.month) or a > b or b.isoformat() != str(d)[:10]:
        return None
    said = " ".join(str(dd.get(k) or "") for k in ("guidance_text", "date_quote", "guided_label", "meeting_dates"))
    mon = rf"(?:{_MON_FULL[a.month - 1]}|{_MON_FULL[a.month - 1][:3]}\.?)"
    pat = (rf"\b{mon}\s+{a.day}(?!\d)" if a == b else rf"\b{mon}\s+{a.day}\s*[\u2013\u2014-]\s*{b.day}(?!\d)")
    if not re.search(pat, said):
        return None
    m3 = a.strftime("%b")
    return f"{m3} {a.day}, {a.year}" if a == b else f"{m3} {a.day}\u2013{b.day}, {a.year}"


def label(d, prec, dd=None):
    """Render the date at the precision the company actually gave. Printing 'Dec 31' for guidance
    that said 'Q4' invents a day and is exactly what the watchlist split exists to prevent.
    2026-11-17 (readout mine): a half-year or looser window is stored at YEAR precision on its last day,
    and this printed that day ("2027-12-31") for 8 live rows. It now prints the company's own words
    (_d.guided_label), else "2H 2027" / "2027" from the stored window; never the placeholder day."""
    dd = dd or {}
    y, m = int(d[:4]), int(d[5:7])
    # 2026-11-29 (OMW): a readout tied to a named meeting is stored as a "window" (the meeting's first..last day)
    # at month precision, so it printed "Dec 2026" though the dataset holds "Dec 6-9". Print the window's days only
    # when (red team 2026-11-29) it is a real calendar range inside one month, ends on the row's own date, and the
    # row's own source words (company quote, label, or the organizer's meeting_dates) state that same range. A window
    # we derived from looser words ("first half of December") keeps the branches below.
    mw = meeting_window(d, dd)
    if mw:
        return mw
    if prec == "quarter":
        return f"Q{(m - 1) // 3 + 1} {y}"
    if prec == "month":
        return dt.date(y, m, 1).strftime("%b %Y")
    if prec == "day":
        return dt.date(y, m, int(d[8:10])).strftime("%b %-d, %Y") if os.name != "nt" else d
    gl = str(dd.get("guided_label") or "").strip()
    if gl:
        return gl[:1].upper() + gl[1:]
    gw = str(dd.get("guided_window") or "")
    hm = re.match(r"^(\d{4})-H([12])$", gw)
    if hm:
        return f"{hm.group(2)}H {hm.group(1)}"
    return str(y)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    src = open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    arr, _ = json.JSONDecoder().raw_decode(src[src.find("["):])
    # Confirmed outcomes: a guided row whose result is in shows "Reported <date>" linking the
    # company release, instead of sitting in the list as if still ahead.
    try:
        _conf = {c.get("id"): c for c in json.load(
            open(os.path.join(HERE, "readout_reported_manual.json"), encoding="utf-8")
        ).get("reported", [])}
    except Exception:
        _conf = {}
    for r in arr:
        c = _conf.get(r.get("id"))
        if c:
            r["_reported"] = c
    today = dt.date.today().isoformat()
    rows = [r for r in arr
            if r.get("type") == "Readout" and r.get("st") == "Guided" and (r.get("d") or "") >= today
            and not _held(r)]   # 2026-12-24 (held_rows.py): a held row is not an upcoming readout
    held_rows = sorted([r for r in arr if r.get("type") == "Readout" and r.get("st") == "Guided" and _held(r)],
                       key=lambda r: (r["_d"]["held"]["date"], r["t"]))
    rows.sort(key=lambda r: (r["d"], r["t"]))
    print(f"company-guided readouts: {len(rows)}")
    if not rows:
        return

    trs = []
    for r in rows:
        d = r["_d"] or {}
        prog = d.get("program") or re.sub(r"\s+readout$", "", r.get("name") or "")
        url = r.get("url") or ""
        srcbit = (f'<a href="{esc(url)}" rel="nofollow">{esc(d.get("guided_form") or "SEC filing")}'
                  f' {esc(d.get("guided_filed") or "")}</a>') if url.startswith("http") else "&mdash;"
        ev = ('<span class="pill" style="background:rgba(240,200,106,.12);color:#f0c86a;'
              'border:1px solid #6b5a2f">event-driven</span>') if d.get("event_driven") else ""
        rep = r.get("_reported")
        date_cell = esc(label(r["d"], r.get("dp"), d))
        if rep:
            oc = str(rep.get("outcome", "")).lower()
            col = "#46d17f" if oc == "positive" else "#ff7a72" if oc == "negative" else "#9db3d4"
            mv = rep.get("day_move_pct")
            mvtxt = (f' {"0.0" if round(mv, 1) == 0 else f"{mv:+.1f}"}% day-of' if mv is not None else "")  # no signed zero (2026-12-25)
            date_cell = (f'<span style="color:{col};font-weight:700">&#10003; Reported '
                         f'{esc(rep.get("reported_date", ""))}</span>'
                         f'<div style="font-size:11px;color:{col}">{esc(oc)}{mvtxt} &middot; '
                         f'<a href="{esc(rep.get("source_url") or "#")}" rel="nofollow" '
                         f'style="color:{col}">company release</a></div>')
        # 2026-11-25 (David: link the readouts): the program links to its drug page and the company cell to the
        # company's PDUFA-history page, each only when that page exists (readout_links.py).
        dpg = drug_page(r)
        ppg = pdufa_page(r.get("t"))
        progc = f'<a href="{esc(dpg)}">{esc(prog)}</a>' if dpg else esc(prog)
        coc = esc((r.get("company") or "")[:38])
        if ppg:
            coc += f'<div style="font-size:11px"><a href="{esc(ppg)}">PDUFA history</a></div>'
        trs.append(
            f'<tr><td class="dt">{date_cell}</td>'
            f'<td class="tk"><a href="/ticker/{esc(r["t"])}">{esc(r["t"])}</a></td>'
            f'<td>{progc} {ev}</td>'
            f'<td class="co">{coc}</td>'
            f'<td class="sr">{srcbit}</td></tr>')

    # 2026-12-24 (held_rows.py): rows whose guided timing a newer company filing put in doubt are listed apart, with the
    # reason, its date and the filing, never in the table of upcoming dates.
    held_block = ""
    if held_rows:
        held_block = ('<div class="mhead" style="color:#f0c86a;margin-top:18px">Held readouts</div>'
                      '<p style="color:#9db3d4;font-size:14px;line-height:1.6">A newer company filing put the timing of '
                      'these readouts in doubt without withdrawing it, so they are not listed as upcoming.</p>'
                      '<div class="card"><table class="gtbl"><tr><th>Held</th><th>Ticker</th><th>Program</th>'
                      '<th>Last guided</th></tr>'
                      + "".join(
                          f'<tr><td class="dt"><a href="{esc(r["_d"]["held"]["url"])}" rel="nofollow">'
                          f'{esc(_held_label(r))}</a></td>'
                          f'<td class="tk"><a href="/ticker/{esc(r["t"])}">{esc(r["t"])}</a></td>'
                          f'<td>{esc((r["_d"] or {}).get("program") or r.get("name") or "")}</td>'
                          f'<td>{esc(label(r["d"], r.get("dp"), r["_d"] or {}))}</td></tr>'
                          for r in held_rows)
                      + '</table></div>')
    block = (
        BEGIN +
        '<style>.gtbl{width:100%;border-collapse:collapse;font-size:13.5px}'
        '.gtbl th{text-align:left;color:#f0c86a;font-size:11px;text-transform:uppercase;'
        'letter-spacing:.4px;padding:8px 8px;border-bottom:1px solid #294d80}'
        '.gtbl td{padding:8px;border-bottom:1px solid #1e3a63;color:#9db3d4;vertical-align:top}'
        '.gtbl td.dt{color:#eef4fc;font-weight:700;white-space:nowrap}'
        '.gtbl td.tk a{color:#6fb6ff;font-weight:700}'
        '.gtbl td.co{color:#7c93b6}.gtbl td.sr{white-space:nowrap;font-size:12px}'
        '.gtbl td.sr a{color:#6fb6ff}.gtbl td a{color:#6fb6ff}'
        '.pill{display:inline-block;font-size:10px;font-weight:700;padding:1px 6px;border-radius:20px}'
        '</style>'
        '<div class="mhead" style="color:#f0c86a;margin-top:22px">Company-guided readouts</div>'
        f'<p style="color:#9db3d4;font-size:14.5px;line-height:1.6">These {len(rows)} dates are not '
        'trial-registry estimates. Each one is timing stated in an SEC filing, a company press release '
        'or presentation, or a medical meeting\'s own program, and each row links to that source so you '
        'can read the sentence it came from. Dates are shown at the precision the company used: a quarter stays a quarter, and '
        'looser guidance such as "second half of 2027" or "mid-2027" is printed in the company\'s own '
        'words, never as a specific day it did not name.</p>'
        '<div class="card"><table class="gtbl">'
        '<tr><th>Guided</th><th>Ticker</th><th>Program</th><th>Company</th><th>Source</th></tr>'
        + "".join(trs) +
        '</table></div>' + held_block + END)

    html = open(PAGE, encoding="utf-8", errors="replace").read()
    if BEGIN in html and END in html:
        html = re.sub(re.escape(BEGIN) + r".*?" + re.escape(END), lambda m: block, html, flags=re.S)
    else:
        # the page uses div.mhead, not <h2>; anchor on the "Recently reported" block
        anchor = (re.search(r'<div id="readout-results">', html)
                  or re.search(r'<div class="mhead"', html))
        if not anchor:
            print("could not find an insertion point"); return
        html = html[:anchor.start()] + block + html[anchor.start():]

    if a.dry_run:
        print("DRY RUN -- not written."); return
    open(PAGE, "w", encoding="utf-8").write(html)
    print(f"injected {len(rows)} guided readout(s) into /readouts")


if __name__ == "__main__":
    main()
