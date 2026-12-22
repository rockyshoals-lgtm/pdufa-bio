# -*- coding: utf-8 -*-
"""build_alerts_pages.py -- the public pages for free FDA decision email alerts, switched by alerts_launch.json.

2026-12-20 David: "How do we get this? Single event decision alerts? Find the best way and implement". 2026-12-21 David:
"Get them ready" (for public email alerts, sign-ups closed until he says yes).

While alerts_launch.json says "open": false, or any sender detail is empty, this writes nothing and takes back out any
/alerts or /terms page it wrote before: the site invites no sign-up that cannot work (tests/test_no_contact_deadends.py).

When it is open, it writes:
  /alerts   the sign-up form (email, optional tickers for single-ticker decision emails, consent), double opt-in, plus
            the confirm / unsubscribe answers the API redirects to (/alerts?s=..., /alerts?unsub=...).
  /terms    terms of use for the free site and the alerts, naming the operator, address, state and contact.
and inject_analytics.py adds the alerts section to /privacy, build_follow.py an "Email me" link to each Follow strip.

The sender (api/cron/alerts-decisions.mjs) mails only what the every-minute news watch posted from a primary source and
read again; the API stays off until ALERTS_LIVE=1 is set in Vercel. tests/test_alerts_pages.py.

    python build_alerts_pages.py
"""
import datetime
import html
import io
import json
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # noqa: BLE001
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
CONFIG = os.path.join(HERE, "alerts_launch.json")
FIELDS = ("operator_legal_name", "contact_email", "postal_address", "state", "launch_date")
MARK = "<!--ALERTSPAGE-->"   # written by this script: only such a page is ever removed


def config():
    try:
        c = json.load(io.open(CONFIG, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}
    return c if isinstance(c, dict) else {}


def is_open(c=None):
    c = config() if c is None else c
    return c.get("open") is True and all(str(c.get(k) or "").strip() for k in FIELDS) and \
        bool(re.match(r"^[^@\s<>\"]+@[^@\s<>\"]+\.[^@\s<>\"]+$", str(c.get("contact_email") or "").strip())) and \
        bool(re.match(r"^\d{4}-\d{2}-\d{2}$", str(c.get("launch_date") or "").strip()))


def e(x):
    return html.escape(str(x or "").strip())


def human(d):
    d = datetime.date.fromisoformat(d)
    return f"{d.strftime('%B')} {d.day}, {d.year}"


def alerts_body(c):
    who = f"{e(c['operator_legal_name'])}, {e(c['postal_address'])}"
    mail = e(c["contact_email"])
    return f"""{MARK}<p class="sub">Free. One short email when pdufa.bio posts an FDA approval or complete response letter, read from the company's own SEC filing or news release and read again, with the source linked. Pick the tickers you follow, or leave it empty to get every decision.</p>
<div class="card" id="pda-form">
<form id="pdaf" novalidate>
<p><label for="pda-email"><b>Email</b></label><br><input id="pda-email" name="email" type="email" autocomplete="email" required maxlength="254" style="width:100%;max-width:420px;padding:10px;border-radius:8px;border:1px solid #4a78b0;background:#081426;color:#eef4fc;font-size:16px"></p>
<p><label for="pda-t"><b>Tickers</b> (optional)</label><br><input id="pda-t" name="tickers" type="text" autocomplete="off" placeholder="MLYS, GILD" maxlength="300" style="width:100%;max-width:420px;padding:10px;border-radius:8px;border:1px solid #4a78b0;background:#081426;color:#eef4fc;font-size:16px"><br><span style="font-size:13px;color:#a7bcd9">Up to 25, separated by commas. Leave it empty for every FDA decision pdufa.bio posts.</span></p>
<p style="position:absolute;left:-9999px" aria-hidden="true"><label>Leave this empty <input name="website" tabindex="-1" autocomplete="off"></label></p>
<p><label><input id="pda-c" type="checkbox"> I agree to the <a href="/terms">terms</a> and the <a href="/privacy">privacy policy</a>.</label></p>
<p><button type="submit" style="min-height:44px;padding:10px 18px;border:0;border-radius:8px;background:#f0c86a;color:#081426;font-weight:700;font-size:15px;cursor:pointer">Email me a confirmation link</button></p>
<p id="pda-msg" role="status" aria-live="polite" style="color:#eef4fc"></p>
</form>
</div>
<h2>What you get</h2>
<div class="card">
<p>An email when the company reports an FDA approval or complete response letter for a decision on pdufa.bio's live watch, which follows the FDA goal dates coming up soonest. Each email quotes the company's own headline, links the filing or release it came from, gives the times in US Eastern time and links the drug's page on pdufa.bio.</p>
<p>Alerts are facts only. They are not trading signals or investment advice, and they may arrive after the news is public. A decision the watch did not catch is still posted on the site, but may not be emailed.</p>
<p>You join only by confirming from the email we send you, and every alert has a one-click unsubscribe. No tracking pixels and no click tracking.</p>
</div>
<p class="note" style="font-size:12.5px;color:#a7bcd9">Sent by {who}. Questions: <a href="mailto:{mail}">{mail}</a>.</p>
<script>
(function(){{
var q=new URLSearchParams(location.search),f=document.getElementById('pdaf'),m=document.getElementById('pda-msg');
var t=(q.get('t')||'').toUpperCase().replace(/[^A-Z0-9.,]/g,'').slice(0,300);if(t)document.getElementById('pda-t').value=t.split(',').join(', ');
f.addEventListener('submit',function(ev){{ev.preventDefault();
var em=document.getElementById('pda-email').value.trim();
if(!/^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$/.test(em)){{m.textContent='Enter a valid email address.';return;}}
if(!document.getElementById('pda-c').checked){{m.textContent='Please tick the box to agree to the terms and privacy policy.';return;}}
m.textContent='Sending...';
fetch('/api/alerts/subscribe',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{email:em,tickers:document.getElementById('pda-t').value,consent:true,website:f.website.value}})}})
.then(function(r){{return r.json().then(function(j){{return [r.ok,j];}});}}).then(function(a){{m.textContent=a[0]?(a[1].message||'Check your inbox.'):((a[1].error||{{}}).message||'Please try again later.');if(a[0]&&typeof gtag==='function')gtag('event','alerts_signup_submitted',{{follow_kind:'email'}});}})
.catch(function(){{m.textContent='Please try again later.';}});}});
}})();
</script>
"""


def terms_body(c):
    op, st, mail = e(c["operator_legal_name"]), e(c["state"]), e(c["contact_email"])
    return f"""{MARK}<p class="sub">Effective date: {e(human(c['launch_date']))}</p>
<p>These terms apply to www.pdufa.bio, its free API and its free email alerts (together, "pdufa.bio"), operated by {op}. They do not cover paid plans. By using pdufa.bio or signing up for alerts you agree to them.</p>
<h2>1. Information only, not advice</h2>
<p>pdufa.bio publishes sourced facts about FDA dates, decisions, clinical readouts and related history. Nothing on the site or in its emails is investment, legal, tax or medical advice, or a recommendation or offer to buy or sell any security. pdufa.bio is not a registered investment adviser or broker-dealer and does not publish an approval probability for any drug, or trade ideas. You alone are responsible for your decisions.</p>
<h2>2. Accuracy</h2>
<p>Each fact links to its primary source, and errors are corrected in public on the <a href="/corrections">corrections page</a>. Even so, dates move, companies revise guidance and mistakes happen. pdufa.bio is provided "as is" and "as available", without warranties of any kind, express or implied, including accuracy, completeness, timeliness or fitness for a purpose. Check the primary FDA, SEC or company source before relying on anything.</p>
<h2>3. Free email alerts</h2>
<ul><li>Alerts are free. You join only by confirming from the email we send you, and you can unsubscribe at any time with one click.</li>
<li>Alerts report what a company's own filing or release says about an FDA decision, with the source. They are not real-time trading signals and may arrive after the news is public, or not at all for a decision the watch did not catch.</li>
<li>We may change how alerts work, or stop them, at any time.</li></ul>
<h2>4. Using our data</h2>
<p>Please use the published API and its limits for automated access rather than scraping pages, and do not use pdufa.bio in a way that harms the site or other users. Company, drug and ticker names belong to their owners.</p>
<h2>5. Links to other sites</h2>
<p>pdufa.bio links to FDA, SEC, ClinicalTrials.gov, company and other sources. We do not control those sites and are not responsible for them.</p>
<h2>6. Limitation of liability</h2>
<p>To the fullest extent the law allows, {op} is not liable for any indirect, incidental, special or consequential damages, or for any trading or investment losses, arising from your use of pdufa.bio.</p>
<h2>7. Changes and governing law</h2>
<p>We may update these terms; the effective date above shows the latest version. These terms are governed by the laws of {st}, United States.</p>
<h2>8. Contact</h2>
<p>{op}, {e(c['postal_address'])}, <a href="mailto:{mail}">{mail}</a>.</p>
"""


def page_from_about(slug, title, desc, h1, body, crumb):
    """The /about page's chrome around new content, the way inject_analytics.build_privacy builds /privacy."""
    import inject_analytics as IA
    about = io.open(os.path.join(SITE, "about", "index.html"), encoding="utf-8").read()
    about = IA.apply(about, "")
    head_end, i1, tail = about.find("<!--FRESH:END-->"), about.find("<h1"), about.find("<!--SITELINKS:BEGIN-->")
    if min(head_end, i1, tail) == -1:
        return None
    url = f"https://www.pdufa.bio/{slug}"
    top = about[:i1]
    top = re.sub(r"<title>.*?</title>", f"<title>{title}</title>", top, count=1, flags=re.S)
    top = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{desc}">', top)
    for p in ("og:title", "og:description"):
        top = re.sub(r'<meta property="%s" content="[^"]*">' % p,
                     f'<meta property="{p}" content="{title if p == "og:title" else desc}">', top)
    for n in ("twitter:title", "twitter:description"):
        top = re.sub(r'<meta name="%s" content="[^"]*">' % n,
                     f'<meta name="{n}" content="{title if n == "twitter:title" else desc}">', top)
    top = top.replace('https://www.pdufa.bio/about"', url + '"')
    ld = json.dumps({"@context": "https://schema.org", "@graph": [{
        "@type": "WebPage", "url": url, "name": crumb, "description": desc,
        "breadcrumb": {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": "https://www.pdufa.bio/"},
            {"@type": "ListItem", "position": 2, "name": crumb, "item": url}]}}]})
    top = re.sub(r'<script type="application/ld\+json">.*?</script>',
                 lambda _m: f'<script type="application/ld+json">{ld}</script>', top, count=1, flags=re.S)
    top = re.sub(r'<div class="bc">.*?</div>', f'<div class="bc"><a href="/">Home</a> &rsaquo; {crumb}</div>', top,
                 count=1, flags=re.S)
    fresh = about[i1:head_end + len("<!--FRESH:END-->")]
    fresh = fresh[fresh.find("<!--FRESH:BEGIN-->"):]
    pp = os.path.join(SITE, slug, "index.html")
    prev = io.open(pp, encoding="utf-8").read() if os.path.exists(pp) else ""
    if body not in prev:
        prev = ""
    mf = re.search(r"<!--FRESH:BEGIN-->.*?<!--FRESH:END-->", prev, re.S)
    import site_dates
    today = datetime.date.fromisoformat(str(site_dates.eastern_today()))
    if mf:
        fresh = mf.group(0)
    else:
        fresh = re.sub(r'<time datetime="[^"]*"([^>]*)>[^<]*</time>',
                       lambda m: f'<time datetime="{today.isoformat()}"{m.group(1)}>{human(today.isoformat())}</time>',
                       fresh, count=1)
    for prop in ("og:updated_time", "article:modified_time"):
        rx = r'<meta property="%s" content="[^"]*">' % prop
        m = re.search(rx, prev)
        val = m.group(0) if m else f'<meta property="{prop}" content="{today.isoformat()}T00:00:00-05:00">'
        top = re.sub(rx, lambda _m: val, top)
    return top + h1 + fresh + "\n" + body + about[tail:]


PAGES = {
    "alerts": ("FDA decision alerts by email, free | pdufa.bio",
               "A free email when a company reports an FDA approval or complete response letter, for the tickers you "
               "pick or every decision, with the primary source linked. Facts only, not investment advice.",
               '<h1>FDA decision alerts by <span class="g">email</span></h1>', alerts_body, "Decision alerts"),
    "terms": ("Terms of use | pdufa.bio", "The terms of use for pdufa.bio, its free API and its email alerts.",
              "<h1>Terms of <span class=\"g\">use</span></h1>", terms_body, "Terms"),
}


TICKERS_MJS = os.path.join(SITE, "api", "_alerts_tickers.mjs")


def write_tickers():
    """The tickers a reader may pick (every /ticker hub), for api/alerts/subscribe.mjs. Written open or closed."""
    ts = sorted(os.path.basename(os.path.dirname(p)) for p in
                __import__("glob").glob(os.path.join(SITE, "ticker", "*", "index.html")))
    ts = [t for t in ts if re.match(r"^[A-Z0-9][A-Z0-9.]{0,9}$", t)]
    src = ("// Written by build_alerts_pages.py: the tickers a reader may pick for decision emails (every /ticker hub). "
           "Regenerated\n// on each rebuild; do not edit by hand.\nexport default new Set(" + json.dumps(ts) + ");\n")
    old = io.open(TICKERS_MJS, encoding="utf-8").read() if os.path.exists(TICKERS_MJS) else None
    if old != src:
        io.open(TICKERS_MJS, "w", encoding="utf-8").write(src)
    return len(ts)


def main():
    c = config()
    changed = 0
    write_tickers()
    if not is_open(c):
        for slug in PAGES:
            p = os.path.join(SITE, slug, "index.html")
            if os.path.exists(p) and MARK in io.open(p, encoding="utf-8", errors="replace").read():
                os.remove(p)
                try:
                    os.rmdir(os.path.dirname(p))
                except OSError:
                    pass
                changed += 1
        why = "closed" if c.get("open") is not True else "open but a sender detail is missing or malformed"
        print(f"alerts pages: {why}; no sign-up page ({changed} removed)")
        return 0
    for slug, (title, desc, h1, fn, crumb) in PAGES.items():
        page = page_from_about(slug, title, desc, h1, fn(c), crumb)
        if page is None:
            print(f"alerts pages: WARNING /about lacks the markers /{slug} is built from; page kept")
            continue
        p = os.path.join(SITE, slug, "index.html")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        old = io.open(p, encoding="utf-8").read() if os.path.exists(p) else None
        if old != page:
            io.open(p, "w", encoding="utf-8").write(page)
            changed += 1
    print(f"alerts pages: open; /alerts and /terms written ({changed} changed)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
