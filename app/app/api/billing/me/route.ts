import { NextResponse } from 'next/server';
import { requireUser } from '@/lib/auth';
import { getSub, isPlus, offerFor, PLAN_KEYS, LIMITS, LAUNCH } from '@/lib/plans';
import { razorpayReady } from '@/lib/razorpay';
export async function GET() {
  const user = await requireUser(40); if (!user) return NextResponse.json({ error: 'unauthorized' }, { status: 401 });
  const sub = await getSub(user.id, true); const o = await offerFor(user.email);
  return NextResponse.json({ plus: isPlus(sub), status: sub.status, source: sub.source, periodEnd: sub.current_period_end, planKey: sub.plan_key, ready: razorpayReady(),
    offer: { gsv: o.gsv, monthly: { key: o.monthly, amount: PLAN_KEYS[o.monthly].amount }, yearly: { key: o.yearly, amount: PLAN_KEYS[o.yearly].amount }, launchSeatsLeft: o.launchSeatsLeft, launchEnds: LAUNCH.endsAt }, limits: LIMITS });
}
