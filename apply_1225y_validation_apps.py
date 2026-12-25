# -*- coding: utf-8 -*-
"""OMW 2026-12-25: three generic-drug decision pages kept a "Validation" line naming the wrong FDA application.

PR 931 gave AMRX-2025-01-23, AMPH-2025-08-11 and AMRX-2025-09-11 the FDA's own record (archive) and said so on
/corrections, but each page's key-fact "Validation" line still came from _decision_verification.json evidence matched
by drug-name word alone, to an unrelated application (upkeep red team, Dec 25):

  AMRX-2025-01-23  ANDA217640, 2025-01-28  ->  ANDA 218863 (Amneal, everolimus tablets for oral suspension), 01/10/2025
  AMPH-2025-08-11  ANDA212340, 2025-08-08  ->  ANDA 208977 (Intl Medication Sys, iron sucrose injection), 08/08/2025
  AMRX-2025-09-11  ANDA078215, 2025-09-09  ->  ANDA 203631 (Amneal, sodium oxybate oral solution), 09/10/2025

Each record was read on Drugs@FDA on Dec 25. This sets the verification evidence to the archive's record, rewrites the
Validation line in place, and adds a /corrections entry per page. tests/test_decision_citations_match.py now fails
when a page's Validation line names a Drugs@FDA application that the archive's record for the page does not.
These three were the only such pages. Idempotent. Facts only, not investment advice.
"""
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402  (RULE 1)

DAY = eastern_today().isoformat()
D = "https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo="
FIX = {  # slug: (stale appl, stale date, appl, approval date, matched name)
    "AMRX-2025-01-23": ("ANDA217640", "2025-01-28", "ANDA218863", "2025-01-10", "Everolimus tablets for oral suspension (Amneal)"),
    "AMPH-2025-08-11": ("ANDA212340", "2025-08-08", "ANDA208977", "2025-08-08", "Iron sucrose injection (International Medication Systems)"),
    "AMRX-2025-09-11": ("ANDA078215", "2025-09-09", "ANDA203631", "2025-09-10", "Sodium oxybate oral solution (Amneal)"),
}


def label(appl, date):
    return f"Drugs@FDA, application {appl}, action date {date}"


def main():
    vp = os.path.join(HERE, "_decision_verification.json")
    raw = io.open(vp, encoding="utf-8").read()
    v = json.loads(raw)
    arch = json.load(io.open(os.path.join(HERE, "_fda_action_archive.json"), encoding="utf-8"))
    nv = npg = nc = 0
    for slug, (old, old_d, appl, date, name) in FIX.items():
        num = appl[4:]
        assert num in (arch[slug].get("record") or "").replace(" ", ""), (slug, arch[slug].get("record"))
        assert arch[slug].get("date") == date, (slug, arch[slug].get("date"))
        ev = {"kind": "approval", "matched_name": name, "appl_no": appl, "approval_date": date,
              "source_url": D + num, "source_label": label(appl, date)}
        r = v["results"][slug]
        if r.get("evidence") != ev:
            r["evidence"] = ev
            r["status"] = "verified_approved"
            nv += 1
        p = os.path.join(HERE, "pdufa_site_src", "fda-decision", slug, "index.html")
        doc = io.open(p, encoding="utf-8").read()
        new = re.sub(r'(<div class="kv"><span>Validation</span><b>)Verified \d{4}-\d{2}-\d{2}: <a href="[^"]*ApplNo='
                     + old[4:] + r'" rel="nofollow noopener">' + re.escape(label(old, old_d)) + r'</a>(</b></div>)',
                     lambda m: (m.group(1) + f'Verified {DAY}: <a href="{D.replace("&", "&amp;")}{num}" '
                                f'rel="nofollow noopener">{label(appl, date)}</a>' + m.group(2)), doc, count=1)
        if new != doc:
            io.open(p, "w", encoding="utf-8", newline="").write(new)
            npg += 1
    if nv:
        io.open(vp, "w", encoding="utf-8", newline="").write(
            json.dumps(v, indent=1, ensure_ascii=raw.isascii()) + ("\n" if raw.endswith("\n") else ""))
    cp = os.path.join(HERE, "_corrections.json")
    craw = io.open(cp, encoding="utf-8").read()
    cor = json.loads(craw)
    for slug, (old, old_d, appl, date, name) in FIX.items():
        e = {"date": DAY, "page": f"/fda-decision/{slug}",
             "was": (f"After the earlier fix that gave the FDA's record, the page's Validation line still cited Drugs@FDA "
                     f"application {old} (action date {old_d}), an application unrelated to this decision."),
             "now": f"The Validation line cites the decision's own record, {appl[:4]} {appl[4:]}, approved {date}.",
             "source": f"FDA, {appl[:4]} {appl[4:]} ({D}{appl[4:]})"}
        if not any(x.get("page") == e["page"] and x.get("was") == e["was"] for x in cor["entries"]):
            cor["entries"].append(e)
            nc += 1
    if nc:
        io.open(cp, "w", encoding="utf-8", newline="").write(
            json.dumps(cor, indent=1, ensure_ascii=craw.isascii()) + ("\n" if craw.endswith("\n") else ""))
    print(f"done: {nv} verification record(s), {npg} page(s), {nc} correction(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
