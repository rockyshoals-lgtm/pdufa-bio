"""fda_press and edgar leads carry the row's ticker in their ack key, so an ack for one row closes only that row's
HELD issue (2026-12-11: a 'not this row' ack for DYN on the Welgemda press release could have closed another row's
issue for the same link, and edgar issues printed a bare key no ack could ever match)."""
import json
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import quarantine_leads as Q  # noqa: E402

src = open(os.path.join(HERE, "watch_fda_approvals.py"), encoding="utf-8").read()
assert '_emit_lead("fda_press", r["id"], f"{tk}|press:{link}"' in src, "fda_press lead key must be ticker-scoped"
assert '_emit_lead("edgar", r["id"], f"{tk}|edgar:{url}"' in src, "edgar lead key must be ticker-scoped"

L = "press:http://www.fda.gov/x"
E = "edgar:https://www.sec.gov/Archives/edgar/data/1/2/ex99.htm"
with tempfile.TemporaryDirectory() as d:
    json.dump({"acks": [{"ticker": "DYN", "ap_date": L, "acked": "2026-12-11", "reason": "not this row"},
                        {"ticker": "AAA", "ap_date": E}, {"ticker": "BBB", "ap_date": E}]},
              open(os.path.join(d, "_fda_watch_ack.json"), "w"))
    k = Q.acked_keys(d)
    assert "DYN|" + L in k and "AAA|" + E in k and "BBB|" + E in k
    assert "XYZ|" + L not in k, "an ack for DYN must not close XYZ's issue"
    assert L in k, "legacy bare key closes when one ticker acked it"
    assert E not in k, "legacy bare key stays open when two rows acked the same link"

    def issue(n, key):
        return {"number": n, "title": "HELD: row (fda_press) lead to verify", "body": f"ack key: `{key}`\n"}
    shut = {n for n, _ in Q.resolved_issues([issue(1, "DYN|" + L), issue(2, "XYZ|" + L), issue(3, E)], k)}
    assert shut == {1}, shut
print("OK: fda_press and edgar ack keys are ticker-scoped")
