import { NextResponse } from 'next/server';
import { requireUser } from '@/lib/auth';
import { getSub, isPlus, offerFor, PLAN_KEYS } from '@/lib/plans';
import { createSubscription, razorpayReady, publicKeyId } from '@/lib/razorpay';
import { saveSub } from '@/lib/billing';
export const maxDuration = 30;
export async function POST(req: Request) {
  const user = await requireUser(6); if (!user) return NextResponse.json({ error: 'unauthorized or rate limited' }, { status: 401 });
  if (!razorpayReady()) return NextResponse.json({ error: 'Payments are not switched on yet. Please check back soon.' }, { status: 503 });
  const { cycle } = await req.json().catch(() => ({})) as { cycle?: string };
  if (cycle !== 'monthly' && cycle !== 'yearly') return NextResponse.json({ error: 'Choose monthly or yearly.' }, { status: 400 });
  const cur = await getSub(user.id, true); if (isPlus(cur) && cur.status === 'active') return NextResponse.json({ error: 'You already have Plus.' }, { status: 409 });
  const o = await offerFor(user.email); const key = cycle === 'monthly' ? o.monthly : o.yearly;
  try {
    const sub = await createSubscription(key, user.id, user.email || '');
    if (!cur.current_period_end || cur.plan !== 'plus') await saveSub(user.id, { plan: 'free', status: 'created', plan_key: key, source: 'razorpay', razorpay_subscription_id: sub.id });
    return NextResponse.json({ subscription_id: sub.id, key: publicKeyId(), amount: PLAN_KEYS[key].amount, label: PLAN_KEYS[key].label, email: user.email });
  } catch (e: any) { return NextResponse.json({ error: e.message || 'Could not start the payment.' }, { status: 502 }); }
}
