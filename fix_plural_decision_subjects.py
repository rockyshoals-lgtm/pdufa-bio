# -*- coding: utf-8 -*-
"""fix_plural_decision_subjects.py -- verb agreement on decision pages that record two drugs.

2026-12-12 red team (JNJ-2026-12-10, TECVAYLI and TALVEY): the decision-page builders write one drug as the subject
("{drug} was approved ...", "{drug} is a {company} ({TK}) program."), so a page that records two approvals on one day
read "TECVAYLI (teclistamab-cqyv) and TALVEY (talquetamab-tgvs) was approved". The builders key a page on one
(ticker, day) slug, so two same-day approvals share a page; this pass, run after every decision-page writer, fixes the
verb on the pages listed in _decision_plural_subjects.json ({slug: subject}). Idempotent; touches nothing else.

The fact-first lede keeps the singular sentence the lede guard reads ("{Drug} was approved by the FDA on {date}"):
"TECVAYLI (...) was approved by the FDA on December 10, 2026, as was TALVEY (...), for ...". Both drugs, one FDA day.
"""
B, E = "<!--FACTLEDE:BEGIN-->", "<!--FACTLEDE:END-->"


def fix_lede(doc, subj):
    """split a two-drug subject in the fact-first lede into "A was approved by the FDA on D, as was B,"."""
    if " and " not in subj:
        return doc
    first, rest = subj.split(" and ", 1)
    i, j = doc.find(B), doc.find(E)
    if i == -1 or j < i:
        return doc
    block = doc[i:j]
    s_esc, f_esc, r_esc = (html.escape(x, quote=False) for x in (subj, first, rest))
    pat = re.compile(re.escape(s_esc) + r" (?:was|were) approved by the FDA on ([A-Z][a-z]+ \d{1,2}, \d{4})")
    block = pat.sub(lambda m: f"{f_esc} was approved by the FDA on {m.group(1)}, as was {r_esc},", block, count=1)
    return doc[:i] + block + doc[j:]
import html, io, json, os, re, sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src", "fda-decision")
CFG = os.path.join(HERE, "_decision_plural_subjects.json")


def forms(s):
    """the subject as it can appear: raw (JSON-LD), HTML-escaped, and JSON-escaped."""
    out = {s, html.escape(s, quote=False), html.escape(s, quote=True), json.dumps(s, ensure_ascii=False)[1:-1]}
    return sorted(out, key=len, reverse=True)


def main():
    cfg = json.load(io.open(CFG, encoding="utf-8")) if os.path.exists(CFG) else {}
    for slug, subj in cfg.items():
        if slug.startswith("_"):
            continue
        p = os.path.join(SITE, slug, "index.html")
        if not os.path.exists(p):
            print(f"  {slug}: no page, skipped")
            continue
        doc = io.open(p, encoding="utf-8").read()
        new = fix_lede(doc, subj)
        for f in forms(subj):
            new = new.replace(f"{f} was approved", f"{f} were approved")
            new = new.replace(f"{f} received a Complete Response Letter", f"{f} received Complete Response Letters")
            for amp in ("&", "&amp;"):
                for art in ("a", "an"):
                    # "{drug} is a Johnson & Johnson (JNJ) program." -> "are Johnson & Johnson (JNJ) programs."
                    i = new.find(f"{f} is {art} ")
                    while i != -1:
                        j = new.find(" program.", i)
                        k = new.find(")", i + len(f))
                        if j != -1 and j - i < len(f) + 120 and k != -1 and k < j:
                            seg = new[i:j + len(" program.")]
                            rep = seg.replace(f"{f} is {art} ", f"{f} are ", 1)[:-len(" program.")] + " programs."
                            new = new[:i] + rep + new[j + len(" program."):]
                        i = new.find(f"{f} is {art} ", i + 1)
        if new != doc:
            io.open(p, "w", encoding="utf-8").write(new)
            print(f"  {slug}: plural verbs fixed")
        else:
            print(f"  {slug}: already agrees")


if __name__ == "__main__":
    main()
