import { NextResponse } from 'next/server';
import { requireUser } from '@/lib/auth';
import { getSub } from '@/lib/plans';
import { cancelSubscription, fetchSubscription } from '@/lib/razorpay';
import { applyRazorpay, saveSub } from '@/lib/billing';
export async function POST() {
  const user = await requireUser(5); if (!user) return NextResponse.json({ error: 'unauthorized' }, { status: 401 });
  const s = await getSub(user.id, true); const { supabaseAdminFetch } = await import('@/lib/supabase/server');
  const r = await supabaseAdminFetch(`/rest/v1/subscriptions?user_id=eq.${user.id}&select=razorpay_subscription_id,source`); const row = (await r.json())?.[0];
  if (!row?.razorpay_subscription_id || row.source !== 'razorpay') return NextResponse.json({ error: 'There is no paid subscription to cancel.' }, { status: 400 });
  try { await cancelSubscription(row.razorpay_subscription_id, true); const sub = await fetchSubscription(row.razorpay_subscription_id); const a = applyRazorpay(sub); if (a) await saveSub(a.uid, { ...a.patch, status: 'cancelled' }); return NextResponse.json({ ok: true, until: s.current_period_end }); }
  catch (e: any) { return NextResponse.json({ error: e.message || 'Could not cancel. Write to us and we will do it.' }, { status: 502 }); }
}
