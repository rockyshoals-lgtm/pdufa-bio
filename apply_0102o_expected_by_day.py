# -*- coding: utf-8 -*-
"""apply_0102o_expected_by_day.py -- OMW 2027-01-02 (red team on #1110): three open event pages stop calling a
company's "expected to decide by" day a PDUFA date.

Rows (goal_wording.expected_by): RHHBY Enspryng MOGAD (Genentech: "The FDA is expected to make a decision on approval
in MOGAD by January 10, 2027"), RHHBY Lunsumio VELO + Polivy (Roche: "... by 9 February 2027") and VSTM AVMAPKI
FAKZYNJA CO-PACK blister pack (Verastem: "FDA decision on NDA ... by February 7, 2027"). The days stay. On each
/pdufa page the title, descriptions, H1, the line under it, the Key facts label, the FAQ (visible and JSON-LD) and
the schema.org Event description say "FDA decision expected by {day}, per {company}". build_pdufa_event_pages.py
never rewrites an existing page, so this edit holds; the rebuild's injectors now read both labels. Idempotent. Adds one
/corrections entry.
"""
import html, io, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import goal_wording as GW

SITE = os.path.join(HERE, "pdufa_site_src")
s = io.open(os.path.join(SITE, "api", "v1", "dataset.mjs"), encoding="utf-8").read()
rows = json.loads(s[s.index("["):s.rindex("]") + 1])
done = []
for r in rows:
    x = GW.expected_by(r)
    if not x or not str(r.get("url") or "").startswith("/pdufa/"):
        continue
    p = os.path.join(SITE, r["url"].strip("/"), "index.html")
    if not os.path.exists(p):
        continue
    doc = io.open(p, encoding="utf-8").read()
    o = doc
    tk, who = str(r["t"]).upper(), x["who"]
    sd, ld, iso = GW.short_day(x["day"]), GW.long_day(x["day"]), x["day"]
    hm = re.search(r'<h1>[A-Z]{1,6} (?:PDUFA Date|FDA Decision Expected): <span class="g">([^<]+)</span></h1>', doc)
    drug = html.unescape(hm.group(1)) if hm else str(r.get("name") or "")
    # title and its copies ("RHHBY PDUFA date: Enspryng, Jan 10, 2027")
    doc = doc.replace(f"{tk} PDUFA date: {html.escape(drug, quote=False)}, {sd}",
                      f"{tk} FDA decision expected: {html.escape(drug, quote=False)}, by {sd}")
    doc = doc.replace(f"{tk} PDUFA date: {drug}, {sd}", f"{tk} FDA decision expected: {drug}, by {sd}")
    # descriptions: one statement in the company's words
    desc = html.escape(f"An FDA decision is expected by {sd} for {tk}'s {drug}, per {who}; "
                       f"not a stated PDUFA goal date.", quote=True)
    doc = re.sub(r'(<meta (?:name|property)="(?:description|og:description|twitter:description)" content=")[^"]*(")',
                 lambda m: m.group(1) + desc + m.group(2), doc)
    doc = doc.replace(f'<h1>{tk} PDUFA Date: <span class="g">', f'<h1>{tk} FDA Decision Expected: <span class="g">')
    doc = doc.replace('<div class="sub">FDA decision (PDUFA) target <b>', '<div class="sub">FDA decision expected by <b>')
    doc = doc.replace("<span>FDA PDUFA target date</span>", "<span>FDA decision expected by</span>")
    q_old, q_new = f"When is the {tk} PDUFA date?", f"When is the FDA expected to decide on {tk}'s {drug}?"
    doc = doc.replace(q_old, html.escape(q_new, quote=False) if "<b>" + q_old in o else q_new)
    doc = doc.replace("<b>" + q_new + "</b>", "<b>" + html.escape(q_new, quote=False) + "</b>")
    a_old = re.compile(r"The FDA PDUFA target date for " + re.escape(tk) + r" \(([^)]*)\) is " + re.escape(iso) + r" for ([^.]+?)\.")
    doc = a_old.sub(lambda m: f"{who} says the FDA is expected to decide on {tk} ({m.group(1)}) {m.group(2)} by {iso}; "
                              f"it has not called that day a PDUFA goal date.", doc)
    doc = doc.replace("FDA decision: FDA PDUFA target decision date.", f"FDA decision: expected by this day, per {who}.")
    if doc != o:
        io.open(p, "w", encoding="utf-8", newline="").write(doc)
    done.append((r["url"], ld, who))
    print(r["url"], "changed" if doc != o else "unchanged")

# The Enspryng thyroid eye disease decision page names the MOGAD day in hand-written text.
TED = os.path.join(SITE, "fda-decision", "RHHBY-2026-10-15", "index.html")
if os.path.exists(TED):
    t = io.open(TED, encoding="utf-8").read()
    t2 = t.replace('MOGAD, with a goal date of January 10, 2027 (<a href="/pdufa/RHHBY-enspryng-mogad" style="color:#e3ba5e">Enspryng MOGAD PDUFA date</a>)',
                   'MOGAD, with a decision Genentech expects by January 10, 2027 (<a href="/pdufa/RHHBY-enspryng-mogad" style="color:#e3ba5e">Enspryng MOGAD decision page</a>)')
    if t2 != t:
        io.open(TED, "w", encoding="utf-8", newline="").write(t2)
        print("/fda-decision/RHHBY-2026-10-15 changed")

CP = os.path.join(HERE, "_corrections.json")
c = json.load(open(CP, encoding="utf-8"))
if done and not any(e.get("page") == "/pdufa/RHHBY-enspryng-mogad" and e.get("date") == "2027-01-02" for e in c["entries"]):
    c["entries"].append({
        "date": "2027-01-02",
        "page": "/pdufa/RHHBY-enspryng-mogad",
        "was": "Three open pages called a company's expected decision day a PDUFA date and \"the FDA's goal date\": Enspryng for MOGAD (January 10, 2027), Lunsumio VELO with Polivy (/pdufa/RHHBY-lunsumio-polivy, February 9, 2027) and Verastem's AVMAPKI FAKZYNJA CO-PACK blister pack (/pdufa/VSTM-avmapki-fakzynja-blister-pack, February 7, 2027). Their drug pages, ticker pages, weekly page and calendar feeds said the same.",
        "now": "Each page says \"FDA decision expected by\" that day, in the company's words: Genentech (\"The FDA is expected to make a decision on approval in MOGAD by January 10, 2027\"), Roche (\"The FDA is expected to make a decision on approval by 9 February 2027\") and Verastem (\"FDA decision on NDA for AVMAPKI FAKZYNJA CO-PACK Blister Pack by February 7, 2027\"). None of the three calls the day a PDUFA date, goal date or target action date. The days are unchanged.",
        "source": "Genentech press release, September 9, 2026: https://www.gene.com/media/press-releases/15124/2026-09-09/us-fda-grants-priority-review-for-genent ; Roche media release, June 18, 2026: https://www.roche.com/media/releases/med-cor-2026-06-18 ; Verastem Form 8-K, November 5, 2026, exhibit 99.1: https://www.sec.gov/Archives/edgar/data/1526119/000110465926123386/tm2628982d2_ex99-1.htm"
    })
    json.dump(c, open(CP, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    open(CP, "a", encoding="utf-8").write("\n")
print(len(done), "page(s)")
