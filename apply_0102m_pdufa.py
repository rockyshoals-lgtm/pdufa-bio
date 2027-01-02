# -*- coding: utf-8 -*-
"""apply_0102m_pdufa.py -- Roche (RHHBY) vamikibart BLA, uveitic macular edema: FDA decision expected by July 2027.

OMW 2027-01-02 (dates Eastern; the machine clock is Pacific, CLAUDE.md rule 1). One new Upcoming PDUFA row.

  RHHBY  month  by July 2027  Roche media release, Basel, 10 October 2026
         https://www.roche.com/media/releases/med-cor-2026-10-10 (re-read 2027-01-02 ET), summary bullet:
         "The FDA has accepted Roche's Biologics License Application (BLA), with an approval decision expected by
         July 2027". Body: "the U.S. Food and Drug Administration (FDA) has accepted Roche's Biologics License
         Application (BLA) for vamikibart for the treatment of UME. The filing acceptance is based on the results from
         the MEERKAT and SANDCAT studies." The studies are two identical Phase III trials of vamikibart against a sham
         procedure "in adults with uveitic macular edema (UME)". The release's dateline reads "Roche (SIX: RO, ROP;
         OTCQX: RHHBY)".

Why a month row. Roche states every US goal as "a decision ... by <date>", and the site already keys that wording to
the stated date at the stated precision: Gazyva SLE ("The FDA is expected to make a decision on an approval by
December 2026.", pdufa_rhhby_2026-12-31_sle, month precision), Enspryng MOGAD ("... by January 10, 2027.", day) and
Lunsumio VELO + Polivy ("... by 9 February 2027.", day). apply_1226b_new_pdufas.py and r1227b / r1230 held vamikibart
as "softer wording"; the Gazyva month row is the precedent for "by <month>", and the coordinator decided on
2027-01-02 to add it (Roche trades in the US as the OTCQX ADR RHHBY, which already carries the rows above). The row is
keyed to July 31, 2027 as a sort key only (the month-row convention of ARGX / REGN odronextamab / REGN Libtayo);
goal_date and date_note say the sponsor's words are "by July 2027", with no day. Not on the homepage slate (no day).

Checks: no vamikibart row on this branch or on origin/claude/project-thread-7f9128 (PR 1097); Roche is a buyer, not
a target, in acquisitions.json (PathAI, Progentos). Roche files no SEC reports (Level I ADR), so there is no Form 25 or
Form 15 to find; its Oct 10, 2026 release names the OTCQX listing.

Idempotent. Facts only, not investment advice.

    python apply_0102m_pdufa.py
"""
import datetime as dt
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402  (RULE 1)
TODAY = eastern_today().isoformat()

SRC = "https://www.roche.com/media/releases/med-cor-2026-10-10"
ROW = {
    "id": "pdufa_rhhby_2027-07-31_vamikibart", "t": "RHHBY", "company": "Roche Holding AG",
    "d": "2027-07-31", "dp": "month", "dm": "2027-07",
    "name": "Vamikibart - uveitic macular edema (MEERKAT, SANDCAT) (BLA)",
    "type": "PDUFA", "ta": "Ophthalmology", "cap": "Large", "st": "Upcoming", "ua": NOW,
    "url": "/pdufa/RHHBY-vamikibart",
    "_d": {
        "indication": "Uveitic macular edema (UME) in adults",
        "inn": "vamikibart",
        "trial": "MEERKAT and SANDCAT",
        "event_slug": "RHHBY-vamikibart",
        "source": "Roche media release 2026-10-10 (BLA accepted)",
        "source_url": SRC,
        "source_quote": ("The FDA has accepted Roche's Biologics License Application (BLA), with an approval decision "
                         "expected by July 2027"),
        "source_note": ("Month precision: Roche states that the FDA decision is expected by July 2027, not a day. "
                        "Read on Roche's own release."),
        "date_note": ("Roche stated the FDA decision as expected by July 2027, with no day. The row is keyed to the "
                      "month's last day as a sort key only; it is not a stated goal day."),
        "goal_date": "July 2027 (expected by, month stated by the sponsor)",
        "app_type": "BLA",
        "app_type_quote": ("the U.S. Food and Drug Administration (FDA) has accepted Roche's Biologics License "
                           "Application (BLA) for vamikibart"),
        "filed_indication": "Uveitic macular edema (UME)",
        "indication_quote": "Biologics License Application (BLA) for vamikibart for the treatment of UME",
        "verified_at": TODAY,
        "listing": "SIX: RO, ROP; OTCQX: RHHBY",
        "runup_note": "Run-up is measured for day-dated goals and decided events only",
        "date_history": [{"date": "2027-07-31",
                          "note": f"created {TODAY} from the sponsor's own statement (release 2026-10-10): by July 2027, month only"}],
        "runup_summary": None,
    },
}


def row_text(row):
    return "\n".join(" " + ln for ln in json.dumps(row, indent=1, ensure_ascii=False).split("\n"))


def main():
    src = io.open(DATASET, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    if any(r["id"] == ROW["id"] for r in rows):
        print("  = already present")
        return 0
    assert not any(str(r.get("url")) == ROW["url"] for r in rows)
    assert not any("vamikibart" in json.dumps(r).lower() for r in rows)
    body = src[i:j].rstrip()
    out = src[:i] + body[:-1].rstrip() + ",\n" + row_text(ROW) + "\n]" + src[j:]
    json.loads(out[out.index("["):out.rindex("]") + 1])
    io.open(DATASET, "w", encoding="utf-8", newline="\n").write(out)
    print(f"  + {ROW['id']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
