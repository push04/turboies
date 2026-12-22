import { supabaseServer } from './supabase/server';
const hits = new Map<string, number[]>();
/** returns user or null; also a tiny per-user rate limit (per server instance) */
export async function requireUser(limitPerMin = 30) {
  const sb = await supabaseServer();
  const { data } = await sb.auth.getUser();
  const u = data.user; if (!u) return null;
  const now = Date.now(); const a = (hits.get(u.id) || []).filter((t) => now - t < 60000);
  if (a.length >= limitPerMin) return null; a.push(now); hits.set(u.id, a); return u;
}
