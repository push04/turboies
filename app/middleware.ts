import { createServerClient } from '@supabase/ssr';
import { NextResponse, type NextRequest } from 'next/server';
export async function middleware(req: NextRequest) {
  if (!process.env.NEXT_PUBLIC_SUPABASE_URL || !process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY)
    return new NextResponse('Crankwise is not configured: set NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY in the host environment.', { status: 503 });
  let res = NextResponse.next({ request: req });
  const sb = createServerClient(process.env.NEXT_PUBLIC_SUPABASE_URL!, process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY!, {
    cookies: {
      getAll: () => req.cookies.getAll(),
      setAll: (list) => { list.forEach(({ name, value }) => req.cookies.set(name, value)); res = NextResponse.next({ request: req }); list.forEach(({ name, value, options }) => res.cookies.set(name, value, options)); },
    },
  });
  let data: { user: unknown } = { user: null };
  try { data = (await sb.auth.getUser()).data; } catch { /* network or auth outage: treat as signed out */ }
  // If Supabase falls back to the Site URL, the one-time code arrives on / or /login instead of /auth/callback. Send it on.
  const pth = req.nextUrl.pathname;
  if (req.nextUrl.searchParams.has('code') && pth !== '/auth/callback' && !pth.startsWith('/api')) { const u = req.nextUrl.clone(); u.pathname = '/auth/callback'; return NextResponse.redirect(u); }
  if (!data.user && req.nextUrl.searchParams.has('error_description') && pth !== '/login' && !pth.startsWith('/api')) { const u = req.nextUrl.clone(); u.pathname = '/auth/callback'; return NextResponse.redirect(u); }
  const path = req.nextUrl.pathname; const isLogin = path.startsWith('/login');
  if (!data.user && path === '/') return NextResponse.rewrite(new URL('/welcome', req.url));
  const open = isLogin || path === '/welcome' || path === '/invite' || path === '/privacy' || path === '/terms' || path === '/pricing' || path === '/refunds' || path === '/contact' || path === '/api/billing/webhook' || /^\/google[0-9a-f]+\.html$/.test(path) || path === '/api/signup' || path === '/auth/callback';
  if (!data.user && !open) return NextResponse.redirect(new URL('/login', req.url));
  if (data.user && isLogin) return NextResponse.redirect(new URL('/', req.url));
  return res;
}
export const config = { matcher: ['/((?!_next/static|_next/image|favicon.ico|.*\\.(?:png|svg|jpg|jpeg|ico|webp|webmanifest|txt|html)$).*)'] };
