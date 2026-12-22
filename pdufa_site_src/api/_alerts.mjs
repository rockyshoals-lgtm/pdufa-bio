// DRAFT (not live): free pdufa.bio email alerts — shared helpers.
//
// Nothing here sends or stores anything unless ALERTS_LIVE=1 is set in Vercel. With the flag
// off, every alerts endpoint answers "not open yet" and touches neither KV nor Resend.
//
// Design:
//  - Double opt-in. A sign-up only creates a pending record (48h TTL) and sends one
//    confirmation email. Nobody is on the list until they click the link.
//  - The confirmed list lives in Vercel KV (the same store the site already uses), so the
//    list belongs to pdufa.bio, not to an email vendor.
//  - Mail goes out through Resend, which the site already uses for sign-in links
//    (RESEND_API_KEY). Sender: alerts@pdufa.bio once the domain is verified in Resend.
//  - We store the email address, chosen frequency, sign-up and confirm times. No IP, no
//    name, no tracking pixels, no click tracking.
import crypto from 'node:crypto';
import { kvReady, kv, kvSet, kvGet } from './_stripe.mjs';

export const SITE = 'https://www.pdufa.bio';
export const LIVE = process.env.ALERTS_LIVE === '1';
export const RESEND = process.env.RESEND_API_KEY || '';
export const FROM = process.env.ALERTS_FROM || 'pdufa.bio alerts <alerts@pdufa.bio>';
const SECRET = process.env.ALERTS_SECRET || '';

export const ready = () => LIVE && kvReady() && !!RESEND && SECRET.length >= 32;
// The decision-day sender (api/cron/alerts-decisions.mjs) also runs, for one reader only, when the owner sets
// ALERTS_OWNER_TO in Vercel himself: his own test of the alert before any public sign-up. Never set from code.
export const senderReady = owner => kvReady() && !!RESEND && SECRET.length >= 32 && (LIVE || !!owner);

export const normEmail = e => String(e || '').trim().toLowerCase();
export const validEmail = e => e.length <= 254 && /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(e);
export const emailId = e => crypto.createHash('sha256').update(e).digest('hex').slice(0, 24);

// Unsubscribe tokens never expire and need no database lookup: HMAC(email id).
export const unsubToken = id => crypto.createHmac('sha256', SECRET).update('unsub:' + id).digest('base64url');
export function checkUnsub(id, tok) {
  if (!id || !tok || SECRET.length < 32) return false;
  const a = Buffer.from(String(tok)), b = Buffer.from(unsubToken(id));
  return a.length === b.length && crypto.timingSafeEqual(a, b);
}
export const unsubUrl = id => `${SITE}/api/alerts/unsubscribe?id=${id}&t=${unsubToken(id)}`;

export const FREQS = ['weekly', 'decisions'];   // weekly digest (no sender yet); decision-day emails

// 2026-12-22 (David: single-event decision alerts): a reader may ask for decision-day emails for some tickers only.
// Empty list = every decision. At most 25 tickers, each as pdufa.bio writes them (MLYS, RHHBY, BRK.B).
export const MAX_TICKERS = 25;
/** {tickers, bad}: the tickers asked for, upper-cased and deduplicated, or the first token that is not a ticker
 *  pdufa.bio tracks (known: a Set of tickers) so the reader is told, never silently moved to "every decision".
 *  More than MAX_TICKERS gives bad: 'too_many'. */
export function parseTickers(v, known) {
  const raw = Array.isArray(v) ? v.map(String) : String(v || '').split(/[\s,;/]+/);
  const tickers = [];
  for (const x of raw) {
    const t = String(x || '').trim().toUpperCase().replace(/^\$/, '').replace(/\.$/, '');
    if (!t) continue;
    if (!/^[A-Z0-9][A-Z0-9.]{0,9}$/.test(t) || (known && !known.has(t))) return { tickers: [], bad: t.slice(0, 20) };
    if (!tickers.includes(t)) tickers.push(t);
    if (tickers.length > MAX_TICKERS) return { tickers: [], bad: 'too_many' };
  }
  return { tickers, bad: null };
}
// Does a post about `ticker` (one ticker, or co-sponsors joined by '/') go to a reader who asked for `want`?
export function wantsTicker(want, ticker) {
  if (!Array.isArray(want) || !want.length) return true;
  return String(ticker || '').toUpperCase().split(/[\/,\s]+/).some(t => t && want.includes(t));
}

export async function sendMail({ to, subject, html, text, headers }) {
  const r = await fetch('https://api.resend.com/emails', {
    method: 'POST',
    headers: { Authorization: 'Bearer ' + RESEND, 'Content-Type': 'application/json' },
    body: JSON.stringify({ from: FROM, to: [to], subject, html, text, headers }),
    signal: AbortSignal.timeout(8000),
  });
  if (!r.ok) throw new Error('resend_' + r.status);
}

// Up to 100 emails in one Resend request (its default limit is 2 requests a second). The idempotency key makes a
// retried request send nothing twice. Permissive validation: one address Resend refuses does not stop the others.
// Returns the HTTP status; 0 when no answer came (a timeout or network error: Resend may have sent it).
export async function sendBatch(mails, key) {
  try {
    const r = await fetch('https://api.resend.com/emails/batch', {
      method: 'POST',
      headers: { Authorization: 'Bearer ' + RESEND, 'Content-Type': 'application/json', 'Idempotency-Key': key,
                 'x-batch-validation': 'permissive' },
      body: JSON.stringify(mails.map(m => ({ from: FROM, to: [m.to], subject: m.subject, html: m.html, text: m.text, headers: m.headers }))),
      signal: AbortSignal.timeout(12000),
    });
    return r.status;
  } catch { return 0; }
}

export { kv, kvSet, kvGet };

export const notOpen = res => res.status(503).json({
  error: { code: 'alerts_not_open', message: 'Free alerts are not open yet. Check back soon.' },
});
