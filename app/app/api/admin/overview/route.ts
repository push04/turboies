import { NextResponse } from 'next/server';
import { requireAdmin } from '@/lib/admin';
import { supabaseAdminFetch } from '@/lib/supabase/server';
export async function GET() {
  if (!(await requireAdmin())) return NextResponse.json({ error: 'forbidden' }, { status: 403 });
  const r = await supabaseAdminFetch('/rest/v1/rpc/admin_overview', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
  return NextResponse.json(await r.json(), { status: r.ok ? 200 : 502 });
}
