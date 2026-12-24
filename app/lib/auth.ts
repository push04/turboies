import { supabaseServer, supabaseAdminFetch } from './supabase/server';
import { limitsFor } from './plans';
const hits = new Map<string, number[]>();
/** returns user or null; also a tiny per-user rate limit (per server instance) */
export async function requireUser(limitPerMin = 30) {
  const sb = await supabaseServer();
  const { data } = await sb.auth.getUser();
  const u = data.user; if (!u) return null;
  const now = Date.now(); const a = (hits.get(u.id) || []).filter((t) => now - t < 60000);
  if (a.length >= limitPerMin) return null; a.push(now); hits.set(u.id, a); return u;
}

/** Daily allowance per user and kind (images, ai). Counted in the database so it survives restarts.
    Fails open if the counter cannot be reached, so a database hiccup never locks students out. */
export async function withinDailyCap(userId: string, kind: 'img' | 'ai' | 'gen', cap: number) {
  try {
    const r = await supabaseAdminFetch('/rest/v1/rpc/bump_usage', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ uid: userId, k: kind, cap }) });
    if (!r.ok) return true; return (await r.json()) !== false;
  } catch { return true; }
}

/** AI daily allowance by plan: Free 8, Plus 60. `kind` 'gen' is the extra cap on generated question sets. */
export async function aiAllowed(userId: string, extra?: 'gen' | 'listen') {
  const L = await limitsFor(userId);
  if (!(await withinDailyCap(userId, 'ai', L.ai))) return { ok: false as const, msg: `You have used today's ${L.ai} AI answers on your plan. Plus gives 60 a day. It resets tomorrow.` };
  if (extra === 'gen' && !(await withinDailyCap(userId, 'gen', L.generate))) return { ok: false as const, msg: `You have used today's ${L.generate} generated question sets on your plan. Plus gives 15 a day.` };
  if (extra === 'listen') { try { const r = await supabaseAdminFetch('/rest/v1/rpc/bump_usage_month', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ uid: userId, k: 'listen', cap: L.listenMonth }) }); if (r.ok && (await r.json()) === false) return { ok: false as const, msg: `You have used this month's ${L.listenMonth} spoken lessons on your plan. Plus gives 12 a month.` }; } catch { /* fail open */ } }
  return { ok: true as const, msg: '' };
}
