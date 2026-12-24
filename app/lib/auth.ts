import { supabaseServer, supabaseAdminFetch } from './supabase/server';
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
export async function withinDailyCap(userId: string, kind: 'img' | 'ai', cap: number) {
  try {
    const r = await supabaseAdminFetch('/rest/v1/rpc/bump_usage', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ uid: userId, k: kind, cap }) });
    if (!r.ok) return true; return (await r.json()) !== false;
  } catch { return true; }
}
