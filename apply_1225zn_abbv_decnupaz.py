# -*- coding: utf-8 -*-
"""apply_1225zn_abbv_decnupaz.py -- posts the FDA's May 27, 2026 approval of AbbVie's DECNUPAZ (pivekimab
sunirine-pvzy), a 2026 novel approval that the archive never carried, on AbbVie's existing May 27, 2026 decision page
(LINZESS) as a same-day decision (idempotent). Pattern: inject_same_day_decisions.py.

Why a shared page: /fda-decision/ABBV-2026-05-27 already holds LINZESS (NDA 202811 S-023, letter signed May 21, 2026,
announced May 27), and DECNUPAZ was approved and announced the same day; the archive is keyed one decision per
ticker-day and one share-price move cannot be split between two decisions.

Primary sources, read 2026-12-25 (RULE 1: the letter's signature time carries no zone; the site prints calendar days):
  FDA approval letter, BLA 761460, signed 05/27/2026: "DECNUPAZ"; "It is approved, effective on the date of this letter".
  FDA notice (Resources for Information, Approved Drugs): on May 27, 2026 the FDA approved pivekimab sunirine-pvzy
    (Decnupaz) from AbbVie for adults with blastic plasmacytoid dendritic cell neoplasm (BPDCN); priority review,
    breakthrough and orphan designations; CADENZA (NCT03386513).
  FDA Novel Drug Approvals for 2026, row 17: Decnupaz, pivekimab sunirine-pvzy, 5/27/2026.
  AbbVie release, "NORTH CHICAGO, Ill., May 27, 2026 /PRNewswire/": the FDA "has approved" DECNUPAZ "for the treatment
    of adult patients with BPDCN"; it states no PDUFA goal date, so the row is goal_unsourced (out of the census).
Facts only; not investment advice.
"""
import datetime as dt
import io
import json
import os
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
PAGE, ANCHOR, RID = "ABBV-2026-05-27", "also-decnupaz", "pdufa_abbv_2026-05-27_decnupaz"
LETTER = "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/761460Orig1s000ltr.pdf"
FDA_NOTE = ("https://www.fda.gov/drugs/resources-information-approved-drugs/fda-approves-pivekimab-sunirine-pvzy-blastic-"
            "plasmacytoid-dendritic-cell-neoplasm-ultra-rare")
REL = ("https://news.abbvie.com/2026-05-27-U-S-FDA-Approves-DECNUPAZTM-pivekimab-sunirine-pvzy-for-Treatment-of-Adult-"
       "Patients-with-Blastic-Plasmacytoid-Dendritic-Cell-Neoplasm,-an-Ultra-Rare-and-Aggressive-Blood-Cancer-With-"
       "Limited-Treatment-Options")
IND = "adults with blastic plasmacytoid dendritic cell neoplasm (BPDCN)"


def jload(p, default=None):
    p = os.path.join(HERE, p)
    return json.load(io.open(p, encoding="utf-8")) if os.path.exists(p) else default


def jsave(p, d):
    io.open(os.path.join(HERE, p), "w", encoding="utf-8").write(json.dumps(d, indent=1, ensure_ascii=False) + "\n")


# The decision itself is the entry in _same_day_decisions.json (committed with this script), kept out of the dataset so
# that no page-to-row resolver takes its facts for LINZESS's (upkeep red team, pattern B2).
SD = jload("_same_day_decisions.json", {"entries": []})
assert any(e["id"] == "sameday_abbv_2026-05-27_decnupaz" for e in SD["entries"]), "_same_day_decisions.json entry missing"

# /decisions: a clear second line in AbbVie's May 27 row (fix_decisions_order counts pages, one per ticker-day)
dpath = os.path.join(HERE, "pdufa_site_src", "decisions", "index.html")
dh = io.open(dpath, encoding="utf-8").read()
m = re.search(r'(<a class="row" href="/fda-decision/ABBV-2026-05-27">.*?)(</div></a>)', dh, flags=re.S)
assert m, "ABBV-2026-05-27 row missing from /decisions"
if "DECNUPAZ" not in m.group(1):
    dh = dh[:m.start()] + m.group(1) + "; also approved: DECNUPAZ (pivekimab sunirine-pvzy)" + m.group(2) + dh[m.end():]
    io.open(dpath, "w", encoding="utf-8").write(dh)

c = jload("_drug_approvals_confirmed.json")
if not any(a.get("slug") == "decnupaz" and a.get("date") == "2026-05-27" for a in c["approvals"]):
    c["approvals"].append({"slug": "decnupaz", "date": "2026-05-27", "brand": "DECNUPAZ", "source": LETTER,
                           "by": "apply_1225zn_abbv_decnupaz.py"})
jsave("_drug_approvals_confirmed.json", c)

faq = jload("_decision_extra_faq.json", {})
q = "Did the FDA also approve DECNUPAZ on May 27, 2026?"
lst = faq.setdefault(PAGE, [])
if not any(x[0] == q for x in lst):
    lst.append([q, ("Yes. The FDA also approved AbbVie's DECNUPAZ (pivekimab sunirine-pvzy) on May 27, 2026 (BLA 761460) "
                    "for adults with blastic plasmacytoid dendritic cell neoplasm (BPDCN). AbbVie announced it the same "
                    "day. AbbVie's share move that day is shown once on this page and covers both decisions.")])
jsave("_decision_extra_faq.json", faq)

CORR = "_corrections.json"
craw = io.open(os.path.join(HERE, CORR), encoding="utf-8").read()
cor = json.loads(craw)
if not any(x.get("page") == f"/fda-decision/{PAGE}" and "DECNUPAZ" in x.get("now", "") for x in cor["entries"]):
    cor["entries"].append({
        "date": "2026-12-25", "page": f"/fda-decision/{PAGE}",
        "was": "AbbVie's May 27, 2026 decision page (LINZESS, approved by the FDA May 21 and announced May 27) listed only LINZESS; DECNUPAZ, a novel approval the FDA made on May 27, 2026, was missing from the archive.",
        "now": ("The FDA approved DECNUPAZ (pivekimab sunirine-pvzy) on May 27, 2026 (BLA 761460) for BPDCN. It is shown on "
                "the same page, under Also decided this day, because the archive keeps one page and one share move per "
                "company per day. It is counted in the approvals ledger, the FDA approval letters page, the /decisions "
                "line for that day and its own drug page (/drug/decnupaz, so the /drug index grows from 1,016 to 1,017 pages). It is not in counts built from the dataset "
                "(approval rate, approvals by company, decision timing), and the /decisions count for 2026 is unchanged "
                "(one page for the day)."),
        "source": LETTER})
    io.open(os.path.join(HERE, CORR), "w", encoding="utf-8").write(
        json.dumps(cor, indent=1, ensure_ascii=craw.isascii()) + ("\n" if craw.endswith("\n") else ""))

subprocess.run([sys.executable, os.path.join(HERE, "inject_same_day_decisions.py")], check=True)
print("  entry check, /decisions line, ledger, FAQ, correction and same-day block written")
