# -*- coding: utf-8 -*-
"""curate_runup_study.py -- keep the run-up study to real, correctly labelled, once-counted FDA decisions.

Runs after extend_runup_study.py and before runup_study_stats.py, every rebuild. Idempotent.

  1. Labels and outcomes come from the published decision page (runup_study_events.decision_facts), for every
     row that has one. Fixes the extender's first-row-per-ticker labels (2026-11-18: GSK Nov 17 neladalkib was
     "tebipenem"; AZN Apr-May 2026 rows all "Truqap").
     Indications too: the page's Indication line, or for a page without one the primary-sourced entry in
     runup_study_indications.json (FDA letter or label, or the sponsor's release), else blank (2026-11-18: the
     extender had copied the ticker's first row's indication onto ~27 rows: Hympavzi "Dermatomyositis").
  2. A row whose decision page is not a primary-sourced approval or CRL leaves the study: "outcome unverified"
     pages (price-inferred; many are trial readouts, not PDUFA events) and the pages listed in
     runup_study_exclusions.json (cited source re-checked and found not to announce the FDA action).
     A 2020-2024 research row (no page) stays only with an in-study entry and source in
     runup_study_research_sources.json (2026-11-20: 23% of the research set was trial readouts, advisory votes or EUAs
     the old pipeline read as approvals or CRLs; others were misdated, double-counted or priced under the wrong company).
  3. One FDA action, one row: two pages of one ticker whose Drugs@FDA validation names the same application and
     action date are one decision; the page dated on or soonest after the action stays.
  4. One price event, one row. Two rows with the same ticker and the same eve-of-decision close are the same
     price path counted twice (a Sunday and a Monday page for one CRL, or two applications decided the same
     day). If they agree on the outcome the first row is kept; if one is an approval and one a CRL, the move
     answers both and both leave the study, so the approval/CRL split never depends on sort order.

Removed rows are never deleted: they move to runup_study_excluded.csv with the reason and the row they
duplicate, so every change to the study's size can be traced, and extend_runup_study.py does not re-add them.

    python curate_runup_study.py [--dry-run]
"""
import argparse
import csv
import datetime as dt
import os
import sys
from collections import OrderedDict

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from runup_study_events import (EXCLUDED_CSV, decision_facts, eligibility, expected_indication,  # noqa: E402
                                RESEARCH_SOURCES, load_decision_sources, load_exclusions,
                                load_research_sources, load_sourced_indications)

CSVF = os.path.join(HERE, "pdufa_runup_bifrost_v2.csv")


def no_trade_reason(r):
    """A price that did not trade is not a reaction. An over-the-counter foreign share can go weeks without a US trade;
    the feed then repeats the last close. Found 2026-12-31: the Dec 18, 2026 CRLs of HNSBF (no volume) and CAMRF (one
    close repeated for weeks) were in the study with a 0.0% decision-day move; ZLDPF Mar 22, 2021 (no volume) too."""
    def num(k):
        try:
            return float(r.get(k))
        except (TypeError, ValueError):
            return None
    day = num("post_1d")
    if day == 0 and num("vol_ratio") == 0:
        return "no fresh US price: the feed shows zero volume and an unchanged close on the decision day"
    if all(num(k) == 0 for k in ("runup_30d", "runup_14d", "runup_7d", "runup_5d", "runup_3d", "post_1d", "post_2d")):
        return "no fresh US price: the feed repeats one close from 30 sessions before the decision to 2 after"
    return ""


EXCL_COLS = ["cache_key", "ticker", "pdufa_date", "eve_date", "asset", "outcome", "reason", "kept_row"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    # without the research sources file every 2020-2024 row would read as unsourced and leave the study (red team
    # 2026-11-20); a missing file is a broken checkout, not a finding
    if not load_research_sources():
        raise SystemExit(f"REFUSING: {os.path.basename(RESEARCH_SOURCES)} is missing or empty")
    rows = list(csv.DictReader(open(CSVF, encoding="utf-8-sig", errors="replace")))
    cols = list(rows[0].keys())
    excl = load_exclusions()
    sourced = load_sourced_indications()
    n0 = len(rows)

    relabelled, outcome_fixed, removed, ind_fixed = [], [], [], []
    keep = []
    facts = {}
    for r in rows:
        tk, d = r["ticker"].strip().upper(), r["pdufa_date"][:10]
        r["_orig_asset"] = r.get("asset", "")   # the audit trail records what the row said before relabelling
        f = decision_facts(tk, d)
        facts[id(r)] = f
        ok, why = eligibility(tk, d, f, excl)
        if not ok:
            removed.append((r, why, ""))
            continue
        nt = no_trade_reason(r)
        if nt:
            removed.append((r, nt, ""))
            continue
        e = None if f else load_decision_sources().get(f"{tk}-{d}")
        if e and d >= "2025":   # a decision with no page: labels and outcome are its source entry's
            r["asset"], r["indication"] = e["drug"], e.get("indication", "")
            r["outcome"], r["outcome_bin"] = e["outcome"], "1" if e["outcome"] == "APPROVAL" else "0"
        if f:
            if f["drug"] and r.get("asset", "") != f["drug"]:
                relabelled.append((tk, d, r.get("asset", ""), f["drug"]))
                r["asset"] = f["drug"]
            # the page's Indication line, else the primary-sourced entry for this drug, else blank: never the
            # indication the extender used to copy from the ticker's first row (2026-11-18)
            ind, _src = expected_indication(tk, d, r.get("asset", ""), f, sourced)
            if r.get("indication", "") != ind:
                ind_fixed.append((tk, d, r.get("indication", ""), ind))
                r["indication"] = ind
            if r.get("outcome") != f["outcome"]:
                outcome_fixed.append((tk, d, r.get("outcome"), f["outcome"]))
                r["outcome"] = f["outcome"]
                r["outcome_bin"] = "1" if f["outcome"] == "APPROVAL" else "0"
        keep.append(r)

    # one FDA action, one row: two pages of one ticker whose Drugs@FDA validation names the same application and
    # action date (ASND Feb 27/28 2026). Keep the page dated on or soonest after the action (the market's first
    # look at it); a page dated before the action measures the wrong days.
    def gap(r, act):
        g = (dt.date.fromisoformat(r["pdufa_date"][:10]) - dt.date.fromisoformat(act)).days
        return (0, g) if g >= 0 else (1, -g)
    by_action = OrderedDict()
    for r in keep:
        fa = (facts.get(id(r)) or {}).get("fda_action")
        if fa:
            by_action.setdefault((r["ticker"].strip().upper(),) + fa, []).append(r)
    drop = set()
    for (tk, app, act), group in by_action.items():
        if len(group) < 2:
            continue
        group.sort(key=lambda r: gap(r, act))
        for r in group[1:]:
            drop.add(id(r))
            removed.append((r, f"same FDA action as another page ({app}, action date {act})",
                            f"{group[0]['ticker']} {group[0]['pdufa_date'][:10]} {group[0].get('asset', '')[:60]}"))
    keep = [r for r in keep if id(r) not in drop]

    # one price event, one row: same ticker + same eve close
    events = OrderedDict()
    for r in sorted(keep, key=lambda x: (x["pdufa_date"][:10], x["ticker"], x.get("cache_key", ""))):
        k = (r["ticker"].strip().upper(), (r.get("eve_date") or "")[:10])
        events.setdefault(k if k[1] else (id(r),), []).append(r)
    final = []
    for k, group in events.items():
        if len(group) == 1:
            final.append(group[0])
            continue
        if len({g.get("outcome") for g in group}) > 1:
            # one price move answering an approval AND a CRL (BIIB Aug 4 2023: zuranolone approved for PPD, not
            # for MDD) cannot be filed under either outcome; keeping one would let sort order pick the answer
            for r in group:
                removed.append((r, "same price event, mixed outcomes (an approval and a CRL share one eve close)",
                                "; ".join(f"{g['pdufa_date'][:10]} {g.get('outcome')}" for g in group)))
            continue
        first = group[0]
        final.append(first)
        for r in group[1:]:
            removed.append((r, "same price event as an earlier row (same ticker, same eve-of-decision close)",
                            f"{first['ticker']} {first['pdufa_date'][:10]} {first.get('asset', '')[:60]}"))

    print(f"study rows: {n0} -> {len(final)}  (removed {len(removed)}, relabelled {len(relabelled)}, "
          f"outcome corrected {len(outcome_fixed)}, indication corrected {len(ind_fixed)})")
    by = {}
    for _, why, _k in removed:
        key = why.split(":")[0].split("(")[0].strip()
        by[key] = by.get(key, 0) + 1
    for k, v in sorted(by.items(), key=lambda x: -x[1]):
        print(f"   removed {v:4d}  {k}")
    for x in relabelled[:8]:
        print(f"   relabel {x[0]:6s} {x[1]}  '{x[2][:40]}' -> '{x[3][:40]}'")
    for x in ind_fixed[:8]:
        print(f"   indic.  {x[0]:6s} {x[1]}  '{x[2][:35]}' -> '{x[3][:35]}'")
    for x in outcome_fixed[:8]:
        print(f"   outcome {x[0]:6s} {x[1]}  {x[2]} -> {x[3]}")

    if a.dry_run:
        print("DRY RUN -- not written.")
        return
    if not (removed or relabelled or outcome_fixed or ind_fixed):
        print("nothing to change.")
        return

    with open(CSVF, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(sorted(final, key=lambda x: str(x.get("pdufa_date") or "")))

    have = set()
    old = []
    if os.path.exists(EXCLUDED_CSV):
        old = list(csv.DictReader(open(EXCLUDED_CSV, encoding="utf-8")))
        have = {o["cache_key"] for o in old}
    for r, why, kept in removed:
        ck = r.get("cache_key") or f"{r['ticker']}_{r['pdufa_date'][:10].replace('-', '')}"
        if ck in have:
            ck = f"{ck}#{(r.get('_orig_asset') or r.get('asset') or '')[:20]}"
            if ck in have:
                continue
        have.add(ck)
        old.append({"cache_key": ck, "ticker": r["ticker"], "pdufa_date": r["pdufa_date"][:10],
                    "eve_date": (r.get("eve_date") or "")[:10], "asset": r.get("_orig_asset", r.get("asset", "")),
                    "outcome": r.get("outcome", ""), "reason": why, "kept_row": kept})
    with open(EXCLUDED_CSV, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=EXCL_COLS)
        w.writeheader()
        w.writerows(sorted(old, key=lambda o: (o["pdufa_date"], o["ticker"])))
    print(f"wrote {CSVF} ({len(final)} rows) and {EXCLUDED_CSV} ({len(old)} removed rows on record)")


if __name__ == "__main__":
    main()
