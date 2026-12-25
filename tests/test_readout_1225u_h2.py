"""Guard (2026-12-25): readouts after June 30, 2027 checked at source (apply_1225u_readouts_h2.py has the sources)."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    from apply_1225u_readouts_h2 import RETIRE, VSTM_KEEP
    import site_windows
    s = open(os.path.join(ROOT, 'pdufa_site_src', 'api', 'v1', 'dataset.mjs'), encoding='utf-8').read()
    by = {r['id']: r for r in json.loads(s[s.index('['):s.rindex(']') + 1])}
    bad = [f'{rid} is back' for rid in RETIRE if rid in by]
    if VSTM_KEEP not in by:
        bad.append(f'{VSTM_KEEP} is gone')
    z = by.get('readout_zlab_2027-12-31')
    if not z or z['d'] != '2027-06-30':
        bad.append('Zai Lab zoci epNEC topline is not the first half of 2027')
    for rid in ('readout_syre_2028-12-31', 'readout_bbio_2028-12-31'):
        r = by.get(rid)
        if r and site_windows.window_span(r)[0] != '2027-01-01':
            bad.append(f'{rid} span drops late 2027')
    if 'sec.gov' not in str(by['readout_bmy_2026-12-31-delocamten'].get('url')):
        bad.append('delocamten lost its readable SEC source')
    if bad:
        print('FAIL --', '; '.join(bad)); sys.exit(1)
    print('OK -- 2H 2027+ readout fixes hold.')


if __name__ == '__main__':
    main()
