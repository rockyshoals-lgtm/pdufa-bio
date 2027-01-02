"""Guard (2027-01-02 ET): six Phase 2 and Phase 3 results that US-listed companies (JNJ, IMVT, ORKA, MIRM, CUVL,
VNDA) announced from Oct 1 to Dec 31, 2026, for trials pdufa.bio never listed, went up as rows already Reported
(apply_0102i_results.py). Each stays Reported on its release day with the company's own release (or its SEC exhibit)
as its source, keeps its outcome words and stated NCT, and has its entry in readout_reported_manual.json; no trial
appears twice."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOSTS = ("https://www.jnj.com/media-center/press-releases/", "https://www.sec.gov/Archives/edgar/data/",
         "https://www.prnewswire.com/news-releases/")
EXPECT = {  # id -> (reported day, ticker, outcome words, NCT stated or None, manual outcome)
    "readout_jnj_2026-11-10-caplyta452": ("2026-11-10", "JNJ", "Met primary endpoint", "NCT06462612", "positive"),
    "readout_imvt_2026-11-09-d2tra": ("2026-11-09", "IMVT", "Met primary endpoint (600 mg dose)", None, "positive"),
    "readout_orka_2026-10-26-everlastb": ("2026-10-26", "ORKA", "Positive Week 16 results (company's words)", None,
                                          "positive"),
    "readout_mirm_2026-10-12-expand": ("2026-10-12", "MIRM", "Met primary endpoint", None, "positive"),
    "readout_cuvl_2026-12-16-cuv105": ("2026-12-16", "CUVL", "No statistically significant benefit (company's words)",
                                       None, "negative"),
    "readout_vnda_2026-10-27-nereus3601": ("2026-10-27", "VNDA", "Positive results (company's words)", None,
                                           "positive"),
}
# trial words that must not appear on any other Readout row of the same ticker (duplicate check)
TWIN = {"readout_jnj_2026-11-10-caplyta452": ("JNJ", "study 452"), "readout_imvt_2026-11-09-d2tra": ("IMVT", "rheumatoid"),
        "readout_orka_2026-10-26-everlastb": ("ORKA", "week 16"), "readout_mirm_2026-10-12-expand": ("MIRM", "expand"),
        "readout_cuvl_2026-12-16-cuv105": ("CUVL", "topline"), "readout_vnda_2026-10-27-nereus3601": ("VNDA", "3601")}


def main():
    s = open(os.path.join(ROOT, 'pdufa_site_src', 'api', 'v1', 'dataset.mjs'), encoding='utf-8').read()
    allrows = json.loads(s[s.index('['):s.rindex(']') + 1])
    rows = {r['id']: r for r in allrows}
    man = {m['id']: m for m in json.load(open(os.path.join(ROOT, 'readout_reported_manual.json'), encoding='utf-8'))['reported']}
    bad = []
    for rid, (day, tk, oc, nct, outcome) in EXPECT.items():
        r, m = rows.get(rid), man.get(rid)
        if not r:
            bad.append(f'{rid} left the dataset')
            continue
        if r.get('st') != 'Reported' or r.get('d') != day or r.get('t') != tk or r.get('oc') != oc:
            bad.append(f'{rid} is no longer {tk} Reported {day} ({oc})')
        dd = r.get('_d') or {}
        src = dd.get('reported_source_url')
        if not src or r.get('url') != src or not src.startswith(HOSTS):
            bad.append(f'{rid} lost its company release link')
        if dd.get('nct_stated') != nct:
            bad.append(f'{rid} NCT changed ({dd.get("nct_stated")} != {nct})')
        if not m or m.get('reported_date') != day or m.get('source_url') != src or m.get('t') != tk \
                or m.get('outcome') != outcome:
            bad.append(f'{rid} lost or changed its reported entry')
        if '\u2013' in json.dumps(r, ensure_ascii=False) or '\u2014' in json.dumps(r, ensure_ascii=False):
            bad.append(f'{rid} carries an en or em dash')
        tt, word = TWIN[rid]
        twins = [x['id'] for x in allrows if x['id'] != rid and x.get('t') == tt and x.get('type') == 'Readout'
                 and x.get('st') == 'Reported' and x.get('d', '')[:7] == day[:7]
                 and word in (str(x.get('name')) + ' ' + str((x.get('_d') or {}).get('trial'))).lower()]
        if twins:
            bad.append(f'{rid} may be listed twice: {twins}')
        if nct:
            tw = [x['id'] for x in allrows if x['id'] != rid and x.get('type') == 'Readout'
                  and nct in ((x.get('_d') or {}).get('nct_stated'), (x.get('_d') or {}).get('nct_id'))]
            if tw:
                bad.append(f'{rid} trial {nct} also on {tw}')
    if bad:
        print('FAIL --', '; '.join(bad)); sys.exit(1)
    print(f'OK -- {len(EXPECT)} Oct-Dec 2026 results stay Reported with their company releases.')


if __name__ == '__main__':
    main()
