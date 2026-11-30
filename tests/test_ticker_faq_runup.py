# -*- coding: utf-8 -*-
"""test_ticker_faq_runup.py -- a hub's run-up FAQ never denies the run-up table above it.

Red team 2026-11-30: 87 ticker hubs showed a table of their own measured study decisions
(n=1 or 2, too few for a median), while the FAQ just below said "We have no measured history
for KPTI itself". build_ticker_faq.study_rows now reads that table. This guard fails when:

  1. a hub with a study table still answers "no measured history", or
  2. its FAQ does not give, row by row and in order, each decision's date, the study's outcome,
     the eve figure against "closed ... baseline" and the peak figure against "highest close", or
  3. no hub at all has a short study table (the layout changed and this guard went blind).

Its self-check plants a one-row table, a two-row table, a row that does not parse and a count
that disagrees with the rows, and fails if study_rows answers any of them wrongly.
"""
import glob, html, os, re, sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from build_ticker_faq import OUTCOME, move, pretty, short_table, study_rows  # noqa: E402

SITE = os.path.join(HERE, "pdufa_site_src")
FAQ = re.compile(r"<!--TICKERFAQ:BEGIN-->(.*?)<!--TICKERFAQ:END-->", re.S)


def row(day, out, eve, peak):
    return (f'<tr><td class="lit">{day}</td><td>{out}</td><td><b>{eve}</b></td>'
            f'<td><b>{peak}</b></td></tr>')


def plant(n, rows):
    return (f"<!--STOCKRUNUP:BEGIN--><div>XYZ's FDA decisions in the run-up study (n={n})</div><table><tbody>"
            + "".join(rows) + "</tbody></table><div>With only 1 decision on record, "
            "no median is shown.</div><!--STOCKRUNUP:END-->")


def clause(c):
    """The pattern one table row must match in the FAQ: its own date, outcome and both figures,
    each in its own place, so a swapped eve and peak or a "+4.2%" found inside "+14.2%" fails."""
    return re.compile(re.escape(pretty(c[0], "day")) + r" decision, recorded in the study as "
                      + re.escape(OUTCOME[c[1]]) + r", the stock closed "
                      + re.escape(move(c[2])) + r" its T-120 baseline on the last trading day "
                      r"before it, and its highest close in that window was "
                      + re.escape(move(c[3])) + r" the baseline")


def cells(body):
    return [[html.unescape(re.sub(r"<[^>]+>", "", x)).strip()
             for x in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)]
            for r in re.findall(r"<tr>(.*?)</tr>", body, re.S)]


def self_check():
    bad = []
    one = study_rows(plant(1, [row("2023-11-10", "APPROVAL", "+4.2%", "+28.6%")]), "XYZ")
    if not (one or "").startswith("XYZ has 1 FDA decision") or \
            not clause(["2023-11-10", "APPROVAL", "+4.2%", "+28.6%"]).search(one):
        bad.append(f"one-row table read wrongly: {one!r}")
    two = study_rows(plant(2, [row("2020-12-18", "CRL", "-15.6%", "+0.0%"),
                               row("2020-06-22", "APPROVAL", "-1.3%", "+44.0%")]), "XYZ")
    if "2 FDA decisions" not in (two or "") or "15.6% below" not in two or "level with" not in two \
            or not clause(["2020-06-22", "APPROVAL", "-1.3%", "+44.0%"]).search(two):
        bad.append(f"two-row table read wrongly: {two!r}")
    if study_rows(plant(1, [row("2023-11-10", "PENDING", "+4.2%", "+28.6%")]), "XYZ") is not None:
        bad.append("a row with an unknown outcome was read, not refused")
    if study_rows(plant(2, [row("2023-11-10", "APPROVAL", "+4.2%", "+28.6%")]), "XYZ") is not None:
        bad.append("a count that disagrees with the rows was read, not refused")
    if study_rows(plant(3, [row("2023-11-10", "APPROVAL", "+4.2%", "+28.6%")] * 3), "XYZ") != "":
        bad.append("a table of 3, which shows a median, was read as too short for one")
    outside = "<div>no median is shown</div>" + plant(1, [row("2023-11-10", "APPROVAL", "+4.2%",
                                                              "+28.6%")]).replace("no median", "a median")
    if study_rows("<!--STOCKRUNUP:BEGIN-->x<!--STOCKRUNUP:END-->" + outside, "XYZ") != "":
        bad.append("a 'no median' phrase outside the run-up block was taken as the table's")
    if study_rows("<div>nothing here</div>", "XYZ") != "":
        bad.append("a page with no study table produced an answer")
    return bad


def held_pages():
    """Pages quarantine_leads.py apply restores to their last commit while a lead is held (as in
    tests/test_event_page_currency.py). A held hub is frozen as last published, FAQ included, until its lead is
    resolved, when it is rebuilt and checked again. Run 646 (2026-11-30) was blocked by /ticker/INSM, held for
    pdufa_insm_2027-01-28 and restored from a commit that predates this guard's FAQ fix."""
    try:
        import json
        import quarantine_leads as Q
        st = json.load(open(Q.STATE, encoding="utf-8")) if os.path.exists(Q.STATE) else {}
        ids = {l.get("row_id") for l in st.get("leads") or [] if l.get("row_id")}
        if not ids:
            return set()
        src = open(Q.DATASET, encoding="utf-8", errors="replace").read()
        rows = {r.get("id"): r for r in json.loads(src[src.index("["):src.rindex("]") + 1].replace("\x00", ""))}
        out = set()
        for rid in ids:
            for hp in Q.held_paths(rows.get(rid) or {}, rid[5:] if rid.startswith("drug:") else None):
                out.add(os.path.normcase(os.path.abspath(hp)))
        return out
    except Exception as ex:  # noqa: BLE001
        print(f"  note: could not read held leads ({ex.__class__.__name__}); checking every page")
        return set()


def main():
    bad = self_check()
    seen = 0
    held = held_pages()
    for p in sorted(glob.glob(os.path.join(SITE, "**", "index.html"), recursive=True)):
        if os.path.normcase(os.path.abspath(p)) in held:
            # skip only a FAQ the quarantine actually put back (identical to the last commit's); a held hub built
            # fresh, as in a local run, is still checked
            import quarantine_leads as Q
            head = Q._git_show(p) or ""
            cur_f = FAQ.search(open(p, encoding="utf-8", errors="replace").read())
            head_f = FAQ.search(head)
            if cur_f and head_f and cur_f.group(1) == head_f.group(1):
                print(f"  skip (held by the quarantine, FAQ as last committed): /{os.path.relpath(p, SITE)}")
                continue
        doc = open(p, encoding="utf-8", errors="replace").read()
        t, f = short_table(doc), FAQ.search(doc)
        if not t or not f:
            continue
        seen += 1
        rel = os.path.relpath(p, SITE)
        faq = html.unescape(f.group(1))
        if "We have no measured history" in faq:
            bad.append(f"/{rel}: FAQ says no measured history above a table of "
                       f"{t[0]} study decision(s) -- run build_ticker_faq.py")
            continue
        pos = 0
        for c in cells(t[1]):
            if len(c) != 4 or c[1] not in OUTCOME:
                bad.append(f"/{rel}: study table row {c} does not parse")
                break
            hit = clause(c).search(faq, pos)
            if not hit:
                bad.append(f"/{rel}: FAQ does not state the {c[0]} row as the table shows it")
                break
            pos = hit.end()
    if not seen:
        bad.append("no hub has a short run-up study table: the layout changed, this guard is blind")
    for b in bad:
        print("FAIL", b)
    print(f"ticker FAQ run-up: {seen} hub(s) with a short study table checked, {len(bad)} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
