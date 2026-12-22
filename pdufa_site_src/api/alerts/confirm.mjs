// DRAFT (not live): /api/alerts/confirm?token=…  — the double opt-in.
// GET  shows a one-button page; POST (the button) confirms. A mail security scanner that opens every link in an email
//      would otherwise sign up an address whose owner never clicked (2026-12-22 red team).
// The page is this function's own, so it works whether or not /alerts is published and sends nothing to analytics.
import { ready, emailId, kv, kvGet, kvSet } from '../_alerts.mjs';

const page = (msg, token) => `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Confirm your pdufa.bio alerts</title></head>
<body style="margin:0;background:#02060d;color:#f2f6fc;font:16px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif"><main style="max-width:560px;margin:40px auto;padding:0 18px">
<p style="font-weight:800;font-size:20px">pdufa<span style="color:#e3ba5e">.bio</span></p><p>${msg}</p>
${token ? `<form method="post" action="/api/alerts/confirm?token=${encodeURIComponent(token)}"><button style="min-height:44px;padding:10px 18px;border:0;border-radius:8px;background:#f0c86a;color:#081426;font-weight:700;font-size:15px;cursor:pointer">Confirm my alerts</button></form>` : ''}
<p><a href="https://www.pdufa.bio/" style="color:#e3ba5e">Back to pdufa.bio</a></p></main></body></html>`;

export default async (req, res) => {
  res.setHeader('Cache-Control', 'no-store');
  res.setHeader('Content-Type', 'text/html; charset=utf-8');
  res.setHeader('X-Robots-Tag', 'noindex');
  if (!ready()) return res.status(200).send(page('Alerts are not open yet. Check back soon.'));
  const token = String((req.query || {}).token || '');
  if (!/^[A-Za-z0-9_-]{30,64}$/.test(token)) return res.status(400).send(page('That confirmation link is not valid. Sign up again on pdufa.bio.'));
  try {
    const raw = await kvGet('alerts:pending:' + token);
    if (!raw) return res.status(410).send(page('That confirmation link has expired or was already used. Sign up again on pdufa.bio.'));
    if (req.method !== 'POST') return res.status(200).send(page('One more step: confirm that you want pdufa.bio decision alerts at this address.', token));
    const p = JSON.parse(raw);
    const id = emailId(p.email);
    await kvSet('alerts:sub:' + id, JSON.stringify({ email: p.email, freq: 'decisions', tickers: Array.isArray(p.tickers) ? p.tickers : [], signed_up: p.at, confirmed: new Date().toISOString() }));
    await kv('SADD', 'alerts:list', id);
    // Readers of the decision-day emails, kept apart so the every-minute sender reads one set.
    await kv('SADD', 'alerts:list:decisions', id);
    await kv('DEL', 'alerts:pending:' + token);
    const t = Array.isArray(p.tickers) && p.tickers.length ? `for ${p.tickers.join(', ')}` : 'for every FDA decision pdufa.bio posts';
    return res.status(200).send(page(`You're subscribed to decision alerts ${t}. Every alert has a one-click unsubscribe link.`));
  } catch (e) {
    console.error('alerts_confirm_error', e.message);
    return res.status(503).send(page('Something went wrong on our side. Please try the link again later.'));
  }
};
