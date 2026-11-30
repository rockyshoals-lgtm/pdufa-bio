# -*- coding: utf-8 -*-
"""apply_1129_tak_ash_fields.py -- the date words for Takeda's elritercept ASH 2026 oral (batch n1, 2026-11-29).

apply_1126_readout_mine.py added readout_tak_2026-12-15 from odin_cowork_dropbox/2026-11-29_readout_mine_n1.json,
keyed to the meeting Takeda named (window Dec 12-15, 2026; the last meeting day keys the row, as for the other
ASH and SABCS rows). The quoted sentence names the study but not the meeting, so the release's own meeting sentence
goes in _d.date_quote (tests/test_quote_states_date.py reads it) with the organizer's dates beside it. Takeda gives
no session date; ASH's online program lists the oral (abstract 809) on Monday, Dec 14, 2026, noted but not used to
narrow the row. Idempotent. Facts only, not investment advice. RULE 1: calendar dates as printed (ET).

    python apply_1129_tak_ash_fields.py [--dry-run]
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
RID = "readout_tak_2026-12-15"
ADD = {
    "date_quote": "at the 68th American Society of Hematology (ASH) Annual Meeting, taking place December 12–15, "
                  "2026, in New Orleans, Louisiana",
    "meeting_dates": "hematology.org: 68th ASH Annual Meeting December 12-15, 2026, New Orleans",
    "meeting_dates_url": "https://www.hematology.org/meetings/annual-meeting",
    "session_note": "ASH's online program lists the elritercept oral (abstract 809) on Monday, December 14, 2026; "
                    "Takeda's release gives no session date, so the row keeps the meeting window.",
}


def main():
    src = io.open(DATASET, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    row = next((r for r in rows if r["id"] == RID), None)
    if row is None:
        print(f"{RID}: not in dataset (run apply_1126_readout_mine.py with the n1 file first)")
        return 1
    dd = row.setdefault("_d", {})
    if all(dd.get(k) == v for k, v in ADD.items()):
        print(f"{RID}: already has the date words")
        return 0
    dd.update(ADD)
    if "--dry-run" in sys.argv:
        print(f"{RID}: would add {sorted(ADD)}")
        return 0
    io.open(DATASET, "w", encoding="utf-8").write(src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    print(f"{RID}: date words added")
    return 0


if __name__ == "__main__":
    sys.exit(main())
