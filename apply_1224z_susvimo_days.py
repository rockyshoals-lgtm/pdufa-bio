# -*- coding: utf-8 -*-
"""apply_1224z_susvimo_days.py -- Susvimo's two 2025 approvals carry the FDA's day apart from Genentech's announcement (OMW 2026-12-24).

Review of the upkeep thread, read again at the source on 2026-12-24 (ET):
- /fda-decision/RHHBY-2025-05-22 (diabetic retinopathy) said "FDA decision date 2025-05-22" and was titled
  "Approved May 22, 2025". The FDA's approval letter for BLA 761197 S-007 is electronically signed 05/21/2025 3:15 PM;
  Genentech's release "FDA Approves Genentech's Susvimo for Diabetic Retinopathy" is dated Thursday, May 22, 2025.
- /fda-decision/RHHBY-2025-02-04 (diabetic macular edema) said "FDA decision date 2025-02-04". The letter for BLA 761197
  S-006 is electronically signed 02/03/2025 1:20 PM; Genentech's release is dated Tuesday, February 4, 2025. The page also
  gave the indication as "Diabetic macular edema (DME) and diabetic retinopathy (DR)" and the drug as "... (Pagoda and
  Pavilion)"; that letter and release approve DME only (diabetic retinopathy came with S-007 on May 21).
Each page keeps its address (the announcement day, a trading day). _fda_action_archive.json gets the two letters, so
inject_fda_action_record.py, inject_verified_against.py, rewrite_decision_snippets.py and build_decision_faq.py state the
FDA day; this puts the same day in the key facts with an "Announced" fact beside it (the form RHHBY-2025-10-20 uses), and
adds /corrections entries. Idempotent. Facts only, not investment advice.

    python apply_1224z_susvimo_days.py
"""
import datetime as dt
import io, re
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402  (RULE 1)

SITE = os.path.join(HERE, "pdufa_site_src")
ARCH = os.path.join(HERE, "_fda_action_archive.json")
CORR = os.path.join(HERE, "_corrections.json")
DAY = eastern_today().isoformat()
L7 = "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2025/761197Orig1s007ltr.pdf"
L6 = "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2025/761197Orig1s006ltr.pdf"
R7 = "https://www.gene.com/media/press-releases/15062/2025-05-22/fda-approves-genentechs-susvimo-for-diab"
R6 = "https://www.gene.com/media/press-releases/15050/2025-02-04/fda-approves-genentechs-susvimo-as-the-f"

ARCHIVE = {
    "RHHBY-2025-05-22": {"basis": "OMW 2026-12-24: FDA approval letter read (electronic signature 05/21/2025 3:15 PM)",
                         "checked": DAY, "date": "2025-05-21", "name": "Susvimo (ranibizumab injection), diabetic retinopathy",
                         "oc": "Approved", "record": "BLA 761197 S-007", "source_url": L7},
    "RHHBY-2025-02-04": {"basis": "OMW 2026-12-24: FDA approval letter read (electronic signature 02/03/2025 1:20 PM)",
                         "checked": DAY, "date": "2025-02-03",
                         "name": "Susvimo (ranibizumab injection), diabetic macular edema", "oc": "Approved",
                         "record": "BLA 761197 S-006", "source_url": L6},
}
SWAPS = {
    "RHHBY-2025-05-22": [
        ('<div class="kv"><span>FDA decision date</span><b>2025-05-22</b></div>',
         '<div class="kv"><span>FDA decision date</span><b>2025-05-21</b></div>'
         '<div class="kv"><span>Announced</span><b>2025-05-22</b></div>'),
    ],
    "RHHBY-2025-02-04": [
        ('<div class="kv"><span>FDA decision date</span><b>2025-02-04</b></div>',
         '<div class="kv"><span>FDA decision date</span><b>2025-02-03</b></div>'
         '<div class="kv"><span>Announced</span><b>2025-02-04</b></div>'),
        ('<span>Drug</span><b>Susvimo (ranibizumab injection) 100 mg/mL - (Pagoda and Pavilion)</b>',
         '<span>Drug</span><b>Susvimo (ranibizumab injection) 100 mg/mL</b>'),
        ('<span>Indication</span><b>Diabetic macular edema (DME) and diabetic retinopathy (DR)</b>',
         '<span>Indication</span><b>Diabetic macular edema (DME)</b>'),
    ],
}
CORRS = [
    {"page": "/fda-decision/RHHBY-2025-05-22",
     "was": "Titled \"Susvimo Approved May 22, 2025\", and its key facts gave May 22, 2025 as the FDA decision date.",
     "now": ("The FDA approved Susvimo for diabetic retinopathy on May 21, 2025, per its approval letter for BLA 761197 "
             "S-007; Genentech announced it on May 22, 2025. The key facts now give both days."),
     "source": f"FDA approval letter, BLA 761197 S-007, signed May 21, 2025 ({L7}); Genentech release, May 22, 2025 ({R7})"},
    {"page": "/fda-decision/RHHBY-2025-02-04",
     "was": ("Its key facts gave February 4, 2025 as the FDA decision date, and named the indication as diabetic macular "
             "edema and diabetic retinopathy."),
     "now": ("The FDA approved Susvimo for diabetic macular edema on February 3, 2025, per its approval letter for BLA "
             "761197 S-006; Genentech announced it on February 4, 2025. That approval covers diabetic macular edema "
             "only; diabetic retinopathy followed on May 21, 2025. The key facts now say so."),
     "source": f"FDA approval letter, BLA 761197 S-006, signed February 3, 2025 ({L6}); Genentech release, February 4, 2025 ({R6})"},
]


# 2026-12-24, second part (coordinator: "check whether other decision pages show the announcement day as the FDA's
# day"): 44 pages whose key facts gave a day later or earlier than Drugs@FDA's nearest action on the same application
# were read against the FDA letter. These 27 were confirmed: the letter is plainly this decision, it is signed before
# the page's day, and the page's day is the sponsor's announcement (its release's date). For corrected letters the FDA's
# day is the effective action date the letter states. Held back, not changed here: pages whose announcement is not the
# page's day (JNJ-2025-11-07, JNJ-2025-12-15, JNJ-2025-12-18, RHHBY-2025-12-22, ACAD-2025-12-12, AMRX-2025-12-22),
# NVO-2025-10-15 (page earlier than the letter), and ANDA pages with no FDA letter on Drugs@FDA.
FIXES = os.path.join(HERE, "_fda_day_fixes_1224.tsv")
# pages whose day is the first US trading day after an announcement made when the market was closed: the FDA's letter
# for Rybrevant Faspro is signed 4:24 PM on Dec 17, 2025, after the close, and Genentech announced Lunsumio VELO on a
# Sunday. J&J announced Akeega at 8:25 PM ET on Friday, Dec 12, 2025 (PR Newswire stamp). Rybelsus (NVO-2025-10-15)
# sat two days before the FDA acted and moves to its own page in another change (apply_1224zb_rybelsus_day.py).
AFTER_CLOSE = {"JNJ-2025-12-15", "JNJ-2025-12-18", "RHHBY-2025-12-22"}
MON = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
       "December"]


def _h(iso):
    y, m, d = iso.split("-")
    return f"{MON[int(m) - 1]} {int(d)}, {y}"


H1S = {}


def load_fixes():
    for line in io.open(FIXES, encoding="utf-8"):
        if not line.strip():
            continue
        f = line.rstrip("\n").split("\t")
        slug, fda, record, url, name = f[:5]
        day = slug.split("-", 1)[1]
        ann = f[5] if len(f) > 5 and f[5] else day      # a 6th column: the announcement, when it is not the page's day
        ann_iso = ann[:10]
        if fda != day and (ann_iso < day or ann[10:]):
            H1S[slug] = (fda, ann_iso)
        ARCHIVE[slug] = {"basis": "OMW 2026-12-24: FDA letter read (announcement-day sweep)", "checked": DAY,
                         "date": fda, "name": name, "oc": "Approved", "record": record, "source_url": url}
        SWAPS[slug] = [(f'<div class="kv"><span>FDA decision date</span><b>{day}</b></div>',
                        f'<div class="kv"><span>FDA decision date</span><b>{fda}</b></div>'
                        f'<div class="kv"><span>Announced</span><b>{ann}</b></div>')]
        CORRS.append({"page": f"/fda-decision/{slug}",
                      "was": (f"Its key facts and title gave {_h(day)}, the day the approval was announced, as the FDA decision date."
                              if ann_iso == day else
                              f"Its key facts and title gave {_h(day)}, the first US trading day after the announcement, as the FDA decision date."
                              if ann_iso < day and slug in AFTER_CLOSE else
                              f"Its key facts and title gave {_h(day)} as the FDA decision date."),
                      "now": (f"The FDA approved it on {_h(fda)}, per its letter for {record}; it was announced on "
                              f"{_h(ann_iso)}{ann[10:]}. The page now gives both days."),
                      "source": f"FDA letter, {record} ({url})"})


def main():
    load_fixes()
    arch = json.load(io.open(ARCH, encoding="utf-8"))
    na = 0
    for k, v in ARCHIVE.items():
        if (arch.get(k) or {}).get("date") != v["date"] or (arch.get(k) or {}).get("source_url") != v["source_url"]:
            arch[k] = v
            na += 1
    if na:
        io.open(ARCH, "w", encoding="utf-8").write(json.dumps(arch, indent=1, ensure_ascii=False, sort_keys=True) + "\n")
    np_ = 0
    for slug, swaps in SWAPS.items():
        p = os.path.join(SITE, "fda-decision", slug, "index.html")
        doc = io.open(p, encoding="utf-8").read()
        new = doc
        for a, b in swaps:
            if b not in new:
                assert a in new, (slug, a[:60])
                new = new.replace(a, b)
        if new != doc:
            io.open(p, "w", encoding="utf-8").write(new)
            np_ += 1
    for slug, (act, ann_iso) in H1S.items():
        # 2026-12-24 red team: where the page's own day is only the first US trading day after the news, its h1 gave
        # that day as if it were the decision. The h1 now gives the FDA's day and names the trading day as such.
        day = slug.split("-", 1)[1]
        p = os.path.join(SITE, "fda-decision", slug, "index.html")
        doc = io.open(p, encoding="utf-8").read()
        want = (f"{act} (announced {ann_iso})" if ann_iso == day
                else f"{act} (first US trading day after the news: {day})" if ann_iso == act
                else f"{act} (announced {ann_iso}; first US trading day {day})")
        new = re.sub(r'(<h1>[A-Z][A-Z./ ]{0,12} FDA Decision <span class="g">[^<]{1,40}</span> · )'
                     + re.escape(day) + r'(</h1>)', lambda m: m.group(1) + want + m.group(2), doc)
        if new != doc:
            io.open(p, "w", encoding="utf-8").write(new)
            np_ += 1
    corr = json.load(io.open(CORR, encoding="utf-8"))
    have = {(e.get("page"), e.get("was")) for e in corr["entries"]}
    nc = 0
    for c in CORRS:
        if (c["page"], c["was"]) not in have:
            corr["entries"].append(dict(c, date=DAY))
            nc += 1
    if nc:
        io.open(CORR, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
    print(f"done: {na} archive record(s), {np_} page(s), {nc} correction(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
