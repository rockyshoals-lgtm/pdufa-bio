# -*- coding: utf-8 -*-
"""Guard: the Google Analytics tag matches analytics_config.json, and /privacy says what the site collects.

With a measurement ID set: every public page has exactly one GA4 block carrying that ID, /account has none, and
/privacy names Google Analytics. With the ID empty: no page carries a GA4 block or the tag script, and /privacy says
the site runs no analytics. Fix: python inject_analytics.py
"""
import json, os, re, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import inject_analytics as ia


def test_analytics_tag():
    mid = ia.measurement_id()
    bad = []
    for p in ia.public_pages():
        s = open(p, encoding='utf-8').read()
        n = s.count('<!--GA4:BEGIN-->')
        tag = s.count('googletagmanager.com/gtag/js')
        rel = os.path.relpath(p, ia.SITE)
        if mid and (n != 1 or tag != 1 or ('id=' + mid) not in s):
            bad.append(f'{rel}: {n} GA4 block(s), {tag} tag(s)')
        if not mid and (n or tag):
            bad.append(f'{rel}: GA4 tag present while analytics_config.json has no ID')
        if mid and ia.LEGAL_RX.search(s) and s.count('<!--PRIV:BEGIN-->') != 1:
            bad.append(f'{rel}: legal footer without exactly one Privacy link')
    for rel in ('account/index.html', 'pricing/success/index.html'):
        fp = os.path.join(ia.SITE, rel)
        if os.path.exists(fp) and 'googletagmanager.com' in open(fp, encoding='utf-8').read():
            bad.append(f'{rel}: carries the GA4 tag (it shows a signed-in email, a checkout session or an API key)')
    # Switching the tag must not re-date pages: build_sitemap's content hash ignores both marker blocks.
    import build_sitemap as bs
    sample = open(os.path.join(ia.SITE, 'index.html'), encoding='utf-8').read()
    if bs.content_hash(ia.apply(sample, 'G-TEST12345')) != bs.content_hash(ia.apply(sample, '')):
        bad.append('build_sitemap.content_hash changes when the GA4 tag is switched; every page would be re-dated')
    pp = os.path.join(ia.SITE, 'privacy', 'index.html')
    if not os.path.exists(pp):
        bad.append('privacy/index.html missing')
    else:
        priv = open(pp, encoding='utf-8').read()
        if mid and 'Google Analytics 4' not in priv:
            bad.append('/privacy does not name Google Analytics while the tag is on')
        if not mid and 'runs no analytics' not in priv:
            bad.append('/privacy does not say the site runs no analytics while the tag is off')
    assert not bad, f'{len(bad)} analytics problem(s); fix: python inject_analytics.py\n  ' + '\n  '.join(bad[:20])
    print(f'PASS: analytics {"on (" + mid + ")" if mid else "off"}, /privacy matches')


if __name__ == '__main__':
    test_analytics_tag()
