"""2026-12-24 (OMW): drug pages dated a CRL by the sponsor's announcement where the FDA's letter has another day.

build_drug_pages.py took the FDA's own action day only for approvals (dataset rows) and only from
_fda_action_archive.json (archive pages). A CRL fell back to the day the sponsor announced it, and two archive CRLs
with no archive entry did too, though each decision page cites the FDA's letter. Each letter date below was read in
openFDA's CRL corpus (CRL_corpus_openFDA_2026-12-18.json, field letter_date).

Where no FDA record of the action day exists, the drug page's "Has it been approved?" answer said the FDA issued the
letter on the announcement day; it now says the letter was announced that day.

This script only writes the /corrections entries (idempotent). The pages come from build_drug_pages.py.
"""
import io, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402  (RULE 1)

DAY = eastern_today().isoformat()
CORR = os.path.join(HERE, "_corrections.json")

LETTERS = [  # (drug page, drug, sponsor, shown, FDA letter day, application, openFDA file)
    ("anaphylm", "Anaphylm (dibutepinephrine)", "Aquestive", "February 2, 2026", "January 30, 2026", "NDA 219870",
     "CRL_NDA219870_20260130.pdf"),
    ("ctx-1301", "CTx-1301", "Cingulate", "June 2, 2026", "May 29, 2026", "NDA 220283",
     "CRL_NDA220283_20260529_Redacted.pdf"),
    ("cytisinicline", "Cytisinicline", "Achieve Life Sciences", "June 22, 2026", "June 20, 2026", "NDA 218995",
     "CRL_NDA218995_20260620_Redacted.pdf"),
    ("ivonescimab", "Ivonescimab", "Summit Therapeutics", "November 15, 2026", "November 13, 2026", "BLA 761524",
     "CRL_BLA761524_20261113.pdf"),
    ("oxylanthanum-carbonate", "Oxylanthanum carbonate", "Unicycive", "June 30, 2026", "June 29, 2026", "NDA 218607",
     "CRL_NDA218607_20260629.pdf"),
    ("relutrigine", "Relutrigine", "Praxis", "December 15, 2026", "December 14, 2026", "NDA 221226",
     "CRL_NDA221226_20261214.pdf"),
]
ANNOUNCED = [  # (drug page, drug, announcement day, decision page)
    ("columvi", "Columvi (glofitamab-gxbm)", "July 18, 2025", "/fda-decision/RHHBY-2025-07-18"),
    ("glofitamab", "Glofitamab", "July 18, 2025", "/fda-decision/RHHBY-2025-07-18"),
    ("imlifidase", "Imlifidase", "December 18, 2026", "/fda-decision/HNSBF-2026-12-18"),
    ("imsidolimab", "Imsidolimab", "December 11, 2026", "/fda-decision/VNDA-2026-12-11"),
    ("cam2029", "CAM2029 (octreotide)", "December 18, 2026", "/fda-decision/CAMRF-2026-12-18"),
]


def entries():
    out = []
    for slug, drug, who, shown, fda, app, f in LETTERS:
        out.append({"date": DAY, "page": f"/drug/{slug}",
                    "was": f"Dated the FDA's Complete Response Letter for {drug} {shown}, the day {who} announced it, "
                           f"and said the FDA issued the letter that day.",
                    "now": f"The FDA's letter ({app}) is dated {fda}. The page gives that day, with {who}'s "
                           f"announcement on {shown} beside it.",
                    "source": f"https://download.open.fda.gov/crl/{f}"})
    for slug, drug, ann, dp in ANNOUNCED:
        out.append({"date": DAY, "page": f"/drug/{slug}",
                    "was": f"The answer to \"Has {drug} been approved by the FDA?\" said the FDA issued a Complete "
                           f"Response Letter on {ann}.",
                    "now": f"{ann} is the day the letter was announced; the FDA's action day is not on a public FDA "
                           f"record. The answer and the decision row now say so.",
                    "source": f"https://www.pdufa.bio{dp}"})
    return out


def main():
    corr = json.load(io.open(CORR, encoding="utf-8"))
    have = {(e.get("page"), e.get("was")) for e in corr["entries"]}
    new = [e for e in entries() if (e["page"], e["was"]) not in have]
    corr["entries"].extend(new)
    if new:
        with io.open(CORR, "w", encoding="utf-8") as fh:
            json.dump(corr, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
    print(f"done: {len(new)} correction(s)")


if __name__ == "__main__":
    sys.exit(main())
