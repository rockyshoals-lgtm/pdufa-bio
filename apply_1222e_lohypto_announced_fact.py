# -*- coding: utf-8 -*-
"""apply_1222e_lohypto_announced_fact.py -- the Lohypto decision page states the day Mineralys announced the approval.

OMW 2026-12-22 (Eastern). /fda-decision/MLYS-2026-12-18 was auto-posted from the FDA's Novel Drug Approvals list
(no. 61, 12/18/2026), so its key facts held only "FDA decision date 2026-12-18". Every sentence that names the
announcement day reads the page's own "Announced" fact (announced_day.py) and, finding none, fell back to the slug, so
inject_fda_action_record.py wrote "The sponsor announced it the same day". Mineralys announced it on December 21,
2026, 7:00 AM ET (its own release, re-read; before the open, so not "after the close"). The fact is added the way
build_decision_page.py writes it when the FDA day and the public day differ; the generated sentences then follow it
on the next run. Only this page meets the case (a scan of every decided row with a sponsor release held apart from
an FDA-record decision source found no other). Idempotent. Facts only.
"""
import io
import os

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, "pdufa_site_src", "fda-decision", "MLYS-2026-12-18", "index.html")
OLD = '<div class="kv"><span>FDA decision date</span><b>2026-12-18</b></div>'
NEW = OLD + '<div class="kv"><span>Announced</span><b>2026-12-21</b></div>'
doc = io.open(P, encoding="utf-8").read()
if NEW in doc:
    print("already present")
else:
    assert doc.count(OLD) == 1, doc.count(OLD)
    io.open(P, "w", encoding="utf-8", newline="").write(doc.replace(OLD, NEW, 1))
    print("MLYS-2026-12-18: Announced 2026-12-21 added")
