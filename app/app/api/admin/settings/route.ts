import { NextResponse } from 'next/server';
import { requireAdmin, bustSettings } from '@/lib/admin';
import { supabaseAdminFetch } from '@/lib/supabase/server';
import { FEATURES } from '@/lib/flags';
const okDomain = (d: unknown) => typeof d === 'string' && /^[a-z0-9.-]+\.[a-z]{2,}$/i.test(d.trim());
const okEmail = (e: unknown) => typeof e === 'string' && /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(e.trim());
export async function GET() {
  if (!(await requireAdmin())) return NextResponse.json({ error: 'forbidden' }, { status: 403 });
  const r = await supabaseAdminFetch('/rest/v1/app_settings?select=key,value'); return NextResponse.json(await r.json());
}
/** body: any of { features, announcement, signups_open, allowed_domains, allowed_emails } */
export async function POST(req: Request) {
  if (!(await requireAdmin())) return NextResponse.json({ error: 'forbidden' }, { status: 403 });
  const b = await req.json().catch(() => ({})) as Record<string, any>; const rows: { key: string; value: unknown }[] = [];
  if (b.features && typeof b.features === 'object') rows.push({ key: 'features', value: Object.fromEntries(FEATURES.map((f) => [f.key, b.features[f.key] !== false])) });
  if (b.announcement && typeof b.announcement === 'object') rows.push({ key: 'announcement', value: { on: !!b.announcement.on, text: String(b.announcement.text || '').slice(0, 280) } });
  if (typeof b.signups_open === 'boolean') rows.push({ key: 'signups_open', value: b.signups_open });
  if (typeof b.restrict_domain === 'boolean') rows.push({ key: 'restrict_domain', value: b.restrict_domain });
  if (Array.isArray(b.allowed_domains)) { const v = [...new Set(b.allowed_domains.map((d: string) => String(d).trim().toLowerCase()))]; if (!v.length || !v.every(okDomain)) return NextResponse.json({ error: 'Keep at least one valid domain, such as gsv.ac.in.' }, { status: 400 }); rows.push({ key: 'allowed_domains', value: v }); }
  if (Array.isArray(b.allowed_emails)) { const v = [...new Set(b.allowed_emails.map((d: string) => String(d).trim().toLowerCase()))]; if (!v.every(okEmail)) return NextResponse.json({ error: 'One of the emails is not valid.' }, { status: 400 }); rows.push({ key: 'allowed_emails', value: v }); }
  if (!rows.length) return NextResponse.json({ error: 'nothing to save' }, { status: 400 });
  const r = await supabaseAdminFetch('/rest/v1/app_settings?on_conflict=key', { method: 'POST', headers: { 'Content-Type': 'application/json', Prefer: 'resolution=merge-duplicates' }, body: JSON.stringify(rows.map((x) => ({ ...x, updated_at: new Date().toISOString() }))) });
  bustSettings(); return NextResponse.json({ ok: r.ok }, { status: r.ok ? 200 : 502 });
}
