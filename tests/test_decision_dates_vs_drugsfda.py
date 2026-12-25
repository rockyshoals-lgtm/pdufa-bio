"""2026-12-25 (OMW, accuracy): each approval decision page's FDA day agrees with Drugs@FDA.

Every /fda-decision page that states "FDA record of the action: the FDA approved on <date>, per <record>" (the FDAREC
card) names an application and, for a supplement, its number. _fda_approvals_months.json holds openFDA's drugsfda
approvals by month (application, supplement, approval date), as build_fda_approvals_months.py last read them. Where
openFDA lists the page's application and supplement, the page's date must be one of the approval dates it lists.
_fda_action_archive.json records (the FDA record behind pages without a card yet) are checked the same way.

Only approvals are checked: a Complete Response Letter's application often shows a later approval in Drugs@FDA, which
is a different action. Records openFDA does not list (CBER products, devices, most labeling supplements) are not
checked here. Runs offline on committed files. Facts only.

    python tests/test_decision_dates_vs_drugsfda.py
"""
import collections
import glob
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "pdufa_site_src", "fda-decision")
# Where the FDA's own letter and Drugs@FDA disagree, the letter wins; each exception names the letter.
LETTER_OVER_DAF = {
    # NDA 216059 S-005 (Jaypirca): letter e-signed 12/03/2025 09:12 AM; Drugs@FDA lists 12/02/2025.
    "LLY-2025-12-03": "2025-12-03",
}
MON = {m: i + 1 for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August",
                                       "September", "October", "November", "December"])}
CARD = re.compile(r'<!--FDAREC:BEGIN-->.*?<b>FDA record of the action:</b> the FDA (approved|issued a Complete Response '
                  r'Letter)[^<]*? on <b>([A-Z][a-z]+) (\d{1,2}), (\d{4})</b>, per <a href="[^"]+"[^>]*>([^<]+)</a>', re.S)


def subs_of(rec):
    subs = [str(int(x)) for t in re.findall(r"S-?0*(\d+)|SUPPL-0*(\d+)", rec) for x in t if x]
    if not subs and not re.search(r"S-|SUPPL|supplement", rec, re.I):
        subs = ["0"]
    return subs


def index():
    months = json.load(io.open(os.path.join(ROOT, "_fda_approvals_months.json"), encoding="utf-8"))
    idx = collections.defaultdict(set)
    for v in months.values():
        for it in v.get("items") or []:
            app = re.sub(r"\D", "", str(it.get("app") or ""))
            sub = str(it.get("sub") or "")
            n = re.search(r"(\d+)$", sub)
            s = "0" if sub.startswith("ORIG") else (str(int(n.group(1))) if n else sub)
            idx[(app, s)].add(str(it.get("date") or ""))
    return idx


def problems():
    idx = index()
    claims = {}   # slug -> (date, record)
    arch = json.load(io.open(os.path.join(ROOT, "_fda_action_archive.json"), encoding="utf-8"))
    for slug, v in arch.items():
        if v.get("oc") == "Approved" and v.get("date"):
            claims[slug] = (v["date"], str(v.get("record") or ""))
    for p in glob.glob(os.path.join(SITE, "*", "index.html")):
        slug = os.path.basename(os.path.dirname(p))
        m = CARD.search(io.open(p, encoding="utf-8", errors="replace").read())
        if m and m.group(1) == "approved":
            claims[slug] = (f"{m.group(4)}-{MON[m.group(2)]:02d}-{int(m.group(3)):02d}", m.group(5))
    pages = set(os.listdir(SITE))
    bad, checked = [], 0
    for slug, (day, rec) in sorted(claims.items()):
        if slug not in pages:
            continue
        a = re.search(r"(?:NDA|BLA|ANDA|BL)\s*(\d{6})", rec)
        if not a:
            continue
        subs = subs_of(rec)
        dates = set().union(*[idx.get((a.group(1), s), set()) for s in subs]) if subs else set()
        if not dates:
            continue
        checked += 1
        if day in dates or LETTER_OVER_DAF.get(slug) == day:
            continue
        bad.append(f"{slug}: page gives FDA day {day} for {rec}; Drugs@FDA (openFDA) lists {sorted(dates)}")
    return checked, bad


def test_decision_dates_vs_drugsfda():
    checked, bad = problems()
    assert checked >= 200, checked
    assert not bad, "\n".join(bad)


if __name__ == "__main__":
    c, b = problems()
    print(("FAIL:\n  " + "\n  ".join(b)) if b else f"OK -- {c} approval decision pages agree with Drugs@FDA")
    sys.exit(1 if b else 0)
