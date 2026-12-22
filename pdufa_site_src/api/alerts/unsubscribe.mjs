// DRAFT (not live): /api/alerts/unsubscribe?id=…&t=…
// POST = the actual unsubscribe. Used by the mail app's own button (RFC 8058, List-Unsubscribe-Post) and by the one
//        button on the page GET shows.
// GET  = the link in the email footer. It only shows the one-button page, because mail security scanners open every
//        link in an email and would otherwise unsubscribe people who never clicked.
// 2026-12-22 (red team): the page is this function's own, so the link works even while /alerts is not published
// (an owner test, or alerts closed again), and the token never reaches a page that loads analytics.
// The record is deleted outright, not flagged.
import { checkUnsub, kv } from '../_alerts.mjs';

const page = (msg, form) => `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Unsubscribe from pdufa.bio alerts</title></head>
<body style="margin:0;background:#02060d;color:#f2f6fc;font:16px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif"><main style="max-width:560px;margin:40px auto;padding:0 18px">
<p style="font-weight:800;font-size:20px">pdufa<span style="color:#e3ba5e">.bio</span></p><p>${msg}</p>
${form ? `<form method="post" action="${form}"><button style="min-height:44px;padding:10px 18px;border:0;border-radius:8px;background:#f0c86a;color:#081426;font-weight:700;font-size:15px;cursor:pointer">Unsubscribe</button></form>` : ''}
<p><a href="https://www.pdufa.bio/" style="color:#e3ba5e">Back to pdufa.bio</a></p></main></body></html>`;

export default async (req, res) => {
  res.setHeader('Cache-Control', 'no-store');
  res.setHeader('X-Robots-Tag', 'noindex');
  const q = req.query || {};
  const id = String(q.id || ''), t = String(q.t || '');
  const ok = /^[0-9a-f]{24}$/.test(id) && checkUnsub(id, t);
  const html = (code, msg, form) => { res.setHeader('Content-Type', 'text/html; charset=utf-8'); return res.status(code).send(page(msg, form)); };
  if (req.method === 'GET') {
    return ok ? html(200, 'Unsubscribe this address from pdufa.bio alerts?', `/api/alerts/unsubscribe?id=${id}&t=${encodeURIComponent(t)}`)
      : html(400, 'That unsubscribe link is not valid. Use the link in your latest alert.');
  }
  if (req.method !== 'POST') return res.status(405).end();
  // RFC 8058 one-click posts come from the mail app and want no page; the button's form post gets one.
  const b = req.body;
  const fromMailApp = typeof b === 'string' ? /List-Unsubscribe=One-Click/.test(b)
    : !!(b && typeof b === 'object' && b['List-Unsubscribe'] === 'One-Click');
  if (!ok) return fromMailApp ? res.status(400).json({ error: { code: 'bad_link' } }) : html(400, 'That unsubscribe link is not valid.');
  try {
    await kv('SREM', 'alerts:list', id);
    await kv('SREM', 'alerts:list:decisions', id);
    await kv('DEL', 'alerts:sub:' + id);
    return fromMailApp ? res.status(200).json({ ok: true }) : html(200, 'You are unsubscribed, and your address is deleted from the list.');
  } catch (e) {
    console.error('alerts_unsub_error', e.message);
    return fromMailApp ? res.status(503).json({ error: { code: 'store_unavailable' } }) : html(503, 'Something went wrong. Please try again later.');
  }
};
