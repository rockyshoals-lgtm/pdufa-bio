# -*- coding: utf-8 -*-
"""apply_vnda_quimilza_decision.py -- ready-made posting for Vanda's imsidolimab (Quimilza) BLA decision, GPP.

Prepared 2026-12-11 (before the decision) so the outcome can be posted minutes after Vanda's announcement
(David, Dec 4: "jus tensure it's posted to pdufa.bio ASAP after approval"). Row pdufa_vnda_2026-12-12, goal date
December 12, 2026 stated as a DAY in Vanda's 8-K of 2026-08-05 (Exhibit 99.1, already on the row as source_url).

Run ONLY after the announcement itself has been read at its primary source (Vanda release or 8-K):
  python3 apply_vnda_quimilza_decision.py --outcome Approved --day 2026-12-12 \
      --src <release or 8-K URL> --label "Vanda release, December 12, 2026" \
      --quote "<verbatim sentence from the release that states the action>" \
      [--detail "<one plain sentence of facts from the release, attributed as Per Vanda>"]
--outcome is Approved or CRL. --day is the day Vanda announced it (Eastern; RULE 1). The FDA's own action day is not
claimed (decision_date_unsourced): sync_fda_action_dates.py writes it when an FDA record posts, and no early or late
margin is published before that. Prices: VNDA closes stop at Oct 16 (FMP over its data allowance), so the page is
built with no_prices and says so; it is rebuilt with a chart once closes load.
Facts only; not investment advice.
"""
import argparse
import datetime as dt
import html
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
A = 'rel="noopener" style="color:#e3ba5e"'
RID = "pdufa_vnda_2026-12-12"
GOAL_DAY = "2026-12-12"
GOAL_SRC = "https://www.sec.gov/Archives/edgar/data/1347178/000162828026053308/vnda8-k852026exhibit991.htm"
IND = "Generalized pustular psoriasis (GPP)"
DRUG = "Quimilza (imsidolimab)"

ap = argparse.ArgumentParser()
ap.add_argument("--outcome", required=True, choices=["Approved", "CRL"])
ap.add_argument("--day", required=True)
ap.add_argument("--src", required=True)
ap.add_argument("--label", required=True)
ap.add_argument("--quote", required=True)
ap.add_argument("--detail", default="")
a = ap.parse_args()
dt.date.fromisoformat(a.day)
assert a.src.startswith("https://"), "source must be the https URL the release was read at"
DAY, SLUG = a.day, f"VNDA-{a.day}"
PAGE_URL = f"/fda-decision/{SLUG}"
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def mdy(s):
    d = dt.date.fromisoformat(s)
    return f"{d.strftime('%B')} {d.day}, {d.year}"


gap = (dt.date.fromisoformat(GOAL_DAY) - dt.date.fromisoformat(DAY)).days
when = ("on the December 12, 2026 goal date Vanda disclosed" if gap == 0 else
        f"{gap} day{'s' if gap != 1 else ''} before the December 12, 2026 goal date Vanda disclosed" if gap > 0 else
        f"{-gap} day{'s' if gap != -1 else ''} after the December 12, 2026 goal date Vanda disclosed")
appr = a.outcome == "Approved"
act = ("the FDA approved Quimilza (imsidolimab) for generalized pustular psoriasis (GPP)" if appr else
       "the FDA issued a complete response letter for its imsidolimab (Quimilza) BLA in generalized pustular psoriasis")
lead = f"Vanda Pharmaceuticals announced on {mdy(DAY)} that {act}"
detail = (" " + html.escape(a.detail.strip())) if a.detail.strip() else ""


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
r = next(x for x in rows if x["id"] == RID)
assert r.get("dp") == "day" and r.get("d") == GOAL_DAY, "goal date changed; re-verify before publishing"
r.update({"st": "Decided", "oc": a.outcome, "dcd": DAY, "url": PAGE_URL, "ua": NOW})
d = r.setdefault("_d", {})
d.update({
    "brand": "Quimilza", "inn": "imsidolimab",
    "decision_source": a.label, "decision_source_url": a.src, "decision_date_unsourced": True,
    "decision_quote": a.quote,
    "decision_note": (f"Vanda announced the {'approval' if appr else 'complete response letter'} on {mdy(DAY)}, "
                      f"{when}. The FDA's own record of the action day was not read when this row was updated, so no "
                      f"early or late margin is published yet."),
    "announcement": a.label, "announcement_url": a.src,
    "seo_desc": (f"Vanda announced {dt.date.fromisoformat(DAY).strftime('%b')} {dt.date.fromisoformat(DAY).day}, "
                 f"{DAY[:4]} that the FDA " + ("approved Quimilza (imsidolimab) for generalized pustular psoriasis "
                 "(GPP). Source: Vanda's release." if appr else "issued a complete response letter for Quimilza "
                 "(imsidolimab) in GPP. Source: Vanda's release.")),
})
io.open(P, "w", encoding="utf-8").write(src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:])
print(f"  {RID}: Decided / {a.outcome}, announced {DAY} -> {PAGE_URL} (FDA day not read; no margin yet)")

if appr:
    c = jload("_drug_approvals_confirmed.json")
    if not any(x.get("slug") == "imsidolimab" and x.get("date") == DAY for x in c["approvals"]):
        c["approvals"].append({"slug": "imsidolimab", "date": DAY, "brand": "Quimilza", "source": a.src})
    jsave("_drug_approvals_confirmed.json", c)

faq = jload("_decision_extra_faq.json", {})
same = "the same day as that goal date" if gap == 0 else when.replace(" Vanda disclosed", "")
# The page builder's own FAQ already answers "Was it approved?"; these add only what it does not.
faq[SLUG] = [
    ["When was the imsidolimab PDUFA date?",
     f"Vanda disclosed a PDUFA target action date of December 12, 2026 (8-K, August 5, 2026). Vanda announced the "
     f"decision on {mdy(DAY)}, {same}."],
    ["Who developed imsidolimab?",
     "Imsidolimab (formerly ANB019) is an IL-36 receptor antagonist first developed by AnaptysBio; Vanda holds an "
     "exclusive global license to develop and commercialize it."]]
jsave("_decision_extra_faq.json", faq)

SPEC = {
    "ticker": "VNDA", "date": DAY, "outcome": a.outcome, "no_prices": True,
    "drug": DRUG, "indication": IND, "company": "Vanda Pharmaceuticals", "cap": "Micro",
    "headline": f"{lead}.",
    "h1": (f'Quimilza (imsidolimab) <span class="g">{"FDA approval" if appr else "complete response letter"} for GPP'
           f'</span>: announced {dt.date.fromisoformat(DAY).strftime("%b")} {dt.date.fromisoformat(DAY).day}, '
           f'{DAY[:4]}'),
    "pdufa_note": (f'{lead} (<a href="{a.src}" {A}>{html.escape(a.label)}</a>). Vanda had disclosed a PDUFA target '
                   f'action date of December 12, 2026 (<a href="{GOAL_SRC}" {A}>Vanda 8-K, August 5, 2026</a>), so the '
                   f'announcement came {when.replace(" Vanda disclosed", "")}. The FDA\'s own record of the action day '
                   f'had not been read when this page was published, so no early or late margin is given yet.{detail}'),
    "source": a.src, "source_label": a.label,
}
jsave(f"decision_pages_{DAY.replace('-', '_')}_vnda.json", [SPEC])
import build_decision_page as bdp  # noqa: E402
bdp.build(SPEC, json.load(open(os.path.join(HERE, "_chart_pxcache.json"))))
print(f"  built {PAGE_URL}; ledger + FAQ + spec written. Next: run the decision fixers in CI order, red team, PR.")
