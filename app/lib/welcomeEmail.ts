const SITE = 'https://www.crankwise.online';
const esc = (s: string) => s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c] as string));
/** First name from the Google profile, or the first word of the college address (ved.vyas_btech24 becomes Ved). */
export function firstName(meta: any, email: string) {
  const full = String(meta?.full_name || meta?.name || '').trim().split(/\s+/)[0];
  const raw = full || (email.split('@')[0].split(/[._\-\d]+/)[0] || '');
  const n = raw.replace(/[^\p{L}'-]/gu, ''); return n ? n[0].toUpperCase() + n.slice(1).toLowerCase() : '';
}
const STEPS: [string, string][] = [
  ['01', 'Open Practice, choose "Never attempted" and do ten questions. That is enough for the Weak topics page to start showing where you lose marks.'],
  ['02', 'Take a five-question mock. It is timed and marked the way the ESE marks: two for a right answer, a third off for a wrong one.'],
  ['03', 'If a question looks wrong, tap Report on it. These papers were read from scans, and every report gets read.'],
];
export function welcomeEmail(name: string, email: string) {
  const hi = name ? `Hi ${esc(name)},` : 'Hi,'; const sign = process.env.NEXT_PUBLIC_OPERATOR_NAME || 'Crankwise';
  const subject = name ? `${name}, your Crankwise account is ready` : 'Your Crankwise account is ready';
  const steps = STEPS.map(([n, t]) => `<tr><td width="44" valign="top" style="padding:0 0 16px 0;font:500 13px/22px 'Courier New',Courier,monospace;color:#7a7a7a">${n}</td><td class="ink" valign="top" style="padding:0 0 16px 0;font:16px/24px Helvetica,Arial,sans-serif;color:#222222">${esc(t)}</td></tr>`).join('');
  const html = `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light dark"><meta name="supported-color-schemes" content="light dark"><title>${esc(subject)}</title>
<style>@media (prefers-color-scheme:dark){.bg{background:#0a0a0a!important}.card{background:#141414!important;border-color:#333333!important}.ink{color:#f2f2f2!important}.soft{color:#bdbdbd!important}.mute{color:#8a8a8a!important}.btn{background:#f2f2f2!important}.btn a{color:#0a0a0a!important}.rule{border-color:#333333!important}.logo{background:#ffffff!important}}@media (max-width:520px){.pad{padding:24px 20px!important}}</style></head>
<body class="bg" style="margin:0;padding:0;background:#f4f4f4">
<div style="display:none;max-height:0;overflow:hidden;opacity:0;color:#f4f4f4">Three things worth doing first.</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" class="bg" style="background:#f4f4f4"><tr><td align="center" style="padding:28px 12px">
<table role="presentation" width="560" cellpadding="0" cellspacing="0" style="width:100%;max-width:560px">
<tr><td style="padding:0 0 14px 2px"><table role="presentation" cellpadding="0" cellspacing="0"><tr><td valign="middle"><img class="logo" src="${SITE}/email-logo.png" width="36" height="36" alt="" style="display:block;border:0;background:#ffffff"></td><td valign="middle" class="ink" style="padding-left:10px;font:600 18px Helvetica,Arial,sans-serif;color:#111111;letter-spacing:.01em">Crankwise</td></tr></table></td></tr>
<tr><td class="card pad" style="background:#ffffff;border:1px solid #cfcfcf;padding:34px 36px">
<div class="mute" style="font:12px/1 'Courier New',Courier,monospace;color:#9a9a9a;letter-spacing:1px;white-space:nowrap;overflow:hidden">|····|····|····|····|····|····|····|····|····|····|</div>
<h1 class="ink" style="margin:22px 0 14px;font:600 28px/1.15 Helvetica,Arial,sans-serif;color:#111111">${hi} you are in.</h1>
<p class="soft" style="margin:0 0 16px;font:16px/25px Helvetica,Arial,sans-serif;color:#444444">Every ESE mechanical objective paper from 2000 is on one site, one question at a time, shown the way it was printed. I built it because the papers were scattered across PDFs and half the answer keys were missing.</p>
<p class="ink" style="margin:26px 0 12px;font:600 13px/1 Helvetica,Arial,sans-serif;color:#111111;letter-spacing:.08em;text-transform:uppercase">Worth doing first</p>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0">${steps}</table>
<table role="presentation" cellpadding="0" cellspacing="0" style="margin:10px 0 24px"><tr><td class="btn" style="background:#111111"><a href="${SITE}/" style="display:inline-block;padding:13px 26px;font:600 15px Helvetica,Arial,sans-serif;color:#ffffff;text-decoration:none;letter-spacing:.02em">Open Crankwise</a></td></tr></table>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td class="rule" style="border-top:1px solid #dddddd;padding-top:18px"><p class="soft" style="margin:0;font:15px/23px Helvetica,Arial,sans-serif;color:#555555"><b class="ink" style="color:#111111">It grows every week.</b> A question goes live once its answer key is checked, so the newer papers are the fullest and the older years fill in as keys turn up. GATE papers are next.</p></td></tr></table>
<p class="soft" style="margin:20px 0 0;font:15px/23px Helvetica,Arial,sans-serif;color:#555555">Hit reply if something is broken or missing. A person reads it.</p>
<p class="ink" style="margin:14px 0 0;font:15px/23px Helvetica,Arial,sans-serif;color:#111111">${esc(sign)}</p>
</td></tr>
<tr><td class="mute" style="padding:16px 4px 0;font:12px/19px Helvetica,Arial,sans-serif;color:#8a8a8a">You are getting this once, because an account was created with ${esc(email)}. Crankwise is not affiliated with UPSC or GATE.<br><a href="${SITE}/privacy" style="color:#8a8a8a">Privacy</a> &nbsp;·&nbsp; <a href="${SITE}/terms" style="color:#8a8a8a">Terms</a> &nbsp;·&nbsp; <a href="${SITE}/contact" style="color:#8a8a8a">Contact</a></td></tr>
</table></td></tr></table></body></html>`;
  const text = `${name ? `Hi ${name},` : 'Hi,'} you are in.

Every ESE mechanical objective paper from 2000 is on one site, one question at a time, shown the way it was printed. I built it because the papers were scattered across PDFs and half the answer keys were missing.

WORTH DOING FIRST
${STEPS.map(([n, t]) => `${n}  ${t}`).join('\n')}

Open Crankwise: ${SITE}/

It grows every week. A question goes live once its answer key is checked, so the newer papers are the fullest and the older years fill in as keys turn up. GATE papers are next.

Hit reply if something is broken or missing. A person reads it.

${sign}

--
You are getting this once, because an account was created with ${email}. Crankwise is not affiliated with UPSC or GATE.
Privacy ${SITE}/privacy | Terms ${SITE}/terms | Contact ${SITE}/contact
`;
  return { subject, html, text };
}
