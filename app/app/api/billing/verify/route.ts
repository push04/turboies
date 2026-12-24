import { NextResponse } from 'next/server';
import { requireUser } from '@/lib/auth';
import { fetchSubscription, verifyPaymentSig } from '@/lib/razorpay';
import { applyRazorpay, saveSub } from '@/lib/billing';
/** Called by the browser right after checkout. The signature proves Razorpay confirmed this payment; the webhook is the backup. */
export async function POST(req: Request) {
  const user = await requireUser(10); if (!user) return NextResponse.json({ error: 'unauthorized' }, { status: 401 });
  const b = await req.json().catch(() => ({})) as { razorpay_payment_id?: string; razorpay_subscription_id?: string; razorpay_signature?: string };
  if (!b.razorpay_payment_id || !b.razorpay_subscription_id || !b.razorpay_signature || !verifyPaymentSig(b.razorpay_payment_id, b.razorpay_subscription_id, b.razorpay_signature)) return NextResponse.json({ error: 'Payment could not be verified.' }, { status: 400 });
  try {
    const sub = await fetchSubscription(b.razorpay_subscription_id); if (sub?.notes?.user_id !== user.id) return NextResponse.json({ error: 'This payment belongs to another account.' }, { status: 403 });
    const a = applyRazorpay(sub); if (!a) return NextResponse.json({ error: 'Unknown subscription.' }, { status: 400 });
    await saveSub(a.uid, a.patch); return NextResponse.json({ ok: true });
  } catch (e: any) { return NextResponse.json({ error: e.message }, { status: 502 }); }
}
