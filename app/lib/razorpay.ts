import crypto from 'node:crypto';
import { PLAN_KEYS, type PlanKey } from './plans';
const id = () => process.env.RAZORPAY_KEY_ID || ''; const secret = () => process.env.RAZORPAY_KEY_SECRET || '';
export const razorpayReady = () => !!(id() && secret());
export const publicKeyId = () => id();
async function rzp(path: string, method = 'GET', body?: unknown) {
  const r = await fetch('https://api.razorpay.com/v1' + path, { method, headers: { Authorization: 'Basic ' + Buffer.from(`${id()}:${secret()}`).toString('base64'), 'Content-Type': 'application/json' }, body: body ? JSON.stringify(body) : undefined });
  const j = await r.json().catch(() => ({})); if (!r.ok) throw new Error(j?.error?.description || `Razorpay error ${r.status}`); return j;
}
const planIds = new Map<string, string>();
/** Finds the Razorpay plan for our plan key, creating it once if it does not exist. */
export async function planIdFor(key: PlanKey) {
  const hit = planIds.get(key); if (hit) return hit;
  const list = await rzp('/plans?count=100'); const found = (list.items || []).find((p: any) => p?.notes?.key === key);
  if (found) { planIds.set(key, found.id); return found.id as string; }
  const p = PLAN_KEYS[key];
  const made = await rzp('/plans', 'POST', { period: p.cycle === 'monthly' ? 'monthly' : 'yearly', interval: 1, item: { name: `Crankwise ${p.label}`, amount: p.amount * 100, currency: 'INR', description: p.label }, notes: { key } });
  planIds.set(key, made.id); return made.id as string;
}
export async function createSubscription(key: PlanKey, userId: string, email: string) {
  const plan_id = await planIdFor(key); const cycle = PLAN_KEYS[key].cycle;
  return rzp('/subscriptions', 'POST', { plan_id, total_count: cycle === 'monthly' ? 120 : 10, customer_notify: 1, notes: { user_id: userId, plan_key: key, email } });
}
export const fetchSubscription = (sid: string) => rzp(`/subscriptions/${sid}`);
export const cancelSubscription = (sid: string, atCycleEnd = true) => rzp(`/subscriptions/${sid}/cancel`, 'POST', { cancel_at_cycle_end: atCycleEnd ? 1 : 0 });
const safeEq = (a: string, b: string) => { const x = Buffer.from(a), y = Buffer.from(b); return x.length === y.length && crypto.timingSafeEqual(x, y); };
export const verifyPaymentSig = (paymentId: string, subId: string, sig: string) => safeEq(crypto.createHmac('sha256', secret()).update(`${paymentId}|${subId}`).digest('hex'), sig || '');
export const verifyWebhookSig = (raw: string, sig: string) => { const s = process.env.RAZORPAY_WEBHOOK_SECRET || ''; return !!s && safeEq(crypto.createHmac('sha256', s).update(raw).digest('hex'), sig || ''); };
