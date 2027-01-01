# -*- coding: utf-8 -*-
"""CI guard: the "PDUFA date and FDA approval status" block on open /pdufa pages (inject_event_status.py, 2027-01-01).

Fails when:
- an open page with a goal date ahead does not carry exactly the block its dataset row gives today, or carries two;
- a page whose row is decided, withdrawn, past its goal date or without a stated date still carries one;
- a block calls a drug or application unapproved, rejected or never decided. Rows here include supplements to approved
  products and resubmissions after a Complete Response Letter, so it may speak only of the review now open;
- a block's goal day is not its row's day.

    python tests/test_event_status.py
"""
import glob
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import build_upcoming_csv as U  # noqa: E402
import inject_event_status as S  # noqa: E402
import inject_goal_date_facts as G  # noqa: E402

BAD = re.compile(r"\b(not approved|unapproved|never approved|not yet approved|rejected|no FDA decision on this|first decision)\b", re.I)


def rules():
    """The wording rules, on records made up for the test."""
    f = []
    rec = {"status": "Upcoming", "application_type": "NDA", "filed_for": "Essential tremor.", "company": "Example Inc.",
           "drug": "examplamide - essential tremor (NDA)", "date": "2027-02-28", "date_precision": "day", "window": ""}
    h, ls = S.lines(rec)
    t = " ".join(f"{k}: {v}" for k, v in ls)
    if h != "Examplamide: PDUFA date and application":
        f.append(f"heading: {h}")
    if "February 28, 2027" not in t or ".." in t or "already approved" in t or "FDA approval" in t or "decision on record" in t:
        f.append(f"NDA day row: {t}")
    t = " ".join(v for _, v in S.lines(dict(rec, application_type="sBLA", date="", date_precision="quarter", window="Q1 2027"))[1])
    if "The supplement is to a product the FDA has already approved" not in t or "not a day" not in t or "Q1 2027" not in t:
        f.append(f"sBLA window row: {t}")
    for k, v in (("status", "Awaiting decision (goal date passed)"), ("status", "Under review"), ("filed_for", ""),
                 ("application_type", "ANDA"), ("company", "")):
        if S.lines(dict(rec, **{k: v})):
            f.append(f"a row with {k}={v!r} still gets a block")
    return f


def main():
    fails = rules()
    today = U.eastern_today()
    rows = G.open_rows(today)
    want = {f: S.block(x) for f, (x, _) in rows.items()}
    pages = {f: io.open(f, encoding="utf-8", errors="replace").read()
             for f in glob.glob(os.path.join(S.SITE, "pdufa", "*", "index.html"))}
    have = {f: re.findall(re.escape(S.B) + ".*?" + re.escape(S.E), d, re.S) for f, d in pages.items()}
    if not any(have.values()) and not os.environ.get("GITHUB_ACTIONS"):
        print("note: no page carries the block yet (the rebuild writes it); wording rules only")
    else:
        for f in pages:
            name, w = os.path.basename(os.path.dirname(f)), want.get(f) or ""
            if w and not S.SUB.search(pages[f]):
                fails.append(f"/pdufa/{name}: no goal-date line to place the block under")
            elif have[f] != ([w] if w else []):
                fails.append(f"/pdufa/{name}: the block is not what its row gives today ({len(have[f])} found)")
    for f, w in want.items():
        if BAD.search(w):
            fails.append(f"{f}: says more than the open review: {BAD.search(w).group(0)}")
        x = rows[f][0]
        if w and x["date_precision"] == "day" and G.long_day(G.dt.date.fromisoformat(x["date"])) not in w:
            fails.append(f"{f}: the block does not give the row's day")
    # Red team 2027-01-01: a drug page answers "Has X been approved?" from the open review only for a supplement.
    for f in glob.glob(os.path.join(S.SITE, "drug", "*", "index.html")):
        d = io.open(f, encoding="utf-8", errors="replace").read()
        for m in re.finditer(r'been approved by the FDA\?(?:</h3>\s*<p[^>]*>|","acceptedAnswer":\{"@type":"Answer","text":")([^<"]*)', d):
            if "review now open" in m.group(1) and not re.search(r"a supplement \(s(?:NDA|BLA)\)", m.group(1)):
                fails.append(f"/drug/{os.path.basename(os.path.dirname(f))}: answers the approval question from an open "
                             f"review that is not a supplement")
    if fails:
        print(f"FAIL: {len(fails)} event status failure(s):")
        for x in fails[:30]:
            print("   " + x)
        return 1
    print(f"PASS: {sum(1 for w in want.values() if w)} open event page(s) carry the block their row gives them")
    return 0


if __name__ == "__main__":
    sys.exit(main())
