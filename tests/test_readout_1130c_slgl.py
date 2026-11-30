"""Guard (2026-11-30 ET): Sol-Gel's SGT-610 Phase 3 top-line readout stays Reported on Nov 30, 2026, linked to the
company's own release, and its summary keeps the secondary-endpoint miss (apply_1130c_slgl_reported.py has the sources)."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    from apply_1130c_slgl_reported import ID, REPORTED, URL
    s = open(os.path.join(ROOT, 'pdufa_site_src', 'api', 'v1', 'dataset.mjs'), encoding='utf-8').read()
    rows = {r['id']: r for r in json.loads(s[s.index('['):s.rindex(']') + 1])}
    man = {m['id']: m for m in json.load(open(os.path.join(ROOT, 'readout_reported_manual.json'), encoding='utf-8'))['reported']}
    bad = []
    r = rows.get(ID)
    if not r or r.get('st') != 'Reported' or r.get('d') != REPORTED or r.get('url') != URL:
        bad.append(f'{ID} is no longer Reported {REPORTED} with the company release')
    m = man.get(ID)
    if not m or m.get('reported_date') != REPORTED or m.get('source_url') != URL:
        bad.append(f'{ID} lost its readout_reported_manual.json entry')
    elif 'did not reach statistical significance' not in m.get('summary', ''):
        bad.append(f'{ID}: summary dropped the secondary-endpoint miss')
    if bad:
        print('FAIL --', '; '.join(bad)); sys.exit(1)
    print('OK -- SGT-610 top-line stays Reported Nov 30, 2026 with the release and the secondary-endpoint caveat.')


if __name__ == '__main__':
    main()
