"""Guard (2027-01-02 ET): seven 2026 Phase 3 results that US-listed companies reported and pdufa.bio never listed
(apply_0102l_mixed.py): Novartis Lp(a)HORIZON with its Ionis partner row (Sep 4, after the close), Novartis
REMODEL-1/-2 (Sep 1) and HARBOR (Sep 8), Novo Nordisk ZEUS (Jul 31), Definium Voyage (Aug 12) and Emerge (Jun 22).
Each stays Reported on its release day with the company's SEC filing as its source, keeps its outcome words, has its
entry in readout_reported_manual.json, the two pelacarsen rows point at each other, and no trial appears twice for the
same ticker."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOST = "https://www.sec.gov/Archives/edgar/data/"
NM = "primary endpoint not met"
EXPECT = {  # id -> (day, ticker, oc, manual outcome, after close, twin words)
    "readout_nvs_2026-09-04-lpahorizon": ("2026-09-04", "NVS", "Did not meet primary endpoint", NM, True,
                                          ("lp(a)horizon", "pelacarsen phase 3")),
    "readout_ions_2026-09-04-lpahorizon": ("2026-09-04", "IONS", "Did not meet primary endpoint", NM, True,
                                           ("lp(a)horizon", "pelacarsen")),
    "readout_nvs_2026-09-01-remodel": ("2026-09-01", "NVS", "Met primary endpoint (both trials)", "positive", False,
                                       ("remodel",)),
    "readout_nvs_2026-09-08-harbor": ("2026-09-08", "NVS",
                                      "No statistically significant improvement on primary endpoint (company's words)",
                                      NM, False, ("harbor", "del-desiran")),
    "readout_nvo_2026-07-31-zeus": ("2026-07-31", "NVO", "Did not meet primary endpoint", NM, False, ("zeus",)),
    "readout_dftx_2026-08-12-voyage": ("2026-08-12", "DFTX", "Met primary and all key secondary endpoints",
                                       "positive", False, ("voyage",)),
    "readout_dftx_2026-06-22-emerge": ("2026-06-22", "DFTX", "Met primary endpoint", "positive", False, ("emerge",)),
}
PARTNERS = {"readout_nvs_2026-09-04-lpahorizon": "readout_ions_2026-09-04-lpahorizon",
            "readout_ions_2026-09-04-lpahorizon": "readout_nvs_2026-09-04-lpahorizon"}


def main():
    s = open(os.path.join(ROOT, 'pdufa_site_src', 'api', 'v1', 'dataset.mjs'), encoding='utf-8').read()
    allrows = json.loads(s[s.index('['):s.rindex(']') + 1])
    rows = {r['id']: r for r in allrows}
    man = {m['id']: m for m in json.load(open(os.path.join(ROOT, 'readout_reported_manual.json'), encoding='utf-8'))['reported']}
    bad = []
    for rid, (day, tk, oc, outcome, after, words) in EXPECT.items():
        r, m = rows.get(rid), man.get(rid)
        if not r:
            bad.append(f'{rid} left the dataset')
            continue
        if r.get('st') != 'Reported' or r.get('d') != day or r.get('dp') != 'day' or r.get('t') != tk \
                or r.get('oc') != oc or r.get('type') != 'Readout':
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
        want_p = PARTNERS.get(rid)
        got_p = (dd.get('partner_row') or {}).get('id')
        if got_p != want_p or (want_p and want_p not in rows):
            bad.append(f'{rid} partner link is {got_p}, expected {want_p}')
        blob = json.dumps(r, ensure_ascii=False) + json.dumps(m or {}, ensure_ascii=False)
        if '\u2013' in blob or '\u2014' in blob or '\x08' in blob:
            bad.append(f'{rid} carries an en or em dash or a backspace')
        twins = [x['id'] for x in allrows if x['id'] != rid and x.get('type') == 'Readout' and x.get('t') == tk
                 and any(w in (str(x.get('name')) + ' ' + str((x.get('_d') or {}).get('trial'))).lower() for w in words)]
        if twins:
            bad.append(f'{rid} may be listed twice: {twins}')
    if bad:
        print('FAIL --', '; '.join(bad)); sys.exit(1)
    print(f'OK -- {len(EXPECT)} 2026 results stay Reported with their SEC sources.')


if __name__ == '__main__':
    main()
