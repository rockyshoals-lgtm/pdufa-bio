// DRAFT (not live): POST /api/alerts/subscribe  { email, tickers, consent }
// Creates a pending sign-up and sends one confirmation email. Off unless ALERTS_LIVE=1.
//
// 2026-12-22 (red team before launch): decision-day emails only (the weekly digest has no sender); optional tickers,
// each checked against the tickers pdufa.bio tracks; limits per address, per hashed IP and per day, so the form
// can't be used to spend the Resend allowance the Pro sign-in also uses; an address already on the list gets a new
// confirmation (its click replaces the old choice), so neither the answer nor its timing shows who subscribes.
import crypto from 'node:crypto';
import { SITE, ready, notOpen, normEmail, validEmail, emailId, MAX_TICKERS, parseTickers, sendMail, kv, kvSet, kvGet } from '../_alerts.mjs';
import KNOWN from '../_alerts_tickers.mjs';

const IP_PER_HOUR = 5;
const DAY_CAP = 300;
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);

export default async (req, res) => {
  res.setHeader('Cache-Control', 'no-store');
  res.setHeader('Access-Control-Allow-Origin', SITE);
  if (req.method === 'OPTIONS') return res.status(204).end();
  if (req.method !== 'POST') return res.status(405).json({ error: { code: 'method_not_allowed' } });
  if (!ready()) return notOpen(res);

  const b = req.body || {};
  if (b.website) return res.status(200).json({ ok: true });          // honeypot: bots fill it
  const email = normEmail(b.email);
  if (!validEmail(email))
    return res.status(400).json({ error: { code: 'invalid_param', message: 'Enter a valid email address.' } });
  const { tickers, bad } = parseTickers(b.tickers, KNOWN.size ? KNOWN : null);
  if (bad === 'too_many')
    return res.status(400).json({ error: { code: 'invalid_param', message: `Pick up to ${MAX_TICKERS} tickers, or leave it empty for every decision.` } });
  if (bad)
    return res.status(400).json({ error: { code: 'invalid_param', message: `pdufa.bio doesn't track "${bad}". Use tickers as the site writes them, like MLYS or GILD, or leave it empty for every decision.` } });
  if (b.consent !== true)
    return res.status(400).json({ error: { code: 'consent_required', message: 'Please tick the box to agree to the terms and privacy policy.' } });

  const generic = { ok: true, message: 'Check your inbox for a confirmation link. Nothing changes until you click it.' };
  const busy = () => res.status(429).json({ error: { code: 'rate_limited', message: 'Too many sign-ups just now. Please try again later.' } });
  const id = emailId(email);
  const ip = (req.headers['x-forwarded-for'] || '').split(',')[0].trim() || 'noip';
  const ipKey = 'alerts:rlip:' + crypto.createHash('sha256').update(ip + '|' + (process.env.ALERTS_SECRET || '')).digest('hex').slice(0, 24);
  const dayKey = 'alerts:rlday:' + new Date().toISOString().slice(0, 10);
  try {
    // Per IP (hashed with the secret, kept an hour) and for the whole site per day.
    const ni = await kv('INCR', ipKey);
    if (ni === 1) await kv('EXPIRE', ipKey, '3600');
    if (ni > IP_PER_HOUR) return busy();
    const nd = await kv('INCR', dayKey);
    if (nd === 1) await kv('EXPIRE', dayKey, '172800');
    if (nd > DAY_CAP) { console.error('alerts_subscribe_day_cap'); return busy(); }

    // At most one confirmation email per address per 10 minutes, 3 per day; the same answer either way.
    const n = await kv('INCR', 'alerts:rl:' + id);
    if (n === 1) await kv('EXPIRE', 'alerts:rl:' + id, '86400');
    if (n > 3 || (await kvGet('alerts:rl10:' + id))) return res.status(200).json(generic);
    await kv('SET', 'alerts:rl10:' + id, '1', 'EX', '600');

    const token = crypto.randomBytes(32).toString('base64url');
    await kvSet('alerts:pending:' + token, JSON.stringify({ email, freq: 'decisions', tickers, at: new Date().toISOString() }), 172800);
    const link = `${SITE}/api/alerts/confirm?token=${token}`;
    const what = tickers.length ? `FDA decision emails for ${tickers.join(', ')}` : 'an email for each FDA decision pdufa.bio posts';
    const postal = (process.env.ALERTS_POSTAL_ADDRESS || '').trim();
    await sendMail({
      to: email,
      subject: 'Confirm your free pdufa.bio alerts',
      text: `Someone (hopefully you) asked pdufa.bio to send ${what} to this address. If you already get pdufa.bio alerts, this choice replaces your current one.\n\nConfirm: ${link}\n\nThe link works for 48 hours. If you didn't ask for this, ignore this email and nothing will happen.\n\npdufa.bio publishes sourced facts only. Not investment advice.${postal ? '\n' + postal : ''}`,
      html: `<p>Someone (hopefully you) asked pdufa.bio to send ${esc(what)} to this address. If you already get pdufa.bio alerts, this choice replaces your current one.</p>
<p><a href="${link}" style="background:#f0c86a;color:#081426;padding:10px 18px;border-radius:8px;text-decoration:none;font-weight:700">Confirm my alerts</a></p>
<p style="color:#667">The link works for 48 hours. If you didn't ask for this, ignore this email and nothing will happen.</p>
<p style="color:#667;font-size:12px">pdufa.bio publishes sourced facts only. Not investment advice.${postal ? '<br>' + esc(postal) : ''}</p>`,
    });
    return res.status(200).json(generic);
  } catch (e) {
    console.error('alerts_subscribe_error', e.message);      // never log the address
    return res.status(503).json({ error: { code: 'store_unavailable', message: "We couldn't sign you up just now. Please try again later." } });
  }
};
