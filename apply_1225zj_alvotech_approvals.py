# -*- coding: utf-8 -*-
"""apply_1225zj_alvotech_approvals.py -- posts the FDA's Dec 3 and Dec 4, 2026 approvals of Alvotech's AVT06 (Jyelei)
and AVT05 (Gomosdi, Gomosdi Vici), which the decision archive never carried (idempotent).

Found 2026-12-25 by the OMW pass that checked drug pages whose latest decision is a Complete Response Letter against
Drugs@FDA: /drug/avt05 and /drug/avt06 answered "The application tracked here was not approved", while the FDA approved
the very applications the CRL pages name. The CRL decision pages already note the approvals; the archive did not.

Primary sources, read 2026-12-25 (RULE 1: the letters' signature times carry no zone; the site prints calendar days):
  FDA letter, BLA 761435, signed 12/03/2026: "Jyelei (aflibercept-cyyn) injection", "biosimilar to and interchangeable
    with US-Eylea (aflibercept)"; "We acknowledge receipt of your resubmission dated June 4, 2026, which constituted a
    complete response" to the November 24, 2025 action letter.
  FDA letter, BLA 761462, signed 12/04/2026: "Gomosdi (golimumab-akft)"; the June 4, 2026 resubmission "constituted a
    complete response to our October 31, 2025, action letter."
  FDA letter, BLA 761461, signed 12/04/2026: "Gomosdi VICI (golimumab-akft)"; complete response "to our November 26,
    2025, action letter."
  Alvotech release, REYKJAVIK, December 4, 2026: the FDA "has approved GOMOSDI\u2122 and GOMOSDI VICI\u2122
    (golimumab-akft)", biosimilars to Simponi and Simponi Aria; Teva holds exclusive U.S. rights to AVT05.
  Drugs@FDA (_fda_approvals_months.json): BLA761435 ORIG-1 2026-12-03; BLA761462 and BLA761461 ORIG-1 2026-12-04;
    sponsor Alvotech USA Inc.
Alvotech disclosed no goal dates for the June 4, 2026 resubmissions, so neither row enters the decision-timing census.
Built with no_prices (FMP over its allowance). Facts only; not investment advice.
"""
import datetime as dt
import html
import io
import json
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
A = 'rel="noopener" style="color:#e3ba5e"'
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
L = "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/"
AVT05_REL = "https://finviz.com/news/430281/alvotech-receives-us-fda-approval-for-avt05-its-biosimilar-to-simponi-and-simponi-aria"
EV = [
    {"slug": "ALVO-2026-12-03", "rid": "pdufa_alvo_2026-12-03_avt06", "day": "2026-12-03", "page": "avt06",
     "name": "AVT06 (JYELEI, aflibercept-cyyn) - interchangeable biosimilar to Eylea 2 mg",
     "short": "AVT06 (Jyelei, aflibercept-cyyn)", "brand": "JYELEI", "inn": "aflibercept-cyyn",
     "ind": "Interchangeable biosimilar to Eylea (aflibercept) 2 mg", "ta": "Ophthalmology",
     "apps": "BLA 761435", "letters": [L + "761435Orig1s000ltr.pdf"], "crl": "November 24, 2025",
     "quote": "biosimilar to and interchangeable with US-Eylea (aflibercept)",
     "lead": ("The FDA approved Alvotech's AVT06 as JYELEI (aflibercept-cyyn) injection on December 3, 2026, as "
              "biosimilar to and interchangeable with Eylea (aflibercept)"),
     "crl_page": "/fda-decision/ALVO-2025-11-24"},
    {"slug": "ALVO-2026-12-04", "rid": "pdufa_alvo_2026-12-04_avt05", "day": "2026-12-04", "page": "avt05",
     "name": "AVT05 (GOMOSDI and GOMOSDI VICI, golimumab-akft) - biosimilars to Simponi and Simponi Aria",
     "short": "AVT05 (Gomosdi and Gomosdi Vici, golimumab-akft)", "brand": "GOMOSDI", "inn": "golimumab-akft",
     "ind": "Biosimilars to Simponi and Simponi Aria (golimumab)", "ta": "Immunology",
     "apps": "BLA 761462 and BLA 761461", "letters": [L + "761462Orig1s000ltr.pdf", L + "761461Orig1s000ltr.pdf"],
     "crl": "October 31, 2025 and November 26, 2025",
     "quote": "has approved GOMOSDI\u2122 and GOMOSDI VICI\u2122 (golimumab-akft)",
     "lead": ("The FDA approved Alvotech's AVT05 as GOMOSDI and GOMOSDI VICI (golimumab-akft) on December 4, 2026, "
              "biosimilars to Simponi and Simponi Aria; Teva holds exclusive U.S. rights"),
     "crl_page": "/fda-decision/ALVO-2025-11-26"},
]


def jload(p, default=None):
    p = os.path.join(HERE, p)
    return json.load(io.open(p, encoding="utf-8")) if os.path.exists(p) else default


def jsave(p, d):
    io.open(os.path.join(HERE, p), "w", encoding="utf-8").write(json.dumps(d, indent=1, ensure_ascii=False) + "\n")


P = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
src = io.open(P, encoding="utf-8").read()
i, j = src.index("["), src.rindex("]") + 1
rows = json.loads(src[i:j])
asc = src[i:j] == json.dumps(rows, indent=1, ensure_ascii=True)
add = 0
for e in EV:
    if any(r["id"] == e["rid"] for r in rows):
        continue
    url = f"/fda-decision/{e['slug']}"
    rows.append({
        "id": e["rid"], "t": "ALVO", "company": "Alvotech", "d": e["day"], "dp": "day", "name": e["name"],
        "type": "PDUFA", "ta": e["ta"], "cap": "", "st": "Decided", "oc": "Approved", "dcd": e["day"], "url": url,
        "ua": NOW,
        "_d": {"indication": e["ind"], "brand": e["brand"], "inn": e["inn"], "app_type": "BLA (351(k) biosimilar)",
               "app_number": e["apps"], "goal_unsourced": True,
               "date_note": ("Alvotech disclosed no PDUFA goal date for its June 4, 2026 resubmission. The row's date is "
                             "the FDA's own approval day from its letter; no early or late margin is computed."),
               "census_note": "Not in the decision-timing census: no sponsor-stated goal date.",
               "fda_action_date": e["day"], "fda_action_source_url": e["letters"][0],
               "fda_action_record": e["apps"] + " ORIG-1",
               "source": "FDA approval letter", "source_url": e["letters"][0],
               "decision_source": f"FDA approval letter, {e['apps']}", "decision_source_url": e["letters"][0],
               "decision_quote": e["quote"],
               "decision_note": (f"The FDA's letter says Alvotech's June 4, 2026 resubmission was a complete response "
                                 f"to its action letter of {e['crl']}."),
               "seo_desc": f"{e['lead']}. Source: FDA approval letter."}})
    add += 1
if add:
    io.open(P, "w", encoding="utf-8").write(src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:])
print(f"  {add} decided row(s) added")

dpath = os.path.join(HERE, "pdufa_site_src", "decisions", "index.html")
dh = io.open(dpath, encoding="utf-8").read()
anchor = '<a class="row" href="/fda-decision/RHHBY-2026-12-04">'
changed = False
for e in EV:
    url = f"/fda-decision/{e['slug']}"
    if f'href="{url}"' not in dh:
        assert anchor in dh, "anchor row missing"
        row = (f'<a class="row" href="{url}"><div class="t">ALVO \u00b7 {e["day"]} <span class="ok">\u2713</span></div>'
               f'<div class="d"><span class="ok">Approved</span>: {html.escape(e["short"])}</div></a>')
        dh = dh.replace(anchor, row + anchor, 1)
        changed = True
if changed:
    io.open(dpath, "w", encoding="utf-8").write(dh)
    subprocess.run([sys.executable, os.path.join(HERE, "fix_decisions_order.py")], check=True)
    bak = dpath + ".bak_order"
    if os.path.exists(bak):
        os.remove(bak)

c = jload("_drug_approvals_confirmed.json")
for e in EV:
    if not any(a.get("slug") == e["page"] and a.get("date") == e["day"] for a in c["approvals"]):
        c["approvals"].append({"slug": e["page"], "date": e["day"], "brand": e["brand"], "source": e["letters"][0],
                               "by": "apply_1225zj_alvotech_approvals.py"})
jsave("_drug_approvals_confirmed.json", c)

faq = jload("_decision_extra_faq.json", {})
faq["ALVO-2026-12-03"] = [
    ["Is Alvotech's AVT06 approved by the FDA?",
     "Yes. The FDA approved AVT06 as JYELEI (aflibercept-cyyn) injection on December 3, 2026 (BLA 761435). Its letter "
     "calls it biosimilar to and interchangeable with US-Eylea (aflibercept)."],
    ["Did AVT06 receive a Complete Response Letter first?",
     "Yes. The FDA issued a Complete Response Letter on November 24, 2025. Its approval letter says Alvotech's June 4, "
     "2026 resubmission was a complete response to that letter."]]
faq["ALVO-2026-12-04"] = [
    ["Is Alvotech's AVT05 approved by the FDA?",
     "Yes. The FDA approved AVT05 as GOMOSDI (BLA 761462) and GOMOSDI VICI (BLA 761461), golimumab-akft, on December "
     "4, 2026. Alvotech says they are biosimilars to Simponi and Simponi Aria, and that Teva holds exclusive U.S. "
     "rights."],
    ["Did AVT05 receive Complete Response Letters first?",
     "Yes. The FDA issued Complete Response Letters on October 31, 2025 (BLA 761462) and November 26, 2025 (BLA "
     "761461). Its approval letters say Alvotech's June 4, 2026 resubmissions were complete responses to them."]]
jsave("_decision_extra_faq.json", faq)

import build_decision_page as bdp  # noqa: E402
px = json.load(open(os.path.join(HERE, "_chart_pxcache.json")))
for e in EV:
    links = " and ".join(f'<a href="{u}" {A}>FDA letter, BLA {u.rsplit("/", 1)[1][:6]}</a>' for u in e["letters"])
    note = (f'{html.escape(e["lead"])} ({links}). The FDA\'s letter says Alvotech\'s June 4, 2026 resubmission was a '
            f'complete response to its action letter of {e["crl"]} (<a href="{e["crl_page"]}">the Complete Response '
            f'Letter</a>). Alvotech disclosed no PDUFA goal date for the resubmission, so no early or late margin is '
            f'given.')
    if e["page"] == "avt05":
        note += (f' Alvotech\'s release of December 4, 2026 says Teva holds exclusive U.S. rights to AVT05 '
                 f'(<a href="{AVT05_REL}" {A}>Alvotech, December 4, 2026</a>).')
    spec = {"ticker": "ALVO", "date": e["day"], "outcome": "Approved", "no_prices": True, "drug": e["short"],
            "indication": e["ind"], "company": "Alvotech", "cap": "Micro",
            "headline": f"{e['lead']}.",
            "h1": (f'{html.escape(e["short"])} <span class="g">FDA approval</span>: '
                   f'{dt.date.fromisoformat(e["day"]):%b} {int(e["day"][8:])}, 2026'),
            "pdufa_note": note, "source": e["letters"][0], "source_label": f"FDA approval letter, {e['apps']}"}
    jsave(f"decision_pages_{e['day'].replace('-', '_')}_alvo.json", [spec])
    bdp.build(spec, px)

CORR = "_corrections.json"
craw = io.open(os.path.join(HERE, CORR), encoding="utf-8").read()
cor = json.loads(craw)
for e in EV:
    if any(x.get("page") == f"/drug/{e['page']}" and e["day"][:7] in x.get("now", "") + x.get("date", "")
           and "approved" in x.get("now", "") for x in cor["entries"]):
        continue
    cor["entries"].append({
        "date": "2026-12-25", "page": f"/drug/{e['page']}",
        "was": (f"The page answered that the application was not approved, citing only the Complete Response Letter "
                f"of {e['crl'].split(' and ')[-1]}."),
        "now": (f"{e['lead']} ({e['apps']}). The approval is in the archive at /fda-decision/{e['slug']} "
                f"({e['day'][:7]})."),
        "source": "FDA approval letter(s): " + "; ".join(e["letters"])})
io.open(os.path.join(HERE, CORR), "w", encoding="utf-8").write(
    json.dumps(cor, indent=1, ensure_ascii=craw.isascii()) + ("\n" if craw.endswith("\n") else ""))
print("  /decisions rows, ledger, FAQ, specs, pages and corrections written")
