# -*- coding: utf-8 -*-
"""apply_1206_stockholm_pdufas.py -- two December 2026 goal dates from sponsors listed on Nasdaq Stockholm.

Found by the December PDUFA sweep of 2026-12-06. Both companies list on Nasdaq Stockholm and file nothing with the
SEC; each also trades in the US over the counter. The rows carry the US OTC symbol (letters only, as every ticker on
the site is, and the same pattern as MKKGY or SCNLF) and `_d.listing` names the primary listing, so nobody takes the
symbol for a US exchange listing. The bare Stockholm symbol CAMX is a different US security (an NYSE Arca ETF), so it
is never used as a ticker here.

HNSBF  Hansa Biopharma AB (Nasdaq Stockholm: HNSA). Company release, Lund, 4 March 2026: the previously accepted
       BLA for imlifidase "has been assigned a Prescription Drug User Fee Act (PDUFA) action date of December 19,
       2026"; "If approved, imlifidase will be the first treatment to address highly sensitized patients awaiting
       kidney transplantation." Still Dec 19 in Hansa's Q3 report (Nov 11, 2026) and at Jefferies (Nov 17, 2026).
CAMRF  Camurus AB (Nasdaq Stockholm: CAMX). Company release, Lund, 17 July 2026: the FDA accepted the resubmission
       of the NDA for CAM2029 (octreotide) "for the treatment of patients with acromegaly"; "The FDA has assigned a
       Prescription Drug User Fee Act (PDUFA) target action date of 18 December 2026." The resubmission follows the
       CRL of 10 June 2026. Restated in the Q3 interim report (5 Nov 2026). On its Q3 audiocast the CEO said adding
       the US secondary manufacturing site "would be considered a major amendment", which "can extend the review
       goal date by three months"; no extension had been announced as of 2026-12-06.
US OTC symbols and market-cap tiers: FMP quotes, 2026-12-06 (HNSBF ~$0.33B Small; CAMRF ~$4.3B Mid; the Stockholm
quotes give the same tiers). Also adds both dates to the homepage slate (api/data.js). Facts only; not investment
advice. Idempotent.
"""
import datetime as dt
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
DATAJS = os.path.join(HERE, "pdufa_site_src", "api", "data.js")
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

NEW = [
    dict(id="pdufa_hnsbf_2026-12-19", t="HNSBF", company="Hansa Biopharma AB", short="Hansa Biopharma",
         d="2026-12-19", name="Imlifidase - kidney transplant desensitization (BLA)", ta="Nephrology", cap="Small",
         slug="HNSBF-imlifidase",
         ind="Highly sensitized patients awaiting kidney transplantation",
         listing="Nasdaq Stockholm: HNSA (primary listing); US over the counter: HNSBF",
         application="BLA",
         source="Hansa Biopharma press release 2026-03-04",
         source_url="https://www.hansabiopharma.com/files/Main/1219/4317024/2026-03-04-bla-fda-pdufa-dec-imlifidase-pr-eng-final.pdf",
         quote="has been assigned a Prescription Drug User Fee Act (PDUFA) action date of December 19, 2026",
         note="Release (Lund, 4 March 2026): the PDUFA action date applies to the previously accepted BLA for "
              "imlifidase. The release gives the listing as Nasdaq Stockholm: HNSA. The date is restated in Hansa's "
              "Q3 2026 report (11 Nov 2026). Found 2026-12-06 by the December PDUFA sweep."),
    dict(id="pdufa_camrf_2026-12-18", t="CAMRF", company="Camurus AB", short="Camurus",
         d="2026-12-18", name="CAM2029 (octreotide) - acromegaly (NDA resubmission)", ta="Endocrinology / Metabolic",
         cap="Mid", slug="CAMRF-cam2029-acromegaly",
         ind="Acromegaly",
         listing="Nasdaq Stockholm: CAMX (primary listing); US over the counter: CAMRF",
         application="NDA (resubmission after a June 10, 2026 CRL)",
         source="Camurus press release 2026-07-17",
         source_url="https://www.camurus.com/media/press-releases/2026/camurus-nda-resubmission-for-cam2029-in-acromegaly-accepted-for-review-by-the-us-fda/",
         quote="The FDA has assigned a Prescription Drug User Fee Act (PDUFA) target action date of 18 December 2026.",
         note="Release (Lund, 17 July 2026): the FDA accepted the resubmitted NDA for CAM2029 (octreotide) for the "
              "treatment of patients with acromegaly; the resubmission follows the CRL of 10 June 2026. Restated in "
              "the Q3 2026 interim report (5 Nov 2026). On the Q3 audiocast Camurus said adding its US secondary "
              "manufacturing site would be a major amendment, which can extend the goal date by three months; no "
              "extension announced as of 2026-12-06. Found 2026-12-06 by the December PDUFA sweep."),
]

src = io.open(DATASET, encoding="utf-8").read()
i, j = src.index("["), src.rindex("]") + 1
rows = json.loads(src[i:j])
assert json.dumps(rows, indent=1, ensure_ascii=False) == src[i:j], "dataset is not in canonical form"
for n in NEW:
    if any(r["id"] == n["id"] for r in rows):
        print(f"  = {n['id']} already on file")
        continue
    row = {"id": n["id"], "t": n["t"], "company": n["company"], "d": n["d"], "dp": "day", "name": n["name"],
           "type": "PDUFA", "ta": n["ta"], "cap": n["cap"], "st": "Upcoming", "ua": NOW, "url": f"/pdufa/{n['slug']}",
           "_d": {"indication": n["ind"], "event_slug": n["slug"], "application": n["application"],
                  "listing": n["listing"], "source": n["source"], "source_url": n["source_url"],
                  "source_quote": n["quote"], "source_note": n["note"]}}
    k = max((x for x, r in enumerate(rows) if str(r.get("d") or "") <= n["d"] and r.get("type") == "PDUFA"),
            default=len(rows) - 1)
    rows.insert(k + 1, row)
    print(f"  + {n['id']}")
io.open(DATASET, "w", encoding="utf-8").write(src[:i] + json.dumps(rows, indent=1, ensure_ascii=False) + src[j:])

s_ = io.open(DATAJS, encoding="utf-8").read()
k = s_.find("const SLATE=") + len("const SLATE=")
slate, end = json.JSONDecoder().raw_decode(s_[k:])
for n in NEW:
    if any(c.get("ticker") == n["t"] and c.get("date") == n["d"] for c in slate["catalysts"]):
        continue
    slate["catalysts"].append({"ticker": n["t"], "name": n["short"], "date": n["d"],
                               "t_minus": (dt.date.fromisoformat(n["d"]) - dt.date.today()).days,
                               "drug": n["name"], "indication": n["ind"], "price": None, "mcap": None,
                               "cap": n["cap"], "adv": None, "cash_months": None})
    print(f"  + slate {n['t']} {n['d']}")
slate["catalysts"].sort(key=lambda c: str(c.get("date") or "9999"))
io.open(DATAJS, "w", encoding="utf-8").write(s_[:k] + json.dumps(slate, ensure_ascii=False, separators=(",", ":")) + s_[k + end:])
