# -*- coding: utf-8 -*-
"""apply_1211c_passed_readouts_reported.py -- passed-window readouts the site called "no topline" though the sponsor
had already published results, each read by hand at the release and red-teamed 2026-12-11.

The daily matcher (resolve_past_readouts.py) reads press-release headlines only and did not tie these releases to the
rows (several put the result in a subheadline, a quarterly report or a congress release), so the rows kept saying
"No topline found as of 2026-12-10". Each fix below names the release read, its
date as printed (ET calendar date; RULE 1), and how it was tied to the row's own trial (NCT id or the registry's
acronym for that NCT id).

Where the release read is not the sponsor's first results release (an earlier one may exist), the row shows the
release read, which does report the result; "Sponsor release <date>" is that release's date, never claimed as the
first. Those rows get no readout_reported_manual.json entry, because that file drives a release-day price
reaction and the day would be wrong. Vanda's release came at 17:00 ET (after the close) and Zura's time of day was
not confirmed, so they get none either. A row already hand-reviewed on another day is left as it is.

The resolution is set by hand (reviewed=<date>), so the daily resolver keeps it. Idempotent. Facts only, not
investment advice.

    python apply_1211c_passed_readouts_reported.py [--dry-run]
"""
import argparse
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
MANUAL = os.path.join(HERE, "readout_reported_manual.json")
CORR = os.path.join(HERE, "_corrections.json")
DAY = "2026-12-11"

FIXES = [
    dict(id="readout_vnda_2026-12-15", t="VNDA", nct="NCT07221578", co="Vanda Pharmaceuticals Inc.", drug="VQW-765",
         date="2026-10-14", first=True, manual=False, outcome="negative",
         head="Vanda Pharmaceuticals Provides Update on VQW-765 Clinical Development Program",
         url="https://www.prnewswire.com/news-releases/vanda-pharmaceuticals-provides-update-on-vqw-765-clinical-"
             "development-program-302909083.html",
         quote="Phase III clinical study of VQW-765 in adults with social anxiety disorder did not meet its primary endpoint",
         match="the release text names Study 3201 (NCT07221578)",
         trial="Vanda's Phase III study of VQW-765 in social anxiety disorder (NCT07221578)",
         now="Vanda reported on October 14, 2026 that the study did not meet its primary endpoint.",
         src="Vanda Pharmaceuticals press release, Oct 14, 2026 (PR Newswire)"),
    dict(id="readout_bivi_2026-08-15", t="BIVI", nct="NCT06847191", co="BioVie Inc.", drug="bezisterim (NE3107)",
         date="2026-09-15", first=True, outcome="reported",
         head="BioVie Announces Topline Results from Phase 2 ADDRESS-LC Trial Evaluating Bezisterim for the Treatment "
              "of Neurological Symptoms Associated with Long COVID",
         url="https://bioviepharma.com/wp-content/uploads/2026/09/2026-09-15-Topline-Ph2-ADDRESS-LC-Results.pdf",
         quote="In this heterogenous ITT population, no individual endpoint reached statistical significance (p<0.05)",
         match="the release names NCT06847191 (ADDRESS-LC)",
         trial="BioVie's Phase 2 ADDRESS-LC study of bezisterim in long COVID (NCT06847191)",
         now="BioVie reported topline results on September 15, 2026: in the intent-to-treat population no individual "
             "endpoint reached statistical significance.",
         src="BioVie press release, Sep 15, 2026"),
    dict(id="readout_zura_2026-11-15", t="ZURA", nct="NCT06993610", co="Zura Bio Ltd", drug="tibulizumab (ZB-106)",
         date="2026-11-09", first=True, manual=False, outcome="negative",
         head="Zura Bio Provides Clinical Update on Phase 2 TibuSHIELD Study of Tibulizumab (ZB-106) in Hidradenitis "
              "Suppurativa",
         url="https://investors.zurabio.com/news-releases/news-release-details/zura-bio-provides-clinical-update-phase-2-"
             "tibushield-study",
         quote="did not meet its primary endpoint of percentage change from baseline in total abscess and inflammatory "
               "nodule (AN) count",
         match="TibuSHIELD is the registry acronym of NCT06993610 (Tibulizumab Skin Healing and Inflammation Evaluation "
               "for Lasting Defense), a randomized placebo-controlled Phase 2 in hidradenitis suppurativa",
         trial="Zura Bio's Phase 2 TibuSHIELD study of tibulizumab in hidradenitis suppurativa (NCT06993610)",
         now="Zura Bio reported on November 9, 2026 that the study did not meet its primary endpoint at either dose.",
         src="Zura Bio press release, Nov 9, 2026 (Business Wire)"),
    dict(id="readout_agmb_2026-09-15", t="AGMB", nct="NCT05843578", co="Agomab Therapeutics NV",
         drug="ontunisertib (AGMB-129)", date="2026-10-01", first=True, outcome="reported",
         head="Agomab Reports Positive Topline Data from STENOVA Open-Label Extension Study of Ontunisertib in "
              "Fibrostenosing Crohn's Disease",
         url="https://www.agomab.com/wp-content/uploads/2026/10/20261001_Ontunisertib-OLE-topline_FINAL.pdf",
         quote="announced positive results of the 48-week OLE portion of the Phase 2a STENOVA trial",
         match="STENOVA is the registry title of NCT05843578; its Part A (randomized, placebo-controlled) topline came "
               "Nov 17, 2025 and the open-label Part B, which ran to the registry's June 2026 primary completion, "
               "reported Oct 1, 2026",
         trial="Agomab's Phase 2a STENOVA study of ontunisertib in fibrostenosing Crohn's disease (NCT05843578)",
         now="Agomab reported the study's randomized part on November 17, 2025 and its 48-week open-label part on "
             "October 1, 2026.",
         src="Agomab press releases, Nov 17, 2025 and Oct 1, 2026"),
    dict(id="readout_sion_2026-07-15", t="SION", nct="NCT07108153", co="Sionna Therapeutics, Inc.", drug="SION-719",
         date="2026-09-14", first=False, outcome="negative",
         head="Sionna Therapeutics Announces Plans to Advance SION-451 + SION-2222 Dual Combination into Phase 2a "
              "Proof-of-Concept Trial",
         url="https://investors.sionnatx.com/news-releases/news-release-details/sionna-therapeutics-announces-plans-"
             "advance-sion-451-sion-2222",
         quote="the trial did not achieve its key activity endpoint, and Sionna is not advancing SION-719 as an add-on to SOC",
         match="the release names PreciSION CF Phase 2a (NCT07108153)",
         trial="Sionna's Phase 2a PreciSION CF study of SION-719 added to Trikafta (NCT07108153)",
         now="Sionna's September 14, 2026 release says the trial did not achieve its key activity endpoint.",
         src="Sionna Therapeutics press release, Sep 14, 2026 (GlobeNewswire)"),
    dict(id="readout_eypt_2026-08-15", t="EYPT", nct="NCT06668064", co="EyePoint, Inc.", drug="DURAVYU (EYP-1901)",
         date="2026-10-19", first=False, outcome="negative",
         head="EyePoint Announces Topline Results from LUCIA, the Second Pivotal Phase 3 Clinical Trial of DURAVYU in "
              "Wet AMD",
         url="https://investors.eyepoint.bio/news-releases/news-release-details/eyepoint-announces-topline-results-"
             "lucia-second-pivotal-phase-3",
         quote="LUGANO also did not meet the primary endpoint in its full dataset, despite demonstrating visual improvement",
         match="the release names LUGANO: NCT06668064",
         trial="EyePoint's Phase 3 LUGANO study of DURAVYU in wet AMD (NCT06668064)",
         now="EyePoint's October 19, 2026 release says LUGANO did not meet the primary endpoint in its full dataset.",
         src="EyePoint press release, Oct 19, 2026 (GlobeNewswire)"),
    dict(id="readout_eltx_2026-11-15", t="ELTX", nct="NCT05726864", co="Elicio Therapeutics, Inc.",
         drug="ELI-002 7P (camupepimut)", date="2026-10-23", first=False, outcome="negative",
         head="Elicio Therapeutics Presents Late-Breaking Phase 2 AMPLIFY-7P Results at ESMO Congress 2026 and "
              "Announces Simultaneous Publication in Nature Medicine",
         url="https://elicio.com/press_releases/elicio-therapeutics-presents-late-breaking-phase-2-amplify-7p-results-"
             "at-esmo-congress-2026-and-announces-simultaneous-publication-in-nature-medicine/",
         quote="did not meet its pre-specified primary disease-free survival",
         match="AMPLIFY-7P is the registry acronym of NCT05726864, whose Phase 2 part has the disease-free survival "
               "primary endpoint",
         trial="Elicio's Phase 2 AMPLIFY-7P study of ELI-002 7P in pancreatic cancer (NCT05726864)",
         now="Elicio's October 23, 2026 release says the study did not meet its primary disease-free survival "
             "endpoint in the intent-to-treat population.",
         src="Elicio Therapeutics press release, Oct 23, 2026 (GlobeNewswire)"),
    dict(id="readout_avir_2026-09-15", t="AVIR", nct="NCT06868264", co="Atea Pharmaceuticals, Inc.",
         drug="bemnifosbuvir-ruzasvir", date="2026-11-09", first=False, outcome="positive",
         head="Atea Pharmaceuticals Reports Third Quarter 2026 Financial Results and Provides Business Update",
         url="https://ir.ateapharma.com/news-releases/news-release-details/atea-pharmaceuticals-reports-third-quarter-"
             "2026-financial",
         quote="BEM/RZR demonstrated statistical non-inferiority compared to SOF/VEL in the modified intent-to-treat "
               "(mITT) population",
         match="the release names C-BEYOND (NCT06868264) and says its positive topline was announced in July 2026",
         trial="Atea's Phase 3 C-BEYOND study of bemnifosbuvir-ruzasvir in hepatitis C (NCT06868264)",
         now="Atea announced positive topline results in July 2026; the study met its primary endpoint. The row now "
             "links Atea's November 9, 2026 third-quarter report of those results.",
         src="Atea Pharmaceuticals third-quarter 2026 release, Nov 9, 2026 (GlobeNewswire)"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    by = {r["id"]: r for r in rows}
    man = json.load(io.open(MANUAL, encoding="utf-8"))
    corr = json.load(io.open(CORR, encoding="utf-8"))
    have_man = {m["id"] for m in man["reported"]}
    have_corr = {(e.get("date"), e.get("page"), e.get("was")) for e in corr["entries"]}
    n = 0
    for f in FIXES:
        row = by.get(f["id"])
        if not row:
            print(f"{f['id']}: not in dataset, skipped")
            continue
        d = row.setdefault("_d", {})
        prev = d.get("resolution") or {}
        if prev.get("reviewed") and prev.get("reviewed") != DAY:
            print(f"{f['id']}: already hand-reviewed {prev['reviewed']}, left as is")
            continue
        got = str((d.get("nct_id") or {}).get("nct") or "").upper()
        if got != f["nct"]:
            print(f"{f['id']}: row trial {got!r} is not {f['nct']}, skipped")
            continue
        basis = (f"read by hand {DAY}: the release says “{f['quote']}”; {f['match']}; the daily "
                 "headline matcher had not tied it to this row")
        if not f["first"]:
            basis += "; an earlier sponsor release on this result may exist, this is the release read"
        d["resolution"] = {"state": "sponsor_release", "date": f["date"], "headline": f["head"], "url": f["url"],
                           "checked": DAY, "reviewed": DAY, "basis": basis}
        if f["first"] and f.get("manual", True) and f["id"] not in have_man:
            man["reported"].append({"id": f["id"], "t": f["t"], "drug": f["drug"], "reported_date": f["date"],
                                    "outcome": f["outcome"],
                                    "summary": f"{f['co']} reported on {f['date']}: “{f['quote']}” "
                                               f"({f['nct']}; company press release).",
                                    "source_url": f["url"], "guided_window": "",
                                    "note": f"passed-window recheck {DAY}: the row said no topline; red-teamed against "
                                            "the release"})
        was = f"{f['trial']} was listed as a passed readout window with no topline found as of December 10, 2026."
        page = f"/ticker/{f['t']}"
        if (DAY, page, was) not in have_corr:
            corr["entries"].append({"date": DAY, "page": page, "was": was, "now": f["now"] if "The row now" in f["now"] else f["now"] + " The row now shows it.",
                                    "source": f["src"]})
        n += 1
        print(f"{f['id']}: sponsor_release {f['date']}")
    print(f"{n} rows")
    if a.dry_run:
        print("--dry-run: nothing written")
        return 0
    io.open(DATASET, "w", encoding="utf-8").write(src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    io.open(MANUAL, "w", encoding="utf-8").write(json.dumps(man, indent=1, ensure_ascii=False) + "\n")
    io.open(CORR, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
