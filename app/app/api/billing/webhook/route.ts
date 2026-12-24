import { NextResponse } from 'next/server';
import { verifyWebhookSig } from '@/lib/razorpay';
import { applyRazorpay, saveSub } from '@/lib/billing';
import { supabaseAdminFetch } from '@/lib/supabase/server';
/** Razorpay calls this when a payment succeeds, renews, fails or is cancelled. Signed with RAZORPAY_WEBHOOK_SECRET. */
export async function POST(req: Request) {
  const raw = await req.text(); if (!verifyWebhookSig(raw, req.headers.get('x-razorpay-signature') || '')) return new NextResponse('bad signature', { status: 400 });
  const evId = req.headers.get('x-razorpay-event-id') || ''; let ev: any; try { ev = JSON.parse(raw); } catch { return new NextResponse('bad json', { status: 400 }); }
  if (evId) { const r = await supabaseAdminFetch('/rest/v1/billing_events?on_conflict=event_id', { method: 'POST', headers: { 'Content-Type': 'application/json', Prefer: 'resolution=ignore-duplicates,return=representation' }, body: JSON.stringify({ event_id: evId, kind: ev.event, payload: ev }) }); const rows = await r.json().catch(() => []); if (Array.isArray(rows) && !rows.length) return NextResponse.json({ ok: true, duplicate: true }); }
  const sub = ev?.payload?.subscription?.entity; if (sub && String(ev.event).startsWith('subscription.')) { const a = applyRazorpay(sub); if (a) await saveSub(a.uid, a.patch); }
  return NextResponse.json({ ok: true });
}
