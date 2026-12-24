# -*- coding: utf-8 -*-
"""apply_1224zf_conditions_867.py -- three more decision pages name the condition their FDA action approved.

OMW 2026-12-24 (Eastern). Same sweep as the approval-day pages on this branch (same-company approvals within about 30
days, and biosimilar pages). Each was read at its source on 2026-12-24 (ET):

  JNJ-2025-09-29  Tremfya, BLA 761061 S-028 and S-029 (letter signed 09/26/2025): pediatric patients 6 years and older
      weighing at least 40 kg, with moderate-to-severe plaque psoriasis (S-028) or active psoriatic arthritis (S-029).
      The page said "Severe plaque psoriasis (PsO)", the adult approval of 2017.
  TEVA-2025-05-05, ALVO-2025-05-05  Selarsdi: the April 30, 2025 action designated Selarsdi interchangeable with
      Stelara for all its presentations and indications (Teva and Alvotech release, May 5, 2025). The pages listed
      only psoriatic arthritis and plaque psoriasis.
  ANIP-2025-01-02  Prucalopride tablets, ANDA 218492: a generic of Motegrity (chronic idiopathic constipation in
      adults), not a biosimilar. The page said "(RLD) Motegrity Biosimilar".

Idempotent. Facts only, not investment advice.
"""
import io, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
DAY = "2026-12-24"


def run(FIX):
    corr_p = os.path.join(HERE, "_corrections.json")
    corr = json.load(io.open(corr_p, encoding="utf-8"))
    have = {(e.get("page"), e.get("was")) for e in corr["entries"]}
    np_ = nc = 0
    for slug, (old, new, src, why) in FIX.items():
        p = os.path.join(SITE, "fda-decision", slug, "index.html")
        doc = io.open(p, encoding="utf-8").read()
        out = doc
        for o in (old, old.replace("'", "&#x27;"), old.replace("'", "&#39;"), old.replace("+", "&#43;")):
            out = out.replace(o, new)
        if old in out:
            raise SystemExit(f"{slug}: old text still present")
        if out != doc:
            io.open(p, "w", encoding="utf-8", newline="").write(out)
            np_ += 1
        assert new in out, slug
        page = f"/fda-decision/{slug}"
        was = f'Its indication read "{old}".'
        if (page, was) not in have:
            corr["entries"].append({"date": DAY, "page": page, "was": was,
                                    "now": f'It reads "{new}". {why}', "source": src})
            nc += 1
    if nc:
        io.open(corr_p, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
    print(f"done: {np_} page(s), {nc} correction(s)")


SEL = "https://investors.alvotech.com/news-releases/news-release-details/teva-and-alvotech-announce-fda-approval-interchangeability"
FIX = {
    "JNJ-2025-09-29": ("Severe plaque psoriasis (PsO)",
                       "Children 6 and older weighing at least 40 kg: moderate-to-severe plaque psoriasis and active psoriatic arthritis",
                       "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2025/761061Orig1s028s029ltr.pdf",
                       "The FDA's letter for BLA 761061 S-028 and S-029 extends Tremfya to pediatric patients 6 years "
                       "and older who weigh at least 40 kg, for plaque psoriasis and psoriatic arthritis."),
    "TEVA-2025-05-05": ("Adults and pediatric psoriatic arthritis and plaque psoriasis",
                        "Interchangeable with Stelara: plaque psoriasis and psoriatic arthritis (adults and children 6 and older), Crohn's disease and ulcerative colitis (adults)",
                        SEL,
                        "The April 30, 2025 action made Selarsdi interchangeable with Stelara for all of Stelara's "
                        "presentations and indications, as Teva and Alvotech announced on May 5, 2025."),
    "ANIP-2025-01-02": ("(RLD) Motegrity Biosimilar",
                        "Chronic idiopathic constipation in adults (generic of Motegrity)",
                        "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2025/218492Orig1s000TAltr.pdf",
                        "Prucalopride tablets (ANDA 218492) are a generic of Motegrity, which treats chronic idiopathic "
                        "constipation in adults; a generic drug is not a biosimilar."),
}
FIX["ALVO-2025-05-05"] = FIX["TEVA-2025-05-05"]

if __name__ == "__main__":
    sys.exit(run(FIX))
