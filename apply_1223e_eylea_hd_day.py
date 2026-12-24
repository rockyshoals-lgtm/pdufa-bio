# -*- coding: utf-8 -*-
"""apply_1223e_eylea_hd_day.py -- the EYLEA HD extended-dosing CRL moves off April 20, 2025, a day nothing happened.

OMW 2026-12-23 (Eastern), from the CRL thread's note odin_cowork_dropbox/2026-12-02_CRL_to_BUILDER_REGN_eylea_hd_page_date.md.
/fda-decision/REGN-2025-04-20 said the CRL was "received" and "announced" on April 20, 2025. That was the review's target
action date (a Sunday, Easter). The facts, each read at the source on 2026-12-23:
  * FDA action day: Thursday, April 17, 2025. The FDA's April 2, 2026 approval letter for BLA 761355/S-005 says the
    resubmission was a complete response to "our April 17, 2025, action letter" (Drugs@FDA letter PDF).
  * Announced: Friday, April 18, 2025, 3:00 PM EDT (Regeneron's release). April 18, 2025 was Good Friday; the NYSE and
    Nasdaq were closed.
So the page is re-keyed to Monday, April 21, 2025, the first day Regeneron's shares traded on the news, the same rule
as GSK-2025-02-18 (apply_1126d_held_real.py), AXGN-2025-12-04 and RHHBY-2025-10-20. That keeps the convention every
decision builder reads (TICKER-YYYY-MM-DD, one page per ticker and day) and leaves REGN-2025-04-18, Regeneron's
Dupixent approval page, alone; no suffixed address is needed. The old address redirects to the new one
(apply_1118_retire_decisions.py machinery), with a /corrections entry, and the old slug joins the run-up study
exclusions, as the GSK move did.

    python build_decision_page.py --events decision_pages_2026_12_23_eylea.json   (first)
    python apply_1223e_eylea_hd_day.py [--dry-run]

Idempotent. Facts only, not investment advice. RULE 1: Regeneron's time is as printed (EDT); the session is the
first NYSE session on or after it.
"""
import io
import json
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402  (RULE 1)

SITE = os.path.join(HERE, "pdufa_site_src")
TODAY = eastern_today().isoformat()
OLD, NEW = "REGN-2025-04-20", "REGN-2025-04-21"
LETTER = "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/761355Orig1s005ltr.pdf"
RELEASE = ("https://investor.regeneron.com/news-releases/news-release-details/"
           "regeneron-provides-update-eylea-hdr-aflibercept-injection-8-mg")
NEW_ANN = "2025-04-18, 3:00 PM EDT, Good Friday; US markets were closed"

RETIRE = {
    OLD: (f"/fda-decision/{NEW}",
          "The FDA issued the EYLEA HD extended-dosing Complete Response Letter on April 17, 2025 and Regeneron "
          "announced it on April 18, Good Friday, when US markets were closed. April 20 was the review's target date, "
          "a Sunday. The decision now has its page on April 21, the first day Regeneron's shares traded on the news.",
          LETTER,
          "A decision page for Regeneron's EYLEA HD extended-dosing CRL dated April 20, 2025, the review's target date "
          "(a Sunday), which said the letter was received and announced that day."),
}


def jload(p):
    return json.load(io.open(os.path.join(HERE, p), encoding="utf-8"))


def jsave(p, d, indent=1):
    io.open(os.path.join(HERE, p), "w", encoding="utf-8", newline="").write(
        json.dumps(d, indent=indent, ensure_ascii=False) + "\n")


def ledgers(dry):
    ver, arch, pub = jload("_decision_verification.json"), jload("_fda_action_archive.json"), jload("_decision_published.json")
    want = {"kind": "primary", "source_url": LETTER,
            "source_label": "FDA approval letter, BLA 761355/S-005, April 2, 2026 (cites the April 17, 2025 action letter)",
            "quote": "which constituted a complete response to our April 17, 2025, action letter",
            "quote_checked": TODAY, "fda_action_date": "2025-04-17", "announced": "2025-04-18",
            "announcement_url": RELEASE}
    e = ver["results"].setdefault(NEW, {"ticker": "REGN", "date": "2025-04-21",
                                        "asset": "EYLEA HD (aflibercept) 8 mg, extended dosing intervals", "claimed": "crl"})
    nv = int(not (e.get("evidence") == want and e.get("status") == "verified_crl"))
    e["status"], e["evidence"] = "verified_crl", want
    na = 0
    cur = arch.get(NEW) or {}
    # 2026-12-24 red team: the record names the letter that dates the action, without nested brackets on the page
    REC = "BLA 761355 S-005 approval letter, April 2, 2026"
    if cur.get("date") != "2025-04-17" or cur.get("record") != REC:
        arch[NEW] = {"checked": TODAY, "date": "2025-04-17", "record": REC, "source_url": LETTER,
                     "name": "EYLEA HD (aflibercept) 8 mg", "oc": "CRL",
                     "basis": "OMW 2026-12-23: FDA record read directly"}
        na = 1
    pub.setdefault(NEW, TODAY)
    if not dry:
        jsave("_decision_verification.json", ver)
        jsave("_fda_action_archive.json", dict(sorted(arch.items())))
        jsave("_decision_published.json", pub, indent=0)
    print(f"ledgers: verification {nv}, FDA action archive {na}")


def patch_page(dry):
    p = os.path.join(SITE, "fda-decision", NEW, "index.html")
    doc = io.open(p, encoding="utf-8").read()
    new = doc.replace('<div class="kv"><span>Announced</span><b>2025-04-21</b></div>',
                      '<div class="kv"><span>Announced</span><b>' + NEW_ANN + '</b></div>'
                      '<div class="kv"><span>First US trading day</span><b>2025-04-21</b></div>')
    if new != doc and not dry:
        io.open(p, "w", encoding="utf-8", newline="").write(new)
    print(f"{NEW}: key facts {'patched' if new != doc else 'already current'}")


ROW = ('<a class="row" href="/fda-decision/REGN-2025-04-21"><div class="t">REGN · 2025-04-21 ✗</div>'
       '<div class="d"><span class="no">CRL</span>: EYLEA HD</div></a>')


def decisions_row(dry):
    """/decisions rows are inserted at publish time (fix_decisions_order.py re-sorts them and recounts the year);
    the sub-hubs, /crl month pages and ticker hubs are cut from them."""
    p = os.path.join(SITE, "decisions", "index.html")
    doc = io.open(p, encoding="utf-8").read()
    if 'href="/fda-decision/REGN-2025-04-21"' in doc:
        print("/decisions: row already present")
        return
    anchor = '<a class="row" href="/fda-decision/REGN-2025-04-18">'
    assert anchor in doc, "anchor row missing"
    if not dry:
        io.open(p, "w", encoding="utf-8", newline="").write(doc.replace(anchor, ROW + anchor, 1))
        subprocess.run([sys.executable, os.path.join(HERE, "fix_decisions_order.py")], check=True)
    print("/decisions: row added")


def main():
    dry = "--dry-run" in sys.argv
    if not os.path.isdir(os.path.join(SITE, "fda-decision", NEW)):
        raise SystemExit(f"build {NEW} first: python build_decision_page.py --events decision_pages_2026_12_23_eylea.json")
    ledgers(dry)
    patch_page(dry)
    if dry:
        return
    subprocess.run([sys.executable, os.path.join(HERE, "upgrade_verified_decisions.py")], check=True)
    import apply_1118_retire_decisions as R
    R.TODAY = TODAY
    R.RETIRE = dict(RETIRE)
    R.main()
    decisions_row(dry)
    p = os.path.join(HERE, "runup_study_exclusions.json")
    ex = json.load(io.open(p, encoding="utf-8"))
    pages = ex.setdefault("pages", {})
    e = {"reason": "wrong date: " + RETIRE[OLD][1], "document": LETTER,
         "finding": "the page sat on the review's target date, a day the US market was closed; the decision is re-keyed "
                    "to the first trading day after the announcement",
         "checked": TODAY}
    if pages.get(OLD) != e:
        pages[OLD] = e
        io.open(p, "w", encoding="utf-8").write(json.dumps(ex, indent=1, ensure_ascii=False))
        print("runup_study_exclusions.json: 1 entry added")


if __name__ == "__main__":
    main()
