# -*- coding: utf-8 -*-
"""apply_1207e_mrk_keytruda.py -- name Merck's June 24, 2026 decision page by Merck's own FDA approval.

PR 548 gave MRK-2026-06-24 Gilead's Trodelvy name and letters (BLA 761115 S-063/S-064). Merck's approval that day
was its own: BLA 125514 S-187 (Keytruda) and BLA 761467 S-004 (Keytruda Qlex), each "in combination with
sacituzumab govitecan-hziy", first-line PD-L1 (CPS >=10) unresectable locally advanced or metastatic TNBC. Both
letters were read on 2026-12-07 (Eastern). The run-up study's sourced-indication entries for GILD and MRK
2026-06-24 now carry each page's own drug line, which the rebuild guard (test_runup_study_current check 6) requires.

Idempotent. Facts only, not investment advice.

    python apply_1207e_mrk_keytruda.py
"""
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(HERE, "pdufa_site_src", "fda-decision", "MRK-2026-06-24", "index.html")
TODAY = "2026-12-07"   # Eastern
L = "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/"
S187, Q004 = L + "125514Orig1s187ltr.pdf", L + "761467Orig1s004ltr.pdf"
OLD_DRUG = "Trodelvy (sacituzumab govitecan-hziy), alone or with Keytruda (pembrolizumab)"
DRUG = "Keytruda (pembrolizumab) with Trodelvy (sacituzumab govitecan-hziy)"
GILD_DRUG = OLD_DRUG
QUOTE = "This Prior Approval sBLA provides for a new indication for KEYTRUDA, in combination with sacituzumab govitecan-hziy"


def rd(p):
    return io.open(p, encoding="utf-8").read()


def wr(p, s):
    io.open(p, "w", encoding="utf-8", newline="").write(s)


def jload(p):
    return json.load(io.open(os.path.join(HERE, p), encoding="utf-8"))


def jsave(p, d):
    """Write in the file's own style: ASCII escapes and a final newline only where the file already has them."""
    f = os.path.join(HERE, p)
    old = io.open(f, encoding="utf-8").read()
    asc = "\\u00" in old or "\\u2" in old
    io.open(f, "w", encoding="utf-8", newline="").write(json.dumps(d, indent=1, ensure_ascii=asc) + ("\n" if old.endswith("\n") else ""))


def sub_between(s, start, end, new):
    i = s.index(start) + len(start)
    j = s.index(end, i)
    return s[:i] + new + s[j:]


h0 = h = rd(PAGE)
h = h.replace(f"<span>Drug / candidate</span><b>{OLD_DRUG}</b>", f"<span>Drug / candidate</span><b>{DRUG}</b>")
h = sub_between(h, '<span>Primary source</span><b>', '</b></div>',
                f'<a href="{S187}" rel="nofollow noopener">FDA approval letter, BLA 125514 S-187, June 24, 2026: '
                f'Keytruda with sacituzumab govitecan-hziy, first-line TNBC (PD-L1 CPS &ge;10)</a>')
h = sub_between(h, '<span>Validation</span><b>', '</b></div>',
                f'Verified {TODAY}: <a href="{S187}" rel="nofollow noopener">FDA approval letter, BLA 125514 S-187, '
                f'June 24, 2026</a> (Keytruda); <a href="{Q004}" rel="nofollow noopener">BLA 761467 S-004</a> '
                f'(Keytruda Qlex), each in combination with sacituzumab govitecan-hziy')
h = h.replace(f"Merck: {OLD_DRUG}", f"Merck: {DRUG}")
h = h.replace("Merck &amp; Co. (MRK): " + OLD_DRUG, "Merck &amp; Co. (MRK): " + DRUG)
h = h.replace("Merck & Co. (MRK): " + OLD_DRUG, "Merck & Co. (MRK): " + DRUG)
h = h.replace('"headline":"Trodelvy (sacituzumab govitecan-hziy) Approved Jun 24, 2026"',
              '"headline":"Keytruda (pembrolizumab) with Trodelvy Approved Jun 24, 2026"')
h = h.replace('<p class="sub">Merck &amp; Company Inc., Trodelvy (sacituzumab govitecan-hziy).</p>',
              f'<p class="sub">Merck &amp; Company Inc., {DRUG}.</p>')
if h != h0:
    wr(PAGE, h)
print("page changed:", h != h0)

a = jload("_fda_action_archive.json")
a["MRK-2026-06-24"] = {"checked": TODAY, "date": "2026-06-24", "record": "BLA 125514 S-187; BLA 761467 S-004",
                       "source_url": S187, "name": DRUG, "oc": "Approved",
                       "basis": "quote audit 2026-12-07: Merck's FDA approval letters (Keytruda S-187, Keytruda Qlex S-004) read directly"}
jsave("_fda_action_archive.json", a)

v = jload("_decision_verification.json")
e = v["results"]["MRK-2026-06-24"]
e["asset"] = DRUG
e["evidence"].update({"source_url": S187,
                      "source_label": "FDA approval letter, BLA 125514 S-187, June 24, 2026 (Keytruda); BLA 761467 S-004 (Keytruda Qlex)",
                      "quote": QUOTE, "quote_checked": TODAY})
jsave("_decision_verification.json", v)

ind_doc = jload("runup_study_indications.json")
ind = ind_doc["rows"]
ind["GILD-2026-06-24"]["drug"] = GILD_DRUG
ind["MRK-2026-06-24"] = {"drug": DRUG, "indication": "1L unresectable/metastatic TNBC, PD-L1 CPS>=10, with Trodelvy",
                         "source": S187, "kind": "fda_letter",
                         "quote": "for the first-line treatment of adult patients with unresectable locally advanced or metastatic TNBC",
                         "checked": TODAY}
jsave("runup_study_indications.json", ind_doc)

c = jload("_corrections.json")
entries = c if isinstance(c, list) else c.get("entries", c.get("corrections"))
if not any(x.get("date") == TODAY and x.get("page") == "/fda-decision/MRK-2026-06-24" for x in entries):
    entries.append({"date": TODAY, "page": "/fda-decision/MRK-2026-06-24",
                    "was": "From December 6 to December 7, 2026, Merck's June 24, 2026 decision page named the drug as Gilead's Trodelvy, alone or with Keytruda, and cited Gilead's Trodelvy letters (BLA 761115 S-063 and S-064).",
                    "now": "The page names Merck's own approval: Keytruda (pembrolizumab) with Trodelvy (sacituzumab govitecan-hziy), and Keytruda Qlex with it, first-line PD-L1-positive (CPS 10 or higher) triple-negative breast cancer, and cites Merck's letters BLA 125514 S-187 and BLA 761467 S-004.",
                    "source": f"FDA approval letter, BLA 125514 S-187, June 24, 2026 ({S187})"})
    jsave("_corrections.json", c)
    print("correction added")
