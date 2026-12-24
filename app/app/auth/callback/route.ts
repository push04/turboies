import { NextResponse } from 'next/server';
import { supabaseServer, supabaseAdminFetch } from '@/lib/supabase/server';
import { sendMail, mailReady } from '@/lib/mail';
import { welcomeEmail, firstName } from '@/lib/welcomeEmail';
/** One welcome email per new account, sent the first time the account signs in. Never blocks sign-in. */
async function welcome(user: any) {
  try {
    if (!mailReady() || !user?.email) return;
    if (Date.now() - new Date(user.created_at).getTime() > 3 * 86400_000) return;
    const r = await supabaseAdminFetch('/rest/v1/welcome_sent?on_conflict=user_id', { method: 'POST', headers: { 'Content-Type': 'application/json', Prefer: 'resolution=ignore-duplicates,return=representation' }, body: JSON.stringify({ user_id: user.id }) });
    const rows = await r.json().catch(() => []); if (!Array.isArray(rows) || !rows.length) return;
    const m = welcomeEmail(firstName(user.user_metadata, user.email), user.email);
    try { await sendMail(user.email, m.subject, m.html, m.text); } catch (e) { await supabaseAdminFetch(`/rest/v1/welcome_sent?user_id=eq.${user.id}`, { method: 'DELETE' }); console.error('welcome mail failed', (e as Error).message); }
  } catch (e) { console.error('welcome', (e as Error).message); }
}
// Finishes the Google (OAuth) sign-in: swaps the one-time code for a session cookie.
export async function GET(req: Request) {
  const u = new URL(req.url); const code = u.searchParams.get('code');
  const next = u.searchParams.get('next'); const dest = next && /^\/[^/\\]/.test(next) ? next : '/';
  let why0 = '';
  if (code) {
    const sb = await supabaseServer();
    const { data: ex, error } = await sb.auth.exchangeCodeForSession(code);
    if (!error) { await Promise.race([welcome(ex?.user), new Promise((r) => setTimeout(r, 6000))]); return NextResponse.redirect(new URL(dest, u.origin)); }
    why0 = error.message;
  }
  const why = (u.searchParams.get('error_description') || '') + (u.searchParams.get('error') || '');
  return NextResponse.redirect(new URL(/invite|college|domain|database error|signup|unexpected_failure/i.test(why) ? '/login?e=domain' : '/login?e=google&m=' + encodeURIComponent((why0 || why).slice(0, 120)), u.origin));
}
