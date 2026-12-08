# -*- coding: utf-8 -*-
"""apply_1208c_supplement_faq.py -- Dec 8, 2026 accuracy sweep: 15 open PDUFA pages called an already-approved
product a "candidate".

The FAQ answer build_pdufa_event_pages.py writes, "{drug} is {company}'s candidate under FDA review for {indication}.",
is true for a new drug but not for a supplement: Yeztugo, IDVYNSO, Joenja, Enspryng, ARIKAYCE, PYRUKYND (mitapivat),
Lunsumio (mosunetuzumab), ZORYVE, VOXZOGO (twice), Reblozyl, ENFLONSIA and XPOVIO are already FDA-approved and the
pending application (sNDA/sBLA) adds to an existing approval. Verastem's AVMAPKI FAKZYNJA co-pack and Eton's LIBERVANT
are approved products whose pending applications are NDAs for a new presentation and an age expansion.

New wording, both in the visible FAQ and the FAQPage JSON-LD:
  supplements: "{company}'s supplemental application ({app_type}) for {drug} is under FDA review for {indication}.
                A supplemental application asks the FDA to change the label of a product it has already approved."
  the two NDAs: "{company}'s application (NDA) for {drug} is under FDA review for {indication}."
The phrase " is under FDA review for" is the one mark_event_pages_decided.py and mark_goal_date_passed.py already
restate when the FDA acts or the goal date passes, so the pages keep updating. build_pdufa_event_pages.py writes the
new wording for future supplement pages.

Idempotent. Facts only, not investment advice.

    python apply_1208c_supplement_faq.py [--dry-run]
"""
import argparse
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
CORR = os.path.join(HERE, "_corrections.json")
DAY = "2026-12-08"
SUPP_NOTE = " A supplemental application asks the FDA to change the label of a product it has already approved."
APPROVED_NDA = {"pdufa_vstm_2027-02-07", "pdufa_eton_2027-03-29"}
OLD = re.compile(r"(?P<drug>[^<>\"]{1,200}?) is (?P<comp>[^<>\"]{1,90}?)(?P<ap>'|&#x27;)s candidate under FDA review for "
                 r"(?P<ind>[^<>\"]{1,300}?)\.(?=\"|<)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    src = io.open(DATASET, encoding="utf-8", errors="replace").read()
    rows = json.loads(src[src.index("["): src.rindex("]") + 1])
    todo = [r for r in rows if r.get("type") == "PDUFA" and r.get("st") in ("Upcoming", "Under review")
            and (str((r.get("_d") or {}).get("app_type") or "").lower().startswith("s") or r["id"] in APPROVED_NDA)]
    pages, total = [], 0
    for r in todo:
        app = str(r["_d"].get("app_type") or "NDA")
        supp = app.lower().startswith("s")
        p = os.path.join(HERE, "pdufa_site_src", r["url"].lstrip("/"), "index.html")
        doc = io.open(p, encoding="utf-8").read()

        def rep(m):
            label = f"supplemental application ({app})" if supp else f"application ({app})"
            ind = m["ind"]
            if ind[:1].isupper() and ind[1:2].islower():   # "With Polivy", "Children with": mid-sentence, not a name
                ind = ind[0].lower() + ind[1:]
            return (f"{m['comp']}{m['ap']}s {label} for {m['drug']} is under FDA review for {ind}."
                    + (SUPP_NOTE.replace("'", m["ap"]) if supp else ""))
        new, n = OLD.subn(rep, doc)
        if n:
            total += n
            pages.append(r["url"])
            if not a.dry_run:
                io.open(p, "w", encoding="utf-8", newline="").write(new)
        print(f"  {r['id']:36s} {app:5s} {n} sentence(s) rewritten")
    if pages and not a.dry_run:
        corr = json.load(io.open(CORR, encoding="utf-8"))
        was = (f"The FAQ on {len(pages)} open PDUFA date pages called an already-approved product a “candidate "
               "under FDA review” (for example Yeztugo, IDVYNSO and Joenja), although each pending application "
               "is a supplement or a new presentation of a drug the FDA has already approved.")
        if not any(e.get("date") == DAY and e.get("was") == was for e in corr["entries"]):
            corr["entries"].append({"date": DAY, "page": "/pdufa/GILD-yeztugo", "was": was,
                                    "now": "Each FAQ now says the company's supplemental application (sNDA or sBLA), "
                                           "or its NDA, is under FDA review, and explains what a supplement is.",
                                    "source": "Each row's own application type, from the sponsor's filing or release "
                                              "cited on the page"})
            io.open(CORR, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
    print(f"done: {total} sentence(s) on {len(pages)} page(s)" + (" (dry run)" if a.dry_run else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
