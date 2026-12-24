import { NextResponse } from 'next/server';
import { requireUser, withinDailyCap } from '@/lib/auth';
import { supabaseAdminFetch } from '@/lib/supabase/server';
/** /api/img?p=crops/ESE-2019-P2-Q015.png -> redirect to a 10-minute signed URL of the private bucket */
export async function GET(req: Request) {
  const user = await requireUser(300); if (!user) return new NextResponse(null, { status: 401 });
  const p = new URL(req.url).searchParams.get('p') || '';
  if (!/^(crops|figures)\/[A-Za-z0-9_.\-]+\.png$/.test(p)) return new NextResponse(null, { status: 400 });
  if (!(await withinDailyCap(user.id, 'img', 1500))) return new NextResponse(null, { status: 429, headers: { 'Retry-After': '3600' } });
  const r = await supabaseAdminFetch(`/storage/v1/object/sign/question-images/${p}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ expiresIn: 600 }) });
  if (!r.ok) return new NextResponse(null, { status: 404 });
  const { signedURL } = await r.json();
  return NextResponse.redirect(process.env.NEXT_PUBLIC_SUPABASE_URL + '/storage/v1' + signedURL, { status: 302, headers: { 'Cache-Control': 'private, max-age=300' } });
}
