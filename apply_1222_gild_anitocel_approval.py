# -*- coding: utf-8 -*-
"""apply_1222_gild_anitocel_approval.py -- posts the FDA accelerated approval of Kite/Gilead's ZENDDMYA
(anitocabtagene autoleucel, anito-cel) for relapsed or refractory multiple myeloma, FDA action day December 21, 2026.

Primary sources, each read itself:
  FDA, Cancer Approvals, "FDA grants accelerated approval to anitocabtagene autoleucel for relapsed or refractory
    multiple myeloma" (content current as of 12/22/2026; read 2026-12-22 21:13 UTC): "On December 21, 2026, the Food and
    Drug Administration granted accelerated approval to anitocabtagene autoleucel" (Zenddmya, Kite Pharma, Inc.) for
    adults with RRMM after at least three prior lines, including a proteasome inhibitor, an immunomodulatory agent and an
    anti-CD38 monoclonal antibody. Also listed on the FDA's Oncology/Hematologic Malignancies Approval Notifications
    table dated 12/21/2026 (read 2026-12-23 01:37 UTC). (The notice page's metadata carries 2026-12-18; its body and
    the table both say December 21, so the body is used.)
  Gilead release on its investor site, dated December 22, 2026: Gilead and Kite "today announced" the accelerated
    approval; "This indication is approved under accelerated approval based on overall response rate and durability of
    response."
  Goal date: Gilead and Kite Business Wire release of November 4, 2026 (already the row's source_url): "PDUFA target date
    of December 23, 2026". Day precision on both ends, so the margin is published: 2 days early.
Built with no_prices (FMP over its allowance). Facts only; not investment advice.
"""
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
RID = "pdufa_gild_2026-12-23"
GOAL_DAY = "2026-12-23"
DAY = "2026-12-21"        # FDA action day (FDA notice)
ANN_DAY = "2026-12-22"    # Gilead announcement day
SLUG = f"GILD-{DAY}"
PAGE_URL = f"/fda-decision/{SLUG}"
GILEAD = ("https://investors.gilead.com/news/news-details/2026/FDA-Approves-ZENDDMYA-anitocabtagene-autoleucel-or-anito-cel-"
       "a-Single-Infusion-CAR-T-Cell-Therapy-for-Relapsed-or-Refractory-Multiple-Myeloma/default.aspx")
GILEAD_LABEL = "Gilead release, December 22, 2026"
FDA = "https://www.fda.gov/drugs/cancer-approvals/fda-grants-accelerated-approval-anitocabtagene-autoleucel-relapsed-or-refractory-multiple-myeloma"
FDA_LABEL = "FDA accelerated approval notification, December 21, 2026 (Cancer Approvals)"
FDA_QUOTE = "On December 21, 2026, the Food and Drug Administration granted accelerated approval to anitocabtagene autoleucel"
QUOTE = "This indication is approved under accelerated approval based on overall response rate and durability of response."
GOAL_SRC = ("https://www.businesswire.com/news/home/20261104303376/en/Gilead-and-Kite-Advance-Leadership-With-New-Data-"
            "Across-Pipeline-and-Portfolio-at-ASH-2026/")
DRUG = "ZENDDMYA (anitocabtagene autoleucel, anito-cel)"
IND = ("relapsed or refractory multiple myeloma in adults after three or more prior lines of therapy, including a "
       "proteasome inhibitor, an immunomodulatory agent and an anti-CD38 monoclonal antibody")
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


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
assert r.get("dp") == "day" and r.get("d") == GOAL_DAY and r.get("st") == "Upcoming", "row changed; re-verify first"
r.update({"st": "Decided", "oc": "Approved", "dcd": DAY, "url": PAGE_URL, "ua": NOW})
d = r.setdefault("_d", {})
d.update({
    "inn": "anitocabtagene autoleucel", "brand": "ZENDDMYA",
    "indication": ("Adults with relapsed or refractory multiple myeloma after three or more prior lines of therapy, "
                   "including a proteasome inhibitor, an immunomodulatory agent and an anti-CD38 monoclonal antibody "
                   "(accelerated approval)"),
    "decision_source": FDA_LABEL, "decision_source_url": FDA,
    "fda_notice_title": "FDA grants accelerated approval to anitocabtagene autoleucel for relapsed or refractory multiple myeloma",
    "decision_quote": FDA_QUOTE,
    "decision_note": ("Accelerated approval on December 21, 2026, 2 days before the December 23, 2026 goal date (Gilead "
                      "and Kite, November 4, 2026). Gilead and Kite announced it on December 22, 2026."),
    "fda_action_date": DAY, "fda_action_source_url": FDA,
    "fda_action_record": "FDA accelerated approval notification, December 21, 2026 (Cancer Approvals)",
    "announcement": GILEAD_LABEL, "announcement_url": GILEAD,
    "seo_desc": ("FDA granted accelerated approval Dec 21, 2026 to ZENDDMYA (anito-cel) for relapsed or refractory "
                 "multiple myeloma after 3+ prior lines, 2 days before its goal date. Source: FDA."),
})
io.open(P, "w", encoding="utf-8").write(src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:])
print(f"  {RID}: Decided / Approved {DAY} (FDA day) -> {PAGE_URL}; goal {GOAL_DAY}, 2 days early")

faq = jload("_decision_extra_faq.json", {})
faq.pop("GILD-2026-12-22", None)
faq[SLUG] = [
    ["Was the anito-cel decision early?",
     "Yes, by 2 days. The FDA acted on December 21, 2026, per its own notification; the goal date was December 23, 2026, "
     "as Gilead and Kite stated on November 4, 2026. Gilead and Kite announced the approval on December 22, 2026."],
    ["Is ZENDDMYA a full or an accelerated approval?",
     "Accelerated. Per Gilead's release, the indication is approved under accelerated approval based on overall response "
     "rate and durability of response, and continued approval may be contingent upon verification and description of "
     "clinical benefit in a confirmatory trial."]]
jsave("_decision_extra_faq.json", faq)

lead = ("On December 21, 2026, the FDA granted accelerated approval to ZENDDMYA (anitocabtagene autoleucel, anito-cel; "
        "Kite Pharma, a Gilead company), a BCMA-directed CAR T-cell therapy, for " + IND)
SPEC = {
    "ticker": "GILD", "date": DAY, "outcome": "Approved", "no_prices": True,
    "drug": DRUG, "indication": "Relapsed or refractory multiple myeloma (4L+)", "company": "Gilead Sciences",
    "cap": "Large",
    "headline": f"{lead}.",
    "h1": ('ZENDDMYA (anito-cel) <span class="g">FDA accelerated approval for relapsed or refractory multiple myeloma'
           '</span>: Dec 21, 2026'),
    "pdufa_note": (f'{html.escape(lead)} (<a href="{FDA}" {A}>{FDA_LABEL}</a>). The goal date was December 23, 2026 '
                   f'(<a href="{GOAL_SRC}" {A}>Gilead and Kite release, November 4, 2026</a>), so the FDA acted 2 days '
                   f'early. Gilead and Kite announced the approval on December 22, 2026 (<a href="{GILEAD}" {A}>'
                   f'{GILEAD_LABEL}</a>): &ldquo;{html.escape(QUOTE)}&rdquo;'),
    "source": FDA, "source_label": FDA_LABEL,
}
jsave(f"decision_pages_{DAY.replace('-', '_')}_gild.json", [SPEC])
import build_decision_page as bdp  # noqa: E402
bdp.build(SPEC, json.load(open(os.path.join(HERE, "_chart_pxcache.json"))))
print(f"  built {PAGE_URL}; FAQ + spec written.")

# Leads of issue 797 (held since 2026-12-22T13:13:32Z UTC = 8:13 AM ET). The sponsor_feed lead is this approval, now
# published. The 8 drug_pages leads matched four other CAR-T pages only on the shared stem "autoleucel" (in STOP from
# this change on): Gilead's Dec 22 release and the FDA's Dec 21 notification table entry name anitocabtagene autoleucel
# and no other CAR-T.
ack = jload("_newswire_ack.json")
k = f"{RID}|{GILEAD}"
if k not in ack["acked"]:
    ack["acked"].append(k)
    ack.setdefault("reasons", {})[k] = (f"Published: ZENDDMYA (anito-cel) accelerated approval, FDA action day {DAY}, "
                                        f"{PAGE_URL} (FDA notification and Gilead release read).")
    jsave("_newswire_ack.json", ack)
da = jload("_drug_watch_ack.json")
have = {(x["slug"], x["source"]) for x in da["acks"]}
OTHER = {"arlocabtagene-autoleucel": "arlocabtagene autoleucel (arlo-cel, Bristol Myers Squibb)",
         "rapcabtagene-autoleucel": "rapcabtagene autoleucel (Novartis)",
         "ciltacabtagene-autoleucel": "ciltacabtagene autoleucel (Carvykti, Legend Biotech)",
         "obecabtagene-autoleucel": "obecabtagene autoleucel (Aucatzyl, Autolus)"}
for slug, who in OTHER.items():
    for source, what in (("sponsor:GILD:2026-12-22", "Gilead's Dec 22, 2026 release on ZENDDMYA (anitocabtagene autoleucel)"),
                         ("fda-oncology-notifications", "the FDA's oncology approval notifications entry of 12/21/2026 "
                          "(anitocabtagene autoleucel)")):
        if (slug, source) in have:
            continue
        da["acks"].append({"slug": slug, "source": source, "acked": ANN_DAY, "reason": (
            f"Not this drug: {what} matched /drug/{slug} only on the shared CAR-T stem 'autoleucel', now in STOP. It "
            f"announces no FDA action on {who}. The real lead, anito-cel, is published as {PAGE_URL}. Acked 2026-12-23.")})
        print("  acked", slug, source)
jsave("_drug_watch_ack.json", da)
