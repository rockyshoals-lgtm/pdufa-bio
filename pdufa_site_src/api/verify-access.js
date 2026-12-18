// Vercel serverless function — GET /api/verify-access?key=<beta unlock>
// Issues a signed, HttpOnly `pb_pro` session cookie only to a caller who presents the private beta-unlock key
// (the password-gated /app and /today send it). /api/data reads that cookie to decide free-vs-pro payload (only
// when PRO_GATING_ENABLED=1). The old email-lookup path was removed 2026-12-15.
//
// Env: PRO_SESSION_SECRET (required to mint cookies), PRO_BETA_UNLOCK (the shared beta key).
const crypto = require('crypto');

function _sign(payload, sec){
  const body = Buffer.from(JSON.stringify(payload)).toString('base64url');
  const sig = crypto.createHmac('sha256', sec).update(body).digest('base64url');
  return body + '.' + sig;
}
function _setPro(res, email){
  const sec = process.env.PRO_SESSION_SECRET; if(!sec) return false;
  const tok = _sign({ email: email || '', exp: Date.now() + 24*60*60*1000 }, sec);
  res.setHeader('Set-Cookie',
    `pb_pro=${encodeURIComponent(tok)}; Path=/; Max-Age=86400; HttpOnly; Secure; SameSite=Lax; Domain=.pdufa.bio`);
  return true;
}

module.exports = async (req, res) => {
  res.setHeader('Cache-Control', 'no-store');
  const email = (req.query.email || '').toString().trim().toLowerCase();
  const key   = (req.query.key || req.query.pass || '').toString();

  // Temporary pre-Stripe bridge: unlock Pro with the shared beta key.
  if (process.env.PRO_BETA_UNLOCK && key && key === process.env.PRO_BETA_UNLOCK) {
    const ok = _setPro(res, email || 'beta');
    res.status(200).json({ pro: true, via: 'beta', cookie_set: ok });
    return;
  }

  // 2026-12-15 (David: "yes, remove that"): the email path is gone. It minted a PRO cookie for anyone who typed
  // a paying customer's email, with no sign-in. Paying customers use API keys (api/stripe/*) and the magic-link
  // sign-in (api/auth/*). Only the private beta key above still works, for the password-gated /app and /today.
  res.status(200).json({ pro: false });
};
