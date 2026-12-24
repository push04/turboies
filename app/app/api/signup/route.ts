import { NextResponse } from 'next/server';
import { supabaseAdminFetch } from '@/lib/supabase/server';
import { serverSettings } from '@/lib/admin';
export const maxDuration = 20;
// Creates an already-confirmed account on the server, so sign-up never depends on email delivery.
const hits = new Map<string, number[]>();
export async function POST(req: Request) {
  const ip = (req.headers.get('x-forwarded-for') || 'local').split(',')[0].trim();
  const now = Date.now(); const recent = (hits.get(ip) || []).filter((t) => now - t < 3600_000);
  if (recent.length >= 6) return NextResponse.json({ error: 'Too many sign-ups from this network. Try again in an hour.' }, { status: 429 });
  hits.set(ip, [...recent, now]);
  const { id, password, name } = await req.json().catch(() => ({})) as { id?: string; password?: string; name?: string };
  const raw = (id || '').trim().toLowerCase();
  const isEmail = /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(raw);
  if (!isEmail && !/^[a-z0-9_.]{3,24}$/.test(raw)) return NextResponse.json({ error: 'Use 3 to 24 letters, numbers, dots or underscores for the username, or a valid email.' }, { status: 400 });
  if (!password || password.length < 8 || password.length > 72) return NextResponse.json({ error: 'The password needs 8 to 72 characters.' }, { status: 400 });
  const email = isEmail ? raw : `${raw}@crankwise.online`;
  if (isEmail) { const dom = raw.split('@')[1]; const st = await serverSettings(); if (!st.signups_open) return NextResponse.json({ error: 'Sign-ups are closed right now.' }, { status: 403 }); if (st.restrict_domain && !st.allowed_emails.includes(raw) && !st.allowed_domains.some((d) => dom === d || dom.endsWith('.' + d))) return NextResponse.json({ error: 'Invite only for GSV students.' }, { status: 403 }); }
  else return NextResponse.json({ error: 'Sign up with your email address.' }, { status: 403 });
  const r = await supabaseAdminFetch('/auth/v1/admin/users', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password, email_confirm: true, user_metadata: { username: isEmail ? raw.split('@')[0] : raw, name: (name || '').slice(0, 60) }, app_metadata: { roles: ['user'] } }),
  });
  if (r.ok) return NextResponse.json({ ok: true });
  const j = await r.json().catch(() => ({}));
  if (r.status === 422 || /already/i.test(j?.msg || j?.message || '')) return NextResponse.json({ error: 'That name is already taken. Choose another or sign in.' }, { status: 409 });
  return NextResponse.json({ error: 'Could not create the account. Try again.' }, { status: 502 });
}
