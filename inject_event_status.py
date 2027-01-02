# -*- coding: utf-8 -*-
"""inject_event_status.py -- the PDUFA date and the FDA approval status, in plain words, by drug name (2027-01-01).

Why: Bing's AI Performance report (3 months to 2026-12-30) has AI answers citing this site for 94% of "asundexian
pdufa date" but 15% of "asundexian fda approval"; 59% and 17% for cemdisiran; 43% and 14% for anito-cel. The open
event pages name the ticker in the heading and the question ("When is the VRTX PDUFA date?"), give the day as
2027-02-28, and never say where the approval stands.

On each open /pdufa page with a goal date (day, month, quarter or year) still ahead, one marked block under the
heading states, from the dataset row alone: the drug, the goal date, what was filed, by whom, for what, and, only for a
supplement (sNDA, sBLA) to an approved product, that the product is approved and pdufa.bio has no FDA decision on record
in THE REVIEW NOW OPEN (the label fields build_upcoming_csv.py already publishes
with their source quotes). It never says a drug is unapproved (many rows are supplements or new forms of approved
products), nor that the application has had no decision (a resubmission follows a Complete Response Letter).

No "as of" date, so the page's text changes only when its row does. A page whose row is decided, withdrawn, past its
goal date or without a stated date loses the block (those pages carry their own statements). Idempotent.
Guard: tests/test_event_status.py.

    python inject_event_status.py [--dry-run]
"""
import datetime as dt
import glob
import html
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_upcoming_csv as U  # noqa: E402
import inject_goal_date_facts as G  # noqa: E402

SITE = G.SITE
B, E = "<!--EVST:B-->", "<!--EVST:E-->"
STRIP = re.compile(re.escape(B) + ".*?" + re.escape(E), re.S)
SUB = re.compile(r'<div class="sub">FDA decision (?:\(PDUFA\) target|expected by) <b>.*?</div>', re.S)
TYPES = ("NDA", "BLA", "sNDA", "sBLA")


def drug_label(name):
    """The row's drug without its trial or indication note: 'Enspryng (satralizumab) - MOGAD (METEOROID)' ->
    'Enspryng (satralizumab)'."""
    n = re.split(r"\s+-\s+", str(name or "").strip(), maxsplit=1)[0].strip()
    n = re.sub(r"\s*\((?:s?NDAs?|s?BLAs?)\)$", "", n).strip()
    return n[:1].upper() + n[1:] if re.fullmatch(r"[a-z]+", n) else n


def when(x):
    return G.long_day(dt.date.fromisoformat(x["date"])) if x["date_precision"] == "day" else x["window"]


def lines(x):
    """(heading, [(label, sentence), ...]) for one upcoming record, or None when the row cannot support the block."""
    if x["status"] != "Upcoming" or x["application_type"] not in TYPES or not x["filed_for"] or not x["company"]:
        return None
    w = when(x)
    drug = drug_label(x["drug"])
    if not w or not drug:
        return None
    eb = x.get("_expected_by")
    if eb:
        # 2027-01-02 (OMW, red team on #1110): the company said only that it expects a decision by this day.
        goal = (f"{w}. {eb.split(', per ')[-1]} says the FDA is expected to decide by this day; it has not called it a "
                f"PDUFA goal date. The FDA can act before or after it.")
    elif x["date_precision"] == "day":
        goal = f"{w}. This is the FDA's goal date to decide on the application; the FDA can act before or after it."
    elif x.get("_window_note"):
        goal = f"{w}. {x['_window_note']}"
    else:
        goal = f"{w}. The company has given this window, not a day."
    dlabel, dhead = ("FDA decision expected by", "FDA decision date") if eb else ("PDUFA date", "PDUFA date")
    at = x["application_type"]
    sup = at.startswith("s")
    co, ff = x["company"].rstrip("."), x["filed_for"].rstrip(".")
    if not sup:
        # Red team 2027-01-01: for an original NDA or BLA the open review says nothing about whether the drug is
        # approved. About 20 of the 50 such rows name a drug or product the FDA has already approved in another form,
        # use or combination (dasiglucagon as Zegalogue, cannabidiol as Epidiolex, pitolisant as Wakix, relacorilant
        # as Lifyorli, the Verastem co-pack itself), and "no FDA decision on record" under "approval status" read as
        # "not approved". So these rows state the date and the application only, with no approval-status line.
        return f"{drug}: {dhead} and application", [
            (dlabel, goal),
            ("Application", f"{at}. Company: {co}. Filed for: {ff}."),
        ]
    return f"{drug}: {dhead} and FDA approval status", [
        (dlabel, goal),
        # Second red team 2027-01-01: not "this product", which read as covering the heading's new form or
        # combination ("Yeztugo (lenacapavir) once-weekly oral", "XPOVIO (selinexor) + ruxolitinib").
        ("FDA approval", "pdufa.bio has no FDA decision on record for what this supplement asks for (see Filed for). "
                         "The supplement is to a product the FDA has already approved; that approval covers only what "
                         "the product's current label says, and anything new in Filed for is what this review decides."),
        ("Application", f"{at}, a supplement, which asks the FDA to change the label of a product it has already approved. "
                        f"Company: {co}. Filed for: {ff}."),
    ]


def block(x):
    got = lines(x)
    if not got:
        return ""
    h, ls = got
    e = lambda s: html.escape(s, quote=False)  # noqa: E731
    return (f'{B}<h2>{e(h)}</h2><p class="evst" style="margin:0 0 14px;font-size:14.5px;line-height:1.7">'
            + "<br>".join(f"<b>{e(k)}:</b> {e(v)}" for k, v in ls) + f"</p>{E}")


def want(today=None):
    return {f: block(x) for f, (x, _) in G.open_rows(today or U.eastern_today()).items()}


def main(dry=False):
    w = want()
    placed = changed = 0
    for f in sorted(glob.glob(os.path.join(SITE, "pdufa", "*", "index.html"))):
        doc = io.open(f, encoding="utf-8", errors="replace").read()
        if B not in doc and not w.get(f):
            continue
        new = STRIP.sub("", doc)
        m = SUB.search(new) if w.get(f) else None
        if m:
            new = new[:m.end()] + w[f] + new[m.end():]
            placed += 1
        if new != doc:
            changed += 1
            if not dry:
                io.open(f, "w", encoding="utf-8", newline="").write(new)
    print(f"Event status: {placed} open event page(s) state the goal date by drug name (and the approval status on supplements); "
          f"{changed} file(s) changed" + (" (dry run)" if dry else ""))
    return placed


if __name__ == "__main__":
    main("--dry-run" in sys.argv)
