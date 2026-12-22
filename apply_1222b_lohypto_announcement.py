# -*- coding: utf-8 -*-
"""apply_1222b_lohypto_announcement.py -- Lohypto (lorundrostat, Mineralys): add the sponsor's own announcement.

OMW 2026-12-22 (Eastern), catalyst SOP red team of the approval auto_fda_outcomes.py posted in the Dec 22 rebuild.
FDA, Novel Drug Approvals for 2026, no. 61: Lohypto | lorundrostat | 12/18/2026 (FDA action day; re-read).
Mineralys release "FDA Approves Mineralys Therapeutics' Lohypto(TM) (lorundrostat) for Adults with Hypertension Not
Adequately Controlled on Other Antihypertensive Medications", RADNOR, Pa., Dec. 21, 2026, 7:00 AM ET (GlobeNewswire;
read on the company's IR site, re-read): 25 mg and 50 mg tablets; "anticipated to be commercially available in the
United States in early January 2027". The posted page said the sponsor's announcement had not been read; it now names
it. Also, in the same rebuild the event page and the ticker hub were written before the decision reached /decisions,
so /pdufa/MLYS-lorundrostat (mark_event_pages_decided.py, run by hand) and /ticker/MLYS (edited in place here, same
shape as the hub builder's decided rows) still showed Dec 22 as upcoming. Idempotent. Facts only.
"""
import io, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
DATASET = os.path.join(SITE, "api", "v1", "dataset.mjs")
RID = "pdufa_mlys_2026-12-22"
URL = "https://ir.mineralystx.com/news-events/press-releases/detail/132/fda-approves-mineralys-therapeutics-lohypto"
LABEL = "Mineralys release, December 21, 2026 (7:00 AM ET)"
A = 'rel="noopener" style="color:#e3ba5e"'
OLD_ROW = "This row was updated from that list; the sponsor's own announcement had not been read when it was."
NEW_ROW = ("Mineralys announced the approval on December 21, 2026 (7:00 AM ET); its release lists 25 mg and 50 mg "
           "tablets and says Lohypto is anticipated to be commercially available in the United States in early "
           "January 2027.")
OLD_PAGE = "This page was posted from the FDA's list; the sponsor's own announcement had not been read when it was published."
NEW_PAGE = (f'Mineralys announced the approval on December 21, 2026 (<a href="{URL}" {A}>{LABEL}</a>). Its release lists '
            f'25 mg and 50 mg tablets and says Lohypto is anticipated to be commercially available in the United States '
            f'in early January 2027.')
HUB_EDITS = [
    ("FDA catalyst hub. 1 upcoming. 0 past FDA decisions.", "FDA catalyst hub. No upcoming catalyst on file. 1 past FDA decision."),
    ("Mineralys Therapeutics, Inc. · 1 upcoming · 0 past FDA decisions", "Mineralys Therapeutics, Inc. · no upcoming catalyst on file · 1 past FDA decision"),
    ('<h2>Upcoming FDA catalysts</h2><a class="row" href="/pdufa/MLYS-lorundrostat"><span class="t">MLYS · Dec 22, 2026</span>'
     '<span class="d">lorundrostat Dose 1: Hypertension</span></a>',
     '<h2>FDA decision history (1)</h2><a class="row" href="/fda-decision/MLYS-2026-12-18"><span class="t">Dec 18, 2026'
     '<span class="badge app">✓ Approved</span>'
     '</span><span class="d">Lohypto (lorundrostat)</span></a>'),
    ('December 22, 2026. The next catalyst for Mineralys Therapeutics, Inc. is Lorundrostat (PDUFA). That date is a confirmed date. Dates are taken from FDA notices, company filings or ClinicalTrials.gov, and we do not publish a specific day when the source only gives a month or a quarter.',
     'Mineralys Therapeutics, Inc. has no dated FDA decision or readout on our calendar right now. Its most recent FDA decision: Lohypto (lorundrostat) was approved on December 18, 2026, 4 days before its December 22, 2026 goal date.'),
]
DRY = "--dry-run" in sys.argv
changed = []

src = io.open(DATASET, encoding="utf-8").read()
i, j = src.index("["), src.rindex("]") + 1
rows = json.loads(src[i:j])
asc = src[i:j] == json.dumps(rows, indent=1, ensure_ascii=True)
d = next(x for x in rows if x["id"] == RID)["_d"]
assert d.get("fda_action_date") == "2026-12-18" and d.get("brand") == "Lohypto", d.get("fda_action_date")
if OLD_ROW in d.get("decision_note", ""):
    d["decision_note"] = d["decision_note"].replace(OLD_ROW, NEW_ROW)
A2 = {"date": "2026-12-21", "who": "Mineralys release (7:00 AM ET)", "url": URL}   # the Verified-against line names it beside the FDA record
if d.get("announcement_2") != A2:
    d["announcement_2"] = A2
new_src = src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:]
if new_src != src:
    changed.append("dataset row")
    if not DRY:
        io.open(DATASET, "w", encoding="utf-8", newline="").write(new_src)


def edit(rel, pairs):
    p = os.path.join(SITE, rel)
    s = io.open(p, encoding="utf-8").read()
    t = s
    for old, new in pairs:
        if new in t:
            continue
        assert old in t, (rel, old[:60])
        t = t.replace(old, new)
    if t != s:
        changed.append(rel)
        if not DRY:
            io.open(p, "w", encoding="utf-8", newline="").write(t)


edit(os.path.join("fda-decision", "MLYS-2026-12-18", "index.html"), [(OLD_PAGE, NEW_PAGE)])
edit(os.path.join("ticker", "MLYS", "index.html"), HUB_EDITS)
print("changed:", ", ".join(changed) or "nothing (already applied)", "[dry run]" if DRY else "")
