import { NextResponse } from 'next/server';
import { requireAdmin } from '@/lib/admin';
import { supabaseAdminFetch } from '@/lib/supabase/server';
export async function GET() {
  if (!(await requireAdmin())) return NextResponse.json({ error: 'forbidden' }, { status: 403 });
  const r = await supabaseAdminFetch('/rest/v1/feedback?select=id,email,category,rating,message,page,status,created_at&order=created_at.desc&limit=300'); return NextResponse.json(await r.json());
}
export async function PATCH(req: Request) {
  if (!(await requireAdmin())) return NextResponse.json({ error: 'forbidden' }, { status: 403 });
  const { id, status } = await req.json().catch(() => ({})) as { id?: number; status?: string };
  if (!Number.isInteger(id) || !['new', 'seen', 'done'].includes(status || '')) return NextResponse.json({ error: 'bad request' }, { status: 400 });
  const r = await supabaseAdminFetch(`/rest/v1/feedback?id=eq.${id}`, { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ status }) });
  return NextResponse.json({ ok: r.ok }, { status: r.ok ? 200 : 502 });
}
