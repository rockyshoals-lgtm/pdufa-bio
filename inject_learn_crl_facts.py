"""Put the FDA's own CRL counts on /learn/what-is-a-crl.

2026-12-24 (SEO thread, OMW round 4): Google recrawled /learn/what-is-a-crl on Dec 16 and left it "Crawled - currently
not indexed". The page was a generic explainer: three reason labels, an unsourced claim that manufacturing CRLs are
"the most fixable" and efficacy ones "the hardest", and a line on how stocks trade after a CRL. Every AI answer to the
tracked CRL questions cited a page with counts instead (openFDA's CRL pages, CRL datasets). The counts are ours already,
on /crl/facts. This script quotes them from _crl_facts_summary.json (written by build_crl_facts.py from the same files,
so the two pages can never disagree), drops the two unsourced lines, and answers the FAQ from the counts.
Idempotent: the data block and the FAQ sit between markers and are rewritten in place.
"""
import html, io, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(HERE, "pdufa_site_src", "learn", "what-is-a-crl", "index.html")
SUMM = os.path.join(HERE, "_crl_facts_summary.json")
MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def day(iso):
    y, m, d = (int(x) for x in iso.split("-"))
    return f"{MON[m - 1]} {d}, {y}"


def r(x):
    return int(float(x) + 0.5)


WHAT = {  # plain words for each section heading family the CRL facts page counts
    "Product quality or CMC": "chemistry, manufacturing and controls of the product",
    "Facility inspections": "inspections of the plants the application names, contract manufacturers included",
    "Clinical or statistical": "whether the trial data show the drug works and is safe enough",
    "Clinical pharmacology": "dosing, drug levels in the body and interactions",
    "Nonclinical": "animal and laboratory studies",
    "Human factors or device": "the device, or how patients and caregivers use the product",
    "REMS": "the risk evaluation and mitigation strategy",
}


def main():
    if not (os.path.exists(PAGE) and os.path.exists(SUMM)):
        print("inject_learn_crl_facts: page or summary missing, nothing done")
        return 0
    S = json.load(io.open(SUMM, encoding="utf-8"))
    h = io.open(PAGE, encoding="utf-8").read()
    # 2026-12-24 red team: sections by count, highest first (ties keep the CRL facts page's order)
    fam = sorted(S["families"], key=lambda nc: -nc[1])
    by = S["by_year"]
    last3 = [y for y in sorted(by)][-3:]
    yrs = ", ".join(f"{by[y]} dated {y}" for y in last3[:-1]) + f" and {by[last3[-1]]} dated {last3[-1]}"
    top = fam[0]
    _f = [f"{n.lower() if n != 'REMS' else n} ({c})" for n, c in fam[1:4]]
    fam_s = esc(", ".join(_f[:-1]) + f" and {_f[-1]}" if len(_f) > 1 else "".join(_f))
    asof = day(S["as_of"])

    block = (
        "<!--LCRL:B--><h2>What the FDA's released letters show</h2>"
        f"<p class='sub'>The FDA has released {S['n_crl']} Complete Response Letters, dated {S['year_first']} to "
        f"{S['year_last']}, under its CRL transparency program (openFDA, last updated {asof}): {yrs}. "
        f"Counts from those letters, each reproducible from the FDA's files on <a href='/crl/facts'>CRL facts</a>:</p>"
        "<div class='card'>"
        f"<div class='kv'><span>Most named section</span><b>{esc(top[0])}: {top[1]} of the {S['with_heading']} "
        f"letters dated 2024 or later whose deficiency headings we can read</b></div>"
        f"<div class='kv'><span>Next most named</span><b>{fam_s}</b></div>"
        f"<div class='kv'><span>More than one CRL</span><b>{S['multi_crl_apps']} applications have two or more letters in "
        f"the release; {S['multi_crl_apps_3plus']} have three or more</b></div>"
        f"<div class='kv'><span>Letter to approval</span><b>median {r(S['nda_gap_median_days'])} days for "
        f"{S['nda_gap_n']} original NDAs later listed in the Orange Book (middle half {r(S['nda_gap_q1'])} to "
        f"{r(S['nda_gap_q3'])} days)</b></div></div>"
        "<p class='sub'>Section headings are the letter's own words, read from each PDF's text layer; a letter can name "
        "several. The time to approval counts only applications the Orange Book later lists as approved, so it says how "
        "long the road back took for those that made it, not how many do. Sources: the FDA's "
        "<a href='https://open.fda.gov/apis/transparency/completeresponseletters/'>CRL release on openFDA</a>; "
        "the resubmission review goals (Class 1, two months; Class 2, six months) are in the FDA's "
        "<a href='https://www.fda.gov/media/151712/download'>PDUFA VII commitment letter</a>.</p><!--LCRL:E-->")

    qa = [
        ("Is a CRL a rejection?",
         "Not permanently. A CRL says the drug is not approved as submitted and lists what must be fixed; the company "
         "can resubmit. A Class 1 resubmission carries a two-month FDA review goal and a Class 2 resubmission six months."),
        ("What are the most common CRL reasons?",
         f"In the FDA's own section headings, {top[0].lower().replace('cmc', 'CMC')} (chemistry, manufacturing and "
         f"controls) is the most named: {top[1]} of the {S['with_heading']} letters dated 2024 or later whose headings "
         f"can be read, then {fam_s}. A letter can name several sections."),
        ("How many CRLs has the FDA released?",
         f"{S['n_crl']} Complete Response Letters dated {S['year_first']} to {S['year_last']}, in the FDA's CRL "
         f"transparency release on openFDA (last updated {asof}): {yrs}."),
        ("How long after a CRL is a drug approved?",
         f"For {S['nda_gap_n']} original NDAs the Orange Book later lists as approved, the median from the last released "
         f"CRL to approval was {r(S['nda_gap_median_days'])} days; the middle half ran {r(S['nda_gap_q1'])} to "
         f"{r(S['nda_gap_q3'])} days, and {S['nda_gap_buckets'].get('under 1 year', 0)} came within a year. "
         f"Applications never approved are not in that count."),
    ]
    faq_html = "<!--LCRLFAQ:B--><h2>FAQ</h2>" + "".join(
        f'<div class="card"><b>{esc(q)}</b><div class="sub" style="margin-top:6px">{esc(a)}</div></div>' for q, a in qa
    ) + "<!--LCRLFAQ:E-->"

    n0 = len(h)
    # 1. the data block, in place of the unsourced "most fixable / hardest" line (first run) or of itself
    # The hand-written "Common CRL reasons" card listed efficacy, safety, then manufacturing; the letters name
    # manufacturing most. It now lists the sections the letters' own headings name, by count, highest first.
    rows = "".join(f"<div class='kv'><span>{esc(n)}</span><b>{c} of {S['with_heading']} letters"
                   + (f": {esc(WHAT[n])}" if n in WHAT else "") + "</b></div>" for n, c in fam)
    reasons = ("<!--LCRLR:B--><h2>Common CRL reasons</h2><p class='sub'>The sections the FDA's own deficiency headings name "
               f"in the {S['with_heading']} released letters dated 2024 or later whose headings can be read, most named "
               "first. A letter can name several.</p><div class='card'>" + rows + "</div><!--LCRLR:E-->")
    if "<!--LCRLR:B-->" in h:
        h = re.sub(r"<!--LCRLR:B-->.*?<!--LCRLR:E-->", lambda m: reasons, h, count=1, flags=re.S)
    else:
        h, k = re.subn(r"<h2>Common CRL reasons</h2><div class='card'>(?:<div class='kv'>.*?</div>)+</div>",
                       lambda m: reasons, h, count=1, flags=re.S)
        if not k:
            print("inject_learn_crl_facts: Common CRL reasons card not found; left as is")
    if "<!--LCRL:B-->" in h:
        h = re.sub(r"<!--LCRL:B-->.*?<!--LCRL:E-->", lambda m: block, h, count=1, flags=re.S)
    else:
        h, k = re.subn(r"<p class='sub'>Manufacturing/CMC and inspection CRLs are often the most <i>fixable</i>;.*?</p>",
                       lambda m: block, h, count=1, flags=re.S)
        if not k:
            print("inject_learn_crl_facts: anchor not found, page left as is"); return 1
    # 2. trading commentary is not a fact about the letter
    h = h.replace(" Stocks often crash on a CRL, then trade the run-up into the resubmission: the 'fallen-angel' "
                  "pattern.", "")
    # 3. the FAQ, on the page and in its FAQPage block
    if "<!--LCRLFAQ:B-->" in h:
        h = re.sub(r"<!--LCRLFAQ:B-->.*?<!--LCRLFAQ:E-->", lambda m: faq_html, h, count=1, flags=re.S)
    else:
        h = re.sub(r'<h2>FAQ</h2>(?:<div class="card"><b>.*?</b><div class="sub" style="margin-top:6px">.*?</div></div>)+',
                   lambda m: faq_html, h, count=1, flags=re.S)

    def ld(m):
        j = json.loads(m.group(1))
        for g in j.get("@graph", []):
            if g.get("@type") == "FAQPage":
                g["mainEntity"] = [{"@type": "Question", "name": q,
                                    "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qa]
        return ('<script type="application/ld+json">' + json.dumps(j, ensure_ascii=False, separators=(",", ":"))
                .replace("</", "<\\/") + "</script>")
    h = re.sub(r'<script type="application/ld\+json">(\{[^<]*"FAQPage"[^<]*\})</script>', ld, h, count=1)
    # 4. a description that says what the page holds
    desc = (f"A Complete Response Letter (CRL) is the FDA's notice it won't approve an application as submitted. "
            f"What {S['n_crl']} FDA-released CRLs cite, and how long approval took.")
    h = re.sub(r'(<meta name="description" content=")[^"]*(")', lambda m: m.group(1) + esc(desc) + m.group(2), h, count=1)
    h = re.sub(r'(<meta property="og:description" content=")[^"]*(")', lambda m: m.group(1) + esc(desc) + m.group(2), h,
               count=1)
    io.open(PAGE, "w", encoding="utf-8").write(h)
    print(f"/learn/what-is-a-crl: {S['n_crl']} CRLs, {S['with_heading']} with headings, FAQ {len(qa)} ({n0} -> {len(h)} bytes)")
    return 0


def esc(s):
    return html.escape(str(s), quote=True)


if __name__ == "__main__":
    sys.exit(main())
