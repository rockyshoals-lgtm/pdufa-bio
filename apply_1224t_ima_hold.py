# -*- coding: utf-8 -*-
"""apply_1224t_ima_hold.py -- /ticker/IMA states the FDA's clinical hold on olevaprubart, from ImageneBio's 8-K (OMW 2026-12-24).

Halted-program sweep (every company with an open readout or goal date, filings and releases since 2026-11-01). Read at
the SEC on 2026-12-24 (ET): ImageneBio 8-K, event December 7, 2026, filed December 9, 2026, Item 8.01. The FDA orally
notified the company of a clinical hold on olevaprubart; the company "believes" it is "primarily related to general
safety considerations associated with the OX40/OX40L product class"; enrollment and dosing are paused in the Phase 2b
ADAPTIVE trial (atopic dermatitis) and the recently started Phase 2 trial in alopecia areata; a formal FDA letter is
expected within 30 days. The filing gives no data timing and does not withdraw the Q3 guidance, so the two readout rows
(ADAPTIVE topline Q4 2027; alopecia areata 2028) stay as guided, held with a HELD check, and the hub states the hold, as
/ticker/CABA did before Cabaletta withdrew its guidance. Idempotent. Facts only, not investment advice.

    python apply_1224t_ima_hold.py
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STATUS = os.path.join(HERE, "ticker_status.json")
URL = "https://www.sec.gov/Archives/edgar/data/1835579/000119312526492219/d164756d8k.htm"
LINE = {"date": "2026-12-07",
        "text": ("ImageneBio said the FDA orally notified it of a clinical hold on olevaprubart, which the company believes "
                 "is primarily related to general safety considerations for the OX40/OX40L product class, and that it "
                 "has paused enrollment and dosing in the Phase 2b ADAPTIVE trial in atopic dermatitis and its Phase 2 "
                 "trial in alopecia areata; it expects the FDA's formal letter within 30 days. The filing gives no new "
                 "data timing."),
        "label": "8-K", "url": URL}


def main():
    st = json.load(io.open(STATUS, encoding="utf-8"))
    items = st.setdefault("IMA", {"items": []})["items"]
    if any(x.get("date") == LINE["date"] and x.get("url") == URL for x in items):
        print("done: 0 status line(s)")
        return 0
    items.append(LINE)
    items.sort(key=lambda x: x["date"], reverse=True)
    io.open(STATUS, "w", encoding="utf-8").write(json.dumps(st, indent=1, ensure_ascii=False) + "\n")
    print("done: 1 status line(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
