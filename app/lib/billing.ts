import { supabaseAdminFetch } from './supabase/server';
import { bustSub } from './plans';
export async function saveSub(userId: string, patch: Record<string, unknown>) {
  const r = await supabaseAdminFetch('/rest/v1/subscriptions?on_conflict=user_id', { method: 'POST', headers: { 'Content-Type': 'application/json', Prefer: 'resolution=merge-duplicates' }, body: JSON.stringify({ user_id: userId, ...patch, updated_at: new Date().toISOString() }) });
  bustSub(userId); return r.ok;
}
/** Applies a Razorpay subscription object to our table. Plus while it is active/authenticated/charged; access runs to current_end. */
export function applyRazorpay(sub: any) {
  const uid = sub?.notes?.user_id as string | undefined; if (!uid) return null;
  const st = String(sub.status); const paid = ['active', 'authenticated', 'completed', 'cancelled', 'halted', 'paused', 'pending'].includes(st);
  const end = sub.current_end ? new Date(sub.current_end * 1000).toISOString() : null;
  const live = st === 'active' || (st === 'authenticated') || ((st === 'cancelled' || st === 'completed' || st === 'halted' || st === 'pending') && end && new Date(end) > new Date());
  return { uid, patch: { plan: live && paid ? 'plus' : 'free', status: st === 'created' ? 'created' : st === 'active' || st === 'authenticated' ? 'active' : st === 'completed' ? 'completed' : st === 'cancelled' ? 'cancelled' : st === 'halted' ? 'halted' : 'expired', plan_key: sub?.notes?.plan_key || null, source: 'razorpay', razorpay_subscription_id: sub.id, current_period_end: end } };
}
