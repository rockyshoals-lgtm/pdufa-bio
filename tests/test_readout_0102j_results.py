"""Guard (2027-01-02 ET): Phase 2 and Phase 3 results that US-listed companies announced from Oct 1 to Dec 31, 2026
(apply_0102j_results.py): four rows the site never listed (ACRS ADMIRATION, SNDX MAXPIRe, AMGN Chronic-J, RCUS
PRISM-1) and the ZURA TibuSHIELD row, moved from its passed registry window to Reported on Zura's release day. Each
stays Reported on its release day with the company's SEC exhibit as its source, keeps its outcome words, has its
entry in readout_reported_manual.json (SNDX marked after the close), and no trial appears twice."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOST = "https://www.sec.gov/Archives/edgar/data/"
EXPECT = {  # id -> (reported day, ticker, outcome words, manual outcome, after close, trial word for the twin check)
    "readout_acrs_2026-11-16-admiration": ("2026-11-16", "ACRS", "Did not achieve primary endpoint (company's words)",
                                           "primary endpoint not met", False, "admiration"),
    "readout_sndx_2026-10-12-maxpire": ("2026-10-12", "SNDX", "Did not meet primary endpoint",
                                        "primary endpoint not met", True, "maxpire"),
    "readout_amgn_2026-11-03-chronicj": ("2026-11-03", "AMGN", "Met both primary endpoints", "positive", False,
                                         "chronic-j"),
    "readout_rcus_2026-11-23-prism1": ("2026-11-23", "RCUS",
                                       "Discontinued: interim OS efficacy boundary not reached (company's words)",
                                       "primary endpoint not met", False, "prism-1"),
    "readout_zura_2026-11-15": ("2026-11-09", "ZURA", "Did not meet primary endpoint", "primary endpoint not met",
                                False, "tibushield"),
}


def main():
    s = open(os.path.join(ROOT, 'pdufa_site_src', 'api', 'v1', 'dataset.mjs'), encoding='utf-8').read()
    allrows = json.loads(s[s.index('['):s.rindex(']') + 1])
    rows = {r['id']: r for r in allrows}
    man = {m['id']: m for m in json.load(open(os.path.join(ROOT, 'readout_reported_manual.json'), encoding='utf-8'))['reported']}
    bad = []
    for rid, (day, tk, oc, outcome, after, word) in EXPECT.items():
        r, m = rows.get(rid), man.get(rid)
        if not r:
            bad.append(f'{rid} left the dataset')
            continue
        if r.get('st') != 'Reported' or r.get('d') != day or r.get('dp') != 'day' or r.get('t') != tk \
                or r.get('oc') != oc:
            bad.append(f'{rid} is no longer {tk} Reported {day} ({oc})')
        dd = r.get('_d') or {}
        src = dd.get('reported_source_url')
        if not src or r.get('url') != src or not src.startswith(HOST):
            bad.append(f'{rid} lost its SEC source link')
        if dd.get('resolution'):
            bad.append(f'{rid} carries a passed-window resolution as well as Reported')
        if not m or m.get('reported_date') != day or m.get('source_url') != src or m.get('t') != tk \
                or m.get('outcome') != outcome or bool(m.get('released_after_close')) != after:
            bad.append(f'{rid} lost or changed its reported entry')
        blob = json.dumps(r, ensure_ascii=False) + json.dumps(m or {}, ensure_ascii=False)
        if '\u2013' in blob or '\u2014' in blob:
            bad.append(f'{rid} carries an en or em dash')
        twins = [x['id'] for x in allrows if x['id'] != rid and x.get('type') == 'Readout'
                 and word in (str(x.get('name')) + ' ' + str((x.get('_d') or {}).get('trial'))).lower()
                 and x.get('t') == tk]
        if twins:
            bad.append(f'{rid} may be listed twice: {twins}')
    if bad:
        print('FAIL --', '; '.join(bad)); sys.exit(1)
    print(f'OK -- {len(EXPECT)} Oct-Dec 2026 results stay Reported with their SEC sources.')


if __name__ == '__main__':
    main()
