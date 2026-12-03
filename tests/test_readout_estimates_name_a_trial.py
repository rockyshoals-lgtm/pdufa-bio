"""Guard (2026-12-02 ET): no readout row is served with nothing a reader can check. An Estimated row needs a named
trial, an NCT number, a program or a source of its own; 17 rows from an early registry import had only a drug and
a month and were served as "Window passed, no topline announced" (Summit's ivonescimab row sat beside its reported
HARMONi-3 result). apply_1202_bare_estimates.py retired them with a /corrections entry."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    from apply_1202_bare_estimates import bare
    s = open(os.path.join(ROOT, 'pdufa_site_src', 'api', 'v1', 'dataset.mjs'), encoding='utf-8').read()
    rows = json.loads(s[s.index('['):s.rindex(']') + 1])
    bad = [f"{r['id']} ({r['t']} {r.get('name')})" for r in rows if bare(r)]
    if bad:
        print('FAIL -- readout rows with no trial, NCT, program or source:', '; '.join(bad)); sys.exit(1)
    print(f'OK -- every estimated readout row names a trial, NCT, program or source.')


if __name__ == '__main__':
    main()
