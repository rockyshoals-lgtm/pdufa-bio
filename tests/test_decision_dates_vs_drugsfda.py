"""2026-12-25 (OMW, accuracy): each approval decision page's FDA day agrees with Drugs@FDA.

_fda_action_archive.json holds the FDA record behind each decision page's "FDA action day" (an approval letter, a
Drugs@FDA entry, a CBER letter). _fda_approvals_months.json holds openFDA's drugsfda approvals by month (application,
supplement, approval date), as build_fda_approvals_months.py last read them. Where the archive names an application
and supplement that the openFDA months list, the page's FDA day must be one of the approval dates openFDA lists for it.

Only approvals are checked: a Complete Response Letter's application often shows a later approval in Drugs@FDA, which
is a different action. Records openFDA does not list (CBER products, devices, most labeling supplements) are not
checked here. Runs offline on committed files. Facts only.

    python tests/test_decision_dates_vs_drugsfda.py
"""
import collections
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Where the FDA's own letter and Drugs@FDA disagree, the letter wins; each exception names the letter.
LETTER_OVER_DAF = {
    # NDA 216059 S-005 (Jaypirca): letter e-signed 12/03/2025 09:12 AM; Drugs@FDA lists 12/02/2025.
    "LLY-2025-12-03": "2025-12-03",
}


def subs_of(rec):
    subs = [str(int(x)) for t in re.findall(r"S-?0*(\d+)|SUPPL-0*(\d+)", rec) for x in t if x]
    if not subs and not re.search(r"S-|SUPPL|supplement", rec, re.I):
        subs = ["0"]
    return subs


def problems():
    months = json.load(io.open(os.path.join(ROOT, "_fda_approvals_months.json"), encoding="utf-8"))
    idx = collections.defaultdict(set)
    for v in months.values():
        for it in v.get("items") or []:
            app = re.sub(r"\D", "", str(it.get("app") or ""))
            sub = str(it.get("sub") or "")
            n = re.search(r"(\d+)$", sub)
            s = "0" if sub.startswith("ORIG") else (str(int(n.group(1))) if n else sub)
            idx[(app, s)].add(str(it.get("date") or ""))
    arch = json.load(io.open(os.path.join(ROOT, "_fda_action_archive.json"), encoding="utf-8"))
    pages = set(os.listdir(os.path.join(ROOT, "pdufa_site_src", "fda-decision")))
    bad, checked = [], 0
    for slug, v in sorted(arch.items()):
        if slug not in pages or v.get("oc") != "Approved" or not v.get("date"):
            continue
        rec = str(v.get("record") or "")
        m = re.search(r"(?:NDA|BLA|ANDA|BL)\s*(\d{6})", rec)
        if not m:
            continue
        dates = set().union(*[idx.get((m.group(1), s), set()) for s in subs_of(rec)])
        if not dates:
            continue
        checked += 1
        if v["date"] in dates or LETTER_OVER_DAF.get(slug) == v["date"]:
            continue
        bad.append(f"{slug}: page gives FDA day {v['date']} for {rec}; Drugs@FDA (openFDA) lists {sorted(dates)}")
    return checked, bad


def test_decision_dates_vs_drugsfda():
    checked, bad = problems()
    assert checked >= 100, checked
    assert not bad, "\n".join(bad)


if __name__ == "__main__":
    c, b = problems()
    print(("FAIL:\n  " + "\n  ".join(b)) if b else f"OK -- {c} approval decision pages agree with Drugs@FDA")
    sys.exit(1 if b else 0)
