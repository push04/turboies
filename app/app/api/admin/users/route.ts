import { NextResponse } from 'next/server';
import { requireAdmin } from '@/lib/admin';
import { supabaseAdminFetch } from '@/lib/supabase/server';
export async function GET() {
  if (!(await requireAdmin())) return NextResponse.json({ error: 'forbidden' }, { status: 403 });
  const r = await supabaseAdminFetch('/rest/v1/rpc/admin_users', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
  return NextResponse.json(await r.json(), { status: r.ok ? 200 : 502 });
}
/** { id, action: 'ban' | 'unban' | 'make_admin' | 'remove_admin' } */
export async function POST(req: Request) {
  const me = await requireAdmin(); if (!me) return NextResponse.json({ error: 'forbidden' }, { status: 403 });
  const { id, action } = await req.json().catch(() => ({})) as { id?: string; action?: string };
  if (!id || !/^[0-9a-f-]{36}$/.test(id)) return NextResponse.json({ error: 'bad id' }, { status: 400 });
  if (id === me.id && (action === 'ban' || action === 'remove_admin')) return NextResponse.json({ error: 'You cannot do that to your own account.' }, { status: 400 });
  if (action === 'ban' || action === 'unban') {
    const r = await supabaseAdminFetch(`/auth/v1/admin/users/${id}`, { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ban_duration: action === 'ban' ? '876000h' : 'none' }) });
    return NextResponse.json({ ok: r.ok }, { status: r.ok ? 200 : 502 });
  }
  if (action === 'make_admin') {
    const u = await (await supabaseAdminFetch(`/auth/v1/admin/users/${id}`)).json().catch(() => ({}));
    const r = await supabaseAdminFetch('/rest/v1/admins', { method: 'POST', headers: { 'Content-Type': 'application/json', Prefer: 'resolution=ignore-duplicates' }, body: JSON.stringify({ user_id: id, email: u?.email || null }) });
    return NextResponse.json({ ok: r.ok }, { status: r.ok ? 200 : 502 });
  }
  if (action === 'grant_plus' || action === 'revoke_plus') {
    const r = await supabaseAdminFetch('/rest/v1/subscriptions?on_conflict=user_id', { method: 'POST', headers: { 'Content-Type': 'application/json', Prefer: 'resolution=merge-duplicates' }, body: JSON.stringify({ user_id: id, plan: action === 'grant_plus' ? 'plus' : 'free', status: 'active', source: 'grant', current_period_end: null, razorpay_subscription_id: null, updated_at: new Date().toISOString() }) });
    return NextResponse.json({ ok: r.ok }, { status: r.ok ? 200 : 502 });
  }
  if (action === 'remove_admin') { const r = await supabaseAdminFetch(`/rest/v1/admins?user_id=eq.${id}`, { method: 'DELETE' }); return NextResponse.json({ ok: r.ok }, { status: r.ok ? 200 : 502 }); }
  return NextResponse.json({ error: 'unknown action' }, { status: 400 });
}
