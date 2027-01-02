"""Guard (2027-01-02 ET): two 2026 results that US-listed companies reported and pdufa.bio never listed
(apply_0102k_results.py): Veradermics Study '302' Part B (Nov 9, 2026) and Rafael Holdings TransportNPC (Sep 30, 2026).
Each stays Reported on its release day with the company's SEC exhibit as its source, keeps its outcome words, has its
entry in readout_reported_manual.json, and no trial appears twice for the same ticker."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOST = "https://www.sec.gov/Archives/edgar/data/"
EXPECT = {  # id -> (reported day, ticker, outcome words, manual outcome, after close, trial words for the twin check)
    "readout_mane_2026-11-09-study302b": ("2026-11-09", "MANE", "Positive topline results (company's words)",
                                          "positive", False, ("302",)),
    "readout_rfl_2026-09-30-transportnpc": ("2026-09-30", "RFL",
                                            "Did not achieve statistical significance on primary endpoint (company's words)",
                                            "primary endpoint not met", False, ("transportnpc",)),
}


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
