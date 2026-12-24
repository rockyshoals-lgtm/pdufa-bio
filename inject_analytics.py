# -*- coding: utf-8 -*-
"""inject_analytics.py -- Google Analytics 4 tag on every public page, plus /privacy. Idempotent. No network.

2026-12-15 (David: "Yes, add it", answering "Should I add Google Analytics to pdufa.bio once you make a
property?"). The measurement ID lives in analytics_config.json. With an ID there:
  * every public page gets one GA4 tag block (<!--GA4:BEGIN-->...<!--GA4:END-->) at the top of <head>;
  * the site-wide legal footer gets a "Privacy and analytics" link;
  * /privacy says, in plain words, what Google Analytics and the PRO sign-in collect.
With the ID empty, every GA4 block and footer link is taken back out, and /privacy says the site runs no
analytics. Either way the page states only what the code does.

Pages that never get the tag: /account (shows a signed-in reader's email and API key), /pricing/success (its
address carries the Stripe checkout session and it shows the new API key) and app.html, plus the backup and
retired folders the sitemap also skips. build_sitemap.py strips both marker blocks before hashing, so switching
the tag on or off never re-dates a page. Guard: tests/test_analytics_tag.py.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, 'pdufa_site_src')
CONFIG = os.path.join(HERE, 'analytics_config.json')
ID_RE = re.compile(r'^G-[A-Z0-9]{4,16}$')

SKIP_DIRS = ('account', 'api', 'node_modules')
SKIP_PREFIX = ('_pdufa_bak', '_pdufa_xbak', '_retired', '.')
SKIP_FILES = {'app.html'}
SKIP_SUBDIRS = {os.path.join('pricing', 'success')}

GA_RX = re.compile(r'<!--GA4:BEGIN-->.*?<!--GA4:END-->\n?', re.S)
LINK_RX = re.compile(r'<!--PRIV:BEGIN-->.*?<!--PRIV:END-->', re.S)
LEGAL_RX = re.compile(r'&copy; \d{4} pdufa\.bio')


def measurement_id():
    try:
        mid = (json.load(open(CONFIG, encoding='utf-8')).get('ga4_measurement_id') or '').strip()
    except FileNotFoundError:
        return ''
    if mid and not ID_RE.match(mid):
        # Warn, do not stop the nightly data build: a bad ID leaves the site untagged until it is fixed.
        print(f'inject_analytics: WARNING {mid!r} is not a GA4 measurement ID (G-XXXXXXX); tag left off')
        return ''
    return mid


def ga_block(mid, bare=False):
    """bare (2026-12-22, red team): the page sends GA its address without the query or #fragment. /alerts gets confirm
    and unsubscribe credentials in its fragment, and GA must never receive them."""
    cfg = "gtag('config','%s',{page_location:location.origin+location.pathname});" % mid if bare \
        else "gtag('config','%s');" % mid
    return ('<!--GA4:BEGIN--><script async src="https://www.googletagmanager.com/gtag/js?id=%s"></script>'
            '<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}'
            "gtag('js',new Date());%s</script><!--GA4:END-->\n" % (mid, cfg))


BARE = {os.path.join('alerts', 'index.html')}


PRIV_LINK = '<!--PRIV:BEGIN--><a href="/privacy">Privacy and analytics</a>. <!--PRIV:END-->'


def apply(html, mid, bare=False):
    """Return html with exactly one GA4 block and one footer link when mid is set, none when it is empty."""
    out = GA_RX.sub('', html)
    out = LINK_RX.sub('', out)
    if not mid:
        return out
    m = re.search(r'<head[^>]*>\s*(<meta charset[^>]*>\s*)?', out, re.I)
    if not m:
        return out
    out = out[:m.end()] + ga_block(mid, bare) + out[m.end():]
    marks = list(LEGAL_RX.finditer(out))
    if marks:
        i = marks[-1].start()
        out = out[:i] + PRIV_LINK + out[i:]
    return out


def public_pages():
    for root, dirs, files in os.walk(SITE):
        rel = os.path.relpath(root, SITE)
        top = rel.split(os.sep)[0]
        if rel != '.' and (top in SKIP_DIRS or top.startswith(SKIP_PREFIX) or rel in SKIP_SUBDIRS):
            dirs[:] = []
            continue
        for f in files:
            if f.endswith('.html') and not (rel == '.' and f in SKIP_FILES):
                yield os.path.join(root, f)


# ---------- /privacy ----------
TITLE = 'Privacy and analytics | pdufa.bio'
DESC_ON = ('What pdufa.bio collects: Google Analytics usage statistics on public pages, and for PRO and API '
           'customers the email used to sign in. Payments go through Stripe.')
DESC_OFF = ('What pdufa.bio collects: no analytics run on the site. For PRO and API customers, the email used '
            'to sign in. Payments go through Stripe.')


# 2026-12-24 (build_changes_box.py): the Latest additions box keeps two times in the reader's browser. Stated
# whether or not analytics run, because the box works either way.
def stored(mid):
    """The Latest additions box's browser storage. Stated whether or not analytics run, because the box works either
    way; the sentence on the click event only when analytics run."""
    ev = (' When you click a link in the box, the analytics event described above records the kind of line, the '
          'ticker it names, the type of page and whether the line was marked as new.') if mid else ''
    return ('<h2>Stored in your browser</h2>\n<div class="card">\n'
            '<p>The Latest additions box on the home page, the calendar and ticker pages keeps two times in your '
            'browser\'s local storage, under the name <code>pb_lv</code>: when you last viewed a page with the box, '
            'and when you last viewed one on your visit before that (a visit ends after 30 minutes without such a '
            'view). It uses them to mark what was added to pdufa.bio since your last visit. The times themselves '
            'stay in your browser and are never sent to pdufa.bio or anyone else.' + ev + ' Clearing this '
            'site\'s data in your browser removes them.</p>\n</div>\n')


def body_html(mid):
    if mid:
        analytics = (
            '<h2>Analytics</h2>\n<div class="card">\n'
            '<p>Public pages on pdufa.bio load Google Analytics 4, so I can see which pages are read and how readers '
            'find them. It records the pages you view, the page that sent you here, your browser, device type and '
            'screen size, and an approximate location (country and city) that Google works out from your IP address. '
            'Its enhanced measurement also records when you scroll to the bottom of a page, click a link to another '
            'site, download a file such as a CSV, search the site, play an embedded video, or use a form (not what you type into it). '
            'The site adds three events of its own: when you click a calendar link (Add to calendar, Subscribe, a '
            'Follow link), a link in a decision page\'s What\'s next box, or a link in the Latest additions box, it '
            'records which kind of link it was, the ticker it names, the type of page and, for the Latest additions '
            'box, whether the line was marked as added since your last visit, and nothing about you. '
            'Your IP address is sent to Google with each hit; Google says Google Analytics 4 does not log or store '
            'IP addresses.</p>\n'
            '<p>It sets first-party cookies whose names start with <code>_ga</code> so that repeat visits can be '
            'counted. The data goes to Google under '
            '<a href="https://policies.google.com/technologies/partner-sites">How Google uses information from sites '
            'that use its services</a>. The <a href="/account">account page</a> and the purchase confirmation page '
            'do not load it.</p>\n'
            '<p>To opt out, install Google\'s '
            '<a href="https://tools.google.com/dlpage/gaoptout">Google Analytics opt-out browser add-on</a>, or use a '
            'content blocker that blocks googletagmanager.com and google-analytics.com. '
            'Every page still works without it.</p>\n</div>\n')
    else:
        analytics = ('<h2>Analytics</h2>\n<div class="card">\n<p>pdufa.bio runs no analytics or tracking scripts. '
                     'Reading the site sets no cookies.</p>\n</div>\n')
    return (
        '<div class="sub">What this site collects, and what it does not.</div>\n\n' + analytics + stored(mid) +
        '<h2>If you buy PRO or API credits</h2>\n<div class="card">\n'
        '<p>Payments go through <a href="https://stripe.com/privacy">Stripe</a>. Your card details go to Stripe and '
        'never reach pdufa.bio. Stripe sends pdufa.bio your customer ID, subscription ID and email address. The site '
        'keeps those, with your API key, your plan, its status, the date of your last payment, your credits and your '
        'usage count, in its database at Upstash, connected '
        'through Vercel, so the API knows what your plan allows. Those records stay after a plan ends; the site does '
        'not yet have a way to delete them yourself.</p>\n'
        '<p>To sign in, you enter your email address. The site asks Stripe whether a customer has that address; if '
        'none does, nothing is sent and the site does not keep it. If one does, a one-time sign-in link is emailed '
        'through <a href="https://resend.com/legal/privacy-policy">Resend</a>. The link works once and expires after '
        '15 minutes. Signing in sets one cookie, <code>pd_session</code>, which keeps you signed in for 30 days and '
        'cannot be read by scripts on the page.</p>\n</div>\n\n'
        + alerts_privacy() +
        '<h2>The API and hosting</h2>\n<div class="card">\n'
        '<p>Calls to the <a href="/developers">API</a> without a key are counted toward its daily usage limit under '
        'a SHA-256 hash of your IP address and browser identification string, kept for one day, so the address '
        'itself is not stored. The site is hosted on Vercel, which, like any web host, receives your IP address with '
        'each request. A few older pages load a script library from Cloudflare\'s cdnjs, which also receives your IP '
        'address when they do.</p>\n</div>\n\n'
        '<h2>What the site does not do</h2>\n<div class="card">\n'
        '<p>There is no advertising on pdufa.bio. Reading the calendar, the decisions and the research needs no '
        'account.</p>\n</div>\n')


def alerts_privacy():
    """2026-12-22: the email alerts section, only once alerts_launch.json opens them (build_alerts_pages.py)."""
    import html as _h
    try:
        import build_alerts_pages as A
        c = A.config()
        if not A.is_open(c):
            return ''
    except Exception:  # noqa: BLE001
        return ''
    op, mail = _h.escape(c['operator_legal_name'].strip()), _h.escape(c['contact_email'].strip())
    return ('<h2>If you sign up for email alerts</h2>\n<div class="card">\n'
            '<p>The <a href="/alerts">alerts</a> sign-up stores your email address, the tickers you picked (if any), '
            'and when you signed up and confirmed, in the site\'s database at Upstash, connected through Vercel. A '
            'sign-up you never confirm is deleted after 48 hours. To limit abuse, the site also keeps, for up to a day, '
            'a count of sign-up attempts under a hash of your address and, for an hour, under a hash of your IP '
            'address. For each alert it keeps, for 7 days, which readers it went to (by a hash of the address), so '
            'nobody gets it twice. Emails go out through '
            '<a href="https://resend.com/legal/privacy-policy">Resend</a>, which keeps its own log of the emails it '
            'sends; pdufa.bio adds no tracking pixels and no click tracking. Unsubscribing, with the one-click link in '
            'every email, deletes your record from the list.</p>\n'
            '<p>Google Analytics counts visits to the sign-up page, clicks on an "Email me" link and each sign-up '
            'submitted, without your address. Alerts are sent by %s. Questions about your data: '
            '<a href="mailto:%s">%s</a>.</p>\n</div>\n\n') % (op, mail, mail)


def build_privacy(mid):
    about = open(os.path.join(SITE, 'about', 'index.html'), encoding='utf-8').read()
    about = apply(about, '')
    head_end = about.find('<!--FRESH:END-->')
    h1 = about.find('<h1')
    tail = about.find('<!--SITELINKS:BEGIN-->')
    if min(head_end, h1, tail) == -1:
        # Warn and keep the last good /privacy rather than stop the nightly data build.
        print('inject_analytics: WARNING /about no longer has the markers /privacy is built from; page kept')
        return None
    desc = DESC_ON if mid else DESC_OFF
    top = about[:h1]
    top = re.sub(r'<title>.*?</title>', '<title>%s</title>' % TITLE, top, count=1, flags=re.S)
    for name in ('description',):
        top = re.sub(r'<meta name="%s" content="[^"]*">' % name, '<meta name="%s" content="%s">' % (name, desc), top)
    top = re.sub(r'<meta property="og:title" content="[^"]*">', '<meta property="og:title" content="%s">' % TITLE, top)
    top = re.sub(r'<meta property="og:description" content="[^"]*">', '<meta property="og:description" content="%s">' % desc, top)
    top = re.sub(r'<meta name="twitter:title" content="[^"]*">', '<meta name="twitter:title" content="%s">' % TITLE, top)
    top = re.sub(r'<meta name="twitter:description" content="[^"]*">', '<meta name="twitter:description" content="%s">' % desc, top)
    top = top.replace('https://www.pdufa.bio/about"', 'https://www.pdufa.bio/privacy"')
    top = re.sub(r'<meta property="og:image" content="[^"]*">',
                 '<meta property="og:image" content="https://www.pdufa.bio/og.png">', top)
    ld = json.dumps({"@context": "https://schema.org", "@graph": [{
        "@type": "WebPage", "url": "https://www.pdufa.bio/privacy", "name": "Privacy and analytics",
        "description": desc,
        "breadcrumb": {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": "https://www.pdufa.bio/"},
            {"@type": "ListItem", "position": 2, "name": "Privacy and analytics", "item": "https://www.pdufa.bio/privacy"}]}}]})
    top = re.sub(r'<script type="application/ld\+json">.*?</script>',
                 '<script type="application/ld+json">%s</script>' % ld, top, count=1, flags=re.S)
    top = re.sub(r'<div class="bc">.*?</div>', '<div class="bc"><a href="/">Home</a> &rsaquo; Privacy</div>', top, count=1, flags=re.S)
    fresh = about[h1:head_end + len('<!--FRESH:END-->')]
    fresh = fresh[fresh.find('<!--FRESH:BEGIN-->'):]
    # The "Page updated" stamp and modified-time tags are the freshness builders' to set from content changes.
    # Keep whatever they last wrote on /privacy; on the page's first build, use today (Eastern), never /about's date.
    pp = os.path.join(SITE, 'privacy', 'index.html')
    prev = open(pp, encoding='utf-8').read() if os.path.exists(pp) else ''
    if body_html(mid) not in prev:      # what the page says changed (or first build): it is updated today
        prev = ''
    mf = re.search(r'<!--FRESH:BEGIN-->.*?<!--FRESH:END-->', prev, re.S)
    if mf:
        fresh = mf.group(0)
    else:
        import datetime, site_dates
        d = datetime.date.fromisoformat(str(site_dates.eastern_today()))
        fresh = re.sub(r'<time datetime="[^"]*"([^>]*)>[^<]*</time>',
                       lambda m: '<time datetime="%s"%s>%s %d, %d</time>' % (d.isoformat(), m.group(1), d.strftime('%B'), d.day, d.year),
                       fresh, count=1)
    for prop in ('og:updated_time', 'article:modified_time'):
        rx = r'<meta property="%s" content="[^"]*">' % prop
        m = re.search(rx, prev)
        if m and prev:
            val = m.group(0)
        else:
            import site_dates
            val = '<meta property="%s" content="%sT00:00:00-05:00">' % (prop, site_dates.eastern_today())
        top = re.sub(rx, lambda _m: val, top)
    page = (top + '<h1>Privacy and <span class="g">analytics</span></h1>' + fresh + '\n' + body_html(mid)
            + about[tail:])
    return apply(page, mid)


def main():
    mid = measurement_id()
    changed = 0
    for p in public_pages():
        if os.path.relpath(p, SITE) == os.path.join('privacy', 'index.html'):
            continue
        s = open(p, encoding='utf-8').read()
        t = apply(s, mid, os.path.relpath(p, SITE) in BARE)
        if t != s:
            open(p, 'w', encoding='utf-8').write(t)
            changed += 1
    os.makedirs(os.path.join(SITE, 'privacy'), exist_ok=True)
    pp = os.path.join(SITE, 'privacy', 'index.html')
    new = build_privacy(mid)
    old = open(pp, encoding='utf-8').read() if os.path.exists(pp) else None
    if new is not None and new != old:
        open(pp, 'w', encoding='utf-8').write(new)
        changed += 1
    print(f'inject_analytics: id={"set" if mid else "empty"}, {changed} file(s) changed')


if __name__ == '__main__':
    main()
