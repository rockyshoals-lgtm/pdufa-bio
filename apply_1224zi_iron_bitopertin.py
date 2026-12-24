# -*- coding: utf-8 -*-
"""apply_1224zi_iron_bitopertin.py -- Disc Medicine resubmitted the bitopertin NDA (announced 2026-12-23, 4:30 PM ET).

The IRON hub stopped at the February 13, 2026 CRL and showed nothing upcoming. Disc's release of December 23, 2026
(GlobeNewswire, 16:30 ET, read the same day and again on 2026-12-24) says it "has resubmitted its New Drug
Application (NDA) to the U.S. Food and Drug Administration (FDA) for bitopertin" for "individuals aged 12 and older"
with EPP and XLP, "seeking traditional FDA approval", that "If the resubmission is accepted, an FDA communication of
the Prescription Drug User Fee Act (PDUFA) action date is expected 30 days after submission", and that it
"anticipates an FDA decision by mid-2027, assuming a standard six-month review period".

So the row carries NO goal date: st "Under review" and _d.goal_date "not announced", the same way as Novo Nordisk's
Mim8 (apply_1110_novo_not_announced.py). d/dp are a sort key only (2027-06-30, year), the row stays off the calendar
grid and the slate (the calendar's dated list), and fix_not_announced_pages.py states "no FDA goal date announced" on
its event page with Disc's own sentences. When Disc announces the acceptance and a PDUFA date, the row takes that day
in the usual way. Facts only, not investment advice. The dataset is edited in place, never re-serialised. Idempotent.
"""
import datetime as dt
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
URL = ("https://www.globenewswire.com/news-release/2026/12/23/3427141/0/en/disc-medicine-announces-resubmission-of-new-"
       "drug-application-to-fda-for-bitopertin-in-erythropoietic-protoporphyria-and-x-linked-protoporphyria.html")
CRL = "https://www.globenewswire.com/news-release/2026/2/13/3238299/0/en/disc-medicine-receives-complete-response-letter-from-fda-for-bitopertin-for-the-treatment-of-epp.html"
RID = "pdufa_iron_bitopertin_resub"
SLUG = "IRON-bitopertin-epp-xlp"


def row_text(row):
    return "\n".join(" " + ln for ln in json.dumps(row, indent=1, ensure_ascii=False).split("\n"))


def main():
    sys.path.insert(0, HERE)
    from site_dates import eastern_today  # RULE 1: checked on the Eastern date
    src = io.open(DATASET, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    if any(r.get("id") == RID for r in rows):
        print(f"  = {RID}: already present")
        return 0
    assert not any(str((r.get("_d") or {}).get("event_slug") or "") == SLUG for r in rows)
    known = next((r for r in rows if r.get("t") == "IRON" and r.get("company")), {})
    row = {"id": RID, "t": "IRON", "company": known.get("company") or "Disc Medicine, Inc.", "d": "2027-06-30",
           "dp": "year", "name": "Bitopertin - EPP and XLP (NDA resubmission)", "type": "PDUFA", "ta": "Hematology",
           "cap": known.get("cap") or "", "st": "Under review", "ua": NOW, "url": f"/pdufa/{SLUG}",
           "_d": {"indication": "Erythropoietic protoporphyria (EPP) and X-linked protoporphyria (XLP), ages 12 and older",
                  "event_slug": SLUG,
                  "application": "NDA resubmission (after the February 13, 2026 complete response letter), seeking traditional approval",
                  "source": "Disc Medicine press release, December 23, 2026, 4:30 PM ET (GlobeNewswire)",
                  "source_url": URL,
                  "source_quote": ("If the resubmission is accepted, an FDA communication of the Prescription Drug User Fee Act "
                                   "(PDUFA) action date is expected 30 days after submission"),
                  "app_type": "NDA",
                  "app_type_quote": ("it has resubmitted its New Drug Application (NDA) to the U.S. Food and Drug "
                                     "Administration (FDA) for bitopertin"),
                  "filed_indication": "Erythropoietic protoporphyria (EPP) and X-linked protoporphyria (XLP), ages 12 and older",
                  "indication_quote": ("in individuals aged 12 and older for the treatment of erythropoietic protoporphyria "
                                       "(EPP) and X-linked protoporphyria (XLP)"),
                  "verified_at": "2026-12-24",
                  "source_note": ("Announced by the sponsor 2026-12-23 at 4:30 PM ET and re-read from the release on 2026-12-24 "
                                  "(Eastern). The release gives no PDUFA date."),
                  "goal_date": "not announced",
                  "date_note": ("FDA goal date not announced. Disc resubmitted the NDA on December 23, 2026 and says that, if "
                                "the resubmission is accepted, the FDA is expected to communicate a PDUFA action date 30 days "
                                "after submission; it anticipates a decision by mid-2027, assuming a standard six-month review. "
                                "The row's date is a sort key at the end of H1 2027 only; it stays off the calendar and out of "
                                "counts of dated goals."),
                  "date_history": [{"date": "2027-06-30", "changed": "2026-12-24",
                                    "why": "row created on the resubmission; sort key only, not a stated goal date"}],
                  "review_update": {"date": "2026-12-23", "source": "Disc Medicine press release, December 23, 2026",
                                    "source_url": URL,
                                    "text": ("Disc Medicine said on December 23, 2026 that it has resubmitted the NDA for bitopertin "
                                             "for people aged 12 and older with EPP or XLP, seeking traditional approval, with the "
                                             "Phase 3 APOLLO results. It says the FDA is expected to communicate a PDUFA action date "
                                             "30 days after submission if the resubmission is accepted, and it anticipates a decision "
                                             "by mid-2027 on a standard six-month review."),
                                    "quote": "anticipates an FDA decision by mid-2027, assuming a standard six-month review period"},
                  "prior_crl": {"date": "2026-02-13", "page": "/fda-decision/IRON-2026-02-13", "source_url": CRL},
                  "app_type": "NDA", "review_type": "unstated (Disc assumes a standard six-month review)",
                  "runup_summary": None, "runup_note": "Run-up is measured for day-dated goals and decided events only",
                  "verified_at": eastern_today().isoformat()}}
    if "--dry-run" in sys.argv:
        print(json.dumps(row, indent=1)[:600])
        return 0
    body = src[i:j].rstrip()
    head = body[:-1].rstrip()
    out = src[:i] + head + ",\n" + row_text(row) + "\n]" + src[j:]
    json.loads(out[out.index("["):out.rindex("]") + 1])
    io.open(DATASET, "w", encoding="utf-8").write(out)
    print(f"  + {RID}: IRON, goal date not announced (sort key 2027-06-30)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
