import { supabaseAdminFetch } from './supabase/server';
/** Prices are in rupees. The server always works out the price; the browser only chooses a plan key. */
export type Cycle = 'monthly' | 'yearly';
export const PRICES = { monthly: 99, yearly: 599, gsvMonthly: 49, gsvYearly: 299, launchYearly: 399 };
export const LAUNCH = { seats: 200, endsAt: '2027-03-31T23:59:59+05:30' };
export const LIMITS = {
  free: { ai: 8, generate: 3, listenMonth: 2 },
  plus: { ai: 60, generate: 15, listenMonth: 12 },
} as const;
export const isGsv = (email?: string | null) => !!email && email.toLowerCase().endsWith('@gsv.ac.in');
export type PlanKey = 'monthly_99' | 'yearly_599' | 'monthly_49' | 'yearly_299' | 'yearly_399';
export const PLAN_KEYS: Record<PlanKey, { cycle: Cycle; amount: number; label: string }> = {
  monthly_99: { cycle: 'monthly', amount: 99, label: 'Plus, monthly' }, yearly_599: { cycle: 'yearly', amount: 599, label: 'Plus, yearly' },
  monthly_49: { cycle: 'monthly', amount: 49, label: 'Plus, monthly (GSV)' }, yearly_299: { cycle: 'yearly', amount: 299, label: 'Plus, yearly (GSV)' },
  yearly_399: { cycle: 'yearly', amount: 399, label: 'Plus, yearly (launch offer)' },
};
export async function launchSeatsLeft() {
  if (Date.now() > new Date(LAUNCH.endsAt).getTime()) return 0;
  try { const r = await supabaseAdminFetch('/rest/v1/subscriptions?plan_key=eq.yearly_399&select=user_id', { headers: { Prefer: 'count=exact', Range: '0-0' } }); const n = Number((r.headers.get('content-range') || '').split('/')[1] || 0); return Math.max(0, LAUNCH.seats - n); } catch { return 0; }
}
/** Which plan keys this person may buy, and the best price for each cycle. */
export async function offerFor(email?: string | null) {
  const gsv = isGsv(email); const seats = await launchSeatsLeft();
  const monthly: PlanKey = gsv ? 'monthly_49' : 'monthly_99';
  let yearly: PlanKey = gsv ? 'yearly_299' : 'yearly_599'; if (seats > 0 && PLAN_KEYS.yearly_399.amount < PLAN_KEYS[yearly].amount) yearly = 'yearly_399';
  return { monthly, yearly, gsv, launchSeatsLeft: seats };
}
type Sub = { plan: 'free' | 'plus'; status: string; current_period_end: string | null; plan_key: string | null; source: string };
const cache = new Map<string, { at: number; v: Sub }>();
export async function getSub(userId: string, fresh = false): Promise<Sub> {
  const c = cache.get(userId); if (!fresh && c && Date.now() - c.at < 60_000) return c.v;
  let v: Sub = { plan: 'free', status: 'active', current_period_end: null, plan_key: null, source: 'razorpay' };
  try { const r = await supabaseAdminFetch(`/rest/v1/subscriptions?user_id=eq.${userId}&select=plan,status,current_period_end,plan_key,source`); const rows = await r.json(); if (Array.isArray(rows) && rows[0]) v = rows[0]; } catch { /* free on error */ }
  cache.set(userId, { at: Date.now(), v }); return v;
}
export const bustSub = (userId: string) => cache.delete(userId);
/** Plus while paid up (a cancelled plan keeps access until the period ends). */
export function isPlus(s: Sub) {
  if (s.plan !== 'plus') return false;
  if (s.source === 'grant' && s.status === 'active' && !s.current_period_end) return true;
  if (!s.current_period_end) return s.status === 'active';
  return new Date(s.current_period_end).getTime() + 86_400_000 > Date.now() && s.status !== 'expired';
}
export async function limitsFor(userId: string) { return isPlus(await getSub(userId)) ? LIMITS.plus : LIMITS.free; }
