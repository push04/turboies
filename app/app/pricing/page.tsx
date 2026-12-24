'use client';
import Link from 'next/link';
import { useEffect, useState } from 'react';
import Script from 'next/script';
import Icon from '@/components/Icon';
import ThemeToggle from '@/components/ThemeToggle';

type Me = { plus: boolean; status: string; source: string; periodEnd: string | null; ready: boolean; offer: { gsv: boolean; monthly: { amount: number }; yearly: { amount: number }; launchSeatsLeft: number; launchEnds: string } } | null;
const ROWS: [string, string, string][] = [
  ['Previous-year questions with answers', 'All of them', 'All of them'],
  ['Questions you can answer a day', '80', 'Unlimited'],
  ['Mock tests', '3 a week', 'Unlimited'],
  ['Search', '100 a day', 'Unlimited'],
  ['Weak topics and review schedule', 'Included', 'Included'],
  ['AI tutor answers', '8 a day', '60 a day'],
  ['Generated practice questions', '3 sets a day', '15 sets a day'],
  ['Spoken lessons (Listen)', '2 a month', '12 a month'],
  ['New GATE and other-exam papers as they are added', 'Later', 'First'],
];
const date = (s: string | null) => (s ? new Date(s).toLocaleDateString('en-IN', { day: 'numeric', month: 'long', year: 'numeric' }) : '');
export default function Pricing() {
  const [me, setMe] = useState<Me>(null); const [signedIn, setSignedIn] = useState<boolean | null>(null); const [msg, setMsg] = useState(''); const [busy, setBusy] = useState(false);
  const load = () => fetch('/api/billing/me').then(async (r) => { if (r.status === 401) { setSignedIn(false); return; } setSignedIn(true); setMe(await r.json()); }).catch(() => setSignedIn(false));
  useEffect(() => { load(); }, []);
  const gsv = me?.offer.gsv; const m = me?.offer.monthly.amount ?? 99; const y = me?.offer.yearly.amount ?? 599;
  const buy = async (cycle: 'monthly' | 'yearly') => {
    setMsg(''); setBusy(true);
    try {
      const r = await fetch('/api/billing/checkout', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ cycle }) }); const j = await r.json(); if (!r.ok) throw new Error(j.error || 'Could not start the payment.');
      const Rz = (window as any).Razorpay; if (!Rz) throw new Error('The payment window did not load. Check your connection and try again.');
      new Rz({ key: j.key, subscription_id: j.subscription_id, name: 'Crankwise', description: j.label, prefill: { email: j.email }, theme: { color: '#111111' },
        handler: async (resp: any) => { const v = await fetch('/api/billing/verify', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(resp) }); if (v.ok) { setMsg('Payment received. Plus is on.'); load(); } else setMsg('We could not confirm the payment yet. If money was taken, Plus turns on within a few minutes, or write to us.'); },
        modal: { ondismiss: () => setBusy(false) } }).open();
    } catch (e: any) { setMsg(e.message); setBusy(false); }
  };
  const cancel = async () => { if (!confirm('Cancel Plus? You keep it until the end of the period you paid for.')) return; const r = await fetch('/api/billing/cancel', { method: 'POST' }); const j = await r.json(); setMsg(r.ok ? 'Cancelled. Plus stays until the end of your paid period.' : j.error); load(); };
  return (
    <div className="lp">
      <Script src="https://checkout.razorpay.com/v1/checkout.js" strategy="lazyOnload" />
      <header className="lp-bar"><Link href="/" className="lp-brand"><Icon n="logo" size={28} /><b>Crankwise</b></Link><nav aria-label="Account"><ThemeToggle />{signedIn ? <Link href="/" className="lp-link">Back to the app</Link> : <Link href="/login" className="lp-link">Sign in</Link>}</nav></header>
      <main>
        <article className="legal" style={{ maxWidth: 860 }}>
          <p className="label">Pricing</p><h1>Free to practise. Plus when you want no limits.</h1>
          <p>Every previous-year question with its answer is free. Plus removes the daily limits and gives you more of the AI help. Prices are in Indian rupees and include all taxes.</p>
          {gsv && <p className="notice">Your GSV email gets half price on Plus.</p>}
          {me && me.offer.launchSeatsLeft > 0 && <p className="notice">Launch offer: the first year of Plus for ₹399, for the next {me.offer.launchSeatsLeft} students, until {date(me.offer.launchEnds)}.</p>}
          <div className="plans">
            <section className="plan"><h2>Free</h2><div className="amt">₹0</div><p className="sub">For daily practice.</p></section>
            <section className="plan feat"><h2>Plus</h2><div className="amt">₹{m}<span> a month</span></div><div className="amt2">or ₹{y} for a year{y < 599 ? ` (instead of ₹599)` : ''}</div>
              {me?.plus ? <p className="sub" style={{ marginTop: 10 }}>You have Plus{me.periodEnd ? ` until ${date(me.periodEnd)}` : ''}{me.status === 'cancelled' ? ' (cancelled, no more charges).' : '.'}</p> : signedIn ? <div className="acts" style={{ marginTop: 14 }}><button className="btn solid" disabled={busy || !me?.ready} onClick={() => buy('yearly')}><span>Get Plus for a year</span></button><button className="btn ghost" disabled={busy || !me?.ready} onClick={() => buy('monthly')}><span>Month by month</span></button></div> : <div className="acts" style={{ marginTop: 14 }}><Link className="btn solid" href="/login"><span>Sign in to get Plus</span></Link></div>}
              {signedIn && me && !me.ready && <p className="sub" style={{ marginTop: 8 }}>Payments are not switched on yet.</p>}
              {me?.plus && me.source === 'razorpay' && me.status === 'active' && <p style={{ marginTop: 10 }}><button className="linkbtn" onClick={cancel}>Cancel my subscription</button></p>}
            </section>
          </div>
          {msg && <div className="verdict ok" role="status" style={{ marginTop: 12 }}>{msg}</div>}
          <table className="cmp"><thead><tr><th></th><th>Free</th><th>Plus</th></tr></thead><tbody>{ROWS.map(([a, f, p]) => <tr key={a}><td>{a}</td><td>{f}</td><td>{p}</td></tr>)}</tbody></table>
          <h2>How it works</h2>
          <ul><li>Payment is by UPI, card or net banking through Razorpay. We never see your card or bank details.</li><li>Monthly and yearly plans renew by themselves until you cancel. You can cancel at any time from this page, and Plus stays until the end of the period you paid for.</li><li>Our <Link href="/refunds">refund and cancellation policy</Link> explains when you get your money back. Questions? <Link href="/contact">Contact us</Link>.</li></ul>
        </article>
      </main>
      <footer className="lp-foot"><span><Link href="/privacy">Privacy</Link> · <Link href="/terms">Terms</Link> · <Link href="/refunds">Refunds</Link> · <Link href="/contact">Contact</Link></span><span className="label">Not affiliated with UPSC, GATE or any exam body.</span></footer>
    </div>
  );
}
