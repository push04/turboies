import { supabaseServer, supabaseAdminFetch } from './supabase/server';
import { merge, type Settings } from './flags';
/** The signed-in user, only if they are an admin. Every admin route starts here. */
export async function requireAdmin() {
  const sb = await supabaseServer(); const { data } = await sb.auth.getUser(); const u = data.user; if (!u) return null;
  const r = await supabaseAdminFetch(`/rest/v1/admins?user_id=eq.${u.id}&select=user_id`); if (!r.ok) return null;
  const rows = await r.json().catch(() => []); return Array.isArray(rows) && rows.length ? u : null;
}
let cache: { at: number; s: Settings } | null = null;
/** Settings for server code (30 s cache). Used to refuse calls to a feature the admin switched off. */
export async function serverSettings(): Promise<Settings> {
  if (cache && Date.now() - cache.at < 30_000) return cache.s;
  try { const r = await supabaseAdminFetch('/rest/v1/app_settings?select=key,value'); const s = merge(await r.json()); cache = { at: Date.now(), s }; return s; }
  catch { return cache?.s || merge([]); }
}
export const bustSettings = () => { cache = null; };
export async function featureOn(key: string) { return (await serverSettings()).features[key] !== false; }
