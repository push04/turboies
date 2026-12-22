import { NextResponse } from 'next/server';
import { supabaseServer } from '@/lib/supabase/server';
// Finishes the Google (OAuth) sign-in: swaps the one-time code for a session cookie.
export async function GET(req: Request) {
  const u = new URL(req.url); const code = u.searchParams.get('code');
  const next = u.searchParams.get('next'); const dest = next && /^\/[^/\\]/.test(next) ? next : '/';
  if (code) {
    const sb = await supabaseServer();
    const { error } = await sb.auth.exchangeCodeForSession(code);
    if (!error) return NextResponse.redirect(new URL(dest, u.origin));
  }
  return NextResponse.redirect(new URL('/login?e=google', u.origin));
}
