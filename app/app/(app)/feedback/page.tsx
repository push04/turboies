'use client';
import { useEffect, useRef, useState } from 'react';
import Icon from '@/components/Icon';
import { supabaseBrowser } from '@/lib/supabase/client';

const CATS: [string, string][] = [['bug', 'Something is broken'], ['idea', 'An idea'], ['question', 'A question is wrong'], ['other', 'Something else']];
type Mine = { id: number; category: string; message: string; status: string; created_at: string };
export default function Feedback() {
  const sb = useRef(supabaseBrowser()).current;
  const [cat, setCat] = useState('idea'); const [rating, setRating] = useState(0); const [msg, setMsg] = useState(''); const [busy, setBusy] = useState(false); const [done, setDone] = useState(false); const [err, setErr] = useState(''); const [mine, setMine] = useState<Mine[]>([]);
  const refresh = () => sb.from('feedback').select('id,category,message,status,created_at').order('created_at', { ascending: false }).limit(10).then(({ data }) => setMine((data as Mine[]) || []));
  useEffect(() => { refresh(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const send = async (e: React.FormEvent) => {
    e.preventDefault(); setErr(''); const text = msg.trim(); if (text.length < 3) return setErr('Write a few words so we know what you mean.');
    setBusy(true); const { data: u } = await sb.auth.getUser();
    const { error } = await sb.from('feedback').insert({ category: cat, rating: rating || null, message: text, email: u.user?.email || null, page: document.referrer ? new URL(document.referrer).pathname : null });
    setBusy(false); if (error) return setErr('Could not send that. Try again in a moment.');
    setMsg(''); setRating(0); setDone(true); refresh(); setTimeout(() => setDone(false), 4000);
  };
  return (
    <div className="page" style={{ maxWidth: 720 }}>
      <div className="sub" style={{ marginBottom: 16 }}>Tell us what to fix or add. Report a specific wrong question from its own page so we can find it quickly. Everything here is read by a person.</div>
      <form className="panel" onSubmit={send} style={{ marginBottom: 16 }}>
        <div className="field"><span className="label">What is this about</span><div className="seg" role="group" aria-label="Category">{CATS.map(([k, l]) => <button type="button" key={k} aria-pressed={cat === k} onClick={() => setCat(k)}>{l}</button>)}</div></div>
        <div className="field"><span className="label">How is it going so far (optional)</span><div className="rate" role="group" aria-label="Rating">{[1, 2, 3, 4, 5].map((n) => <button type="button" key={n} aria-pressed={rating === n} className={n <= rating ? 'on' : ''} onClick={() => setRating(rating === n ? 0 : n)} aria-label={`${n} of 5`}>{n}</button>)}</div></div>
        <label className="field"><span className="label">Your message</span><textarea className="in" rows={5} maxLength={2000} value={msg} onChange={(e) => setMsg(e.target.value)} placeholder="What happened, what you expected, or what you would like to see." /></label>
        <div className="sub" style={{ marginBottom: 10 }}>{msg.length} / 2000</div>
        {err && <div className="err" role="alert" style={{ marginBottom: 10 }}>{err}</div>}
        {done && <div className="verdict ok" role="status" style={{ marginBottom: 10 }}><Icon n="check" size={18} /> Sent. Thank you.</div>}
        <div className="acts"><button className="btn solid" disabled={busy}><Icon n="send" size={18} /><span>{busy ? 'Sending' : 'Send feedback'}</span></button></div>
      </form>
      {mine.length > 0 && <section className="panel"><h2><span>Your recent messages</span></h2><ul className="list">{mine.map((m) => <li key={m.id}><span style={{ whiteSpace: 'pre-wrap' }}>{m.message.slice(0, 140)}{m.message.length > 140 ? '...' : ''}</span><span className={'chip ' + (m.status === 'done' ? 'ok' : '')}>{m.status === 'new' ? 'sent' : m.status === 'seen' ? 'read' : 'done'}</span></li>)}</ul></section>}
    </div>
  );
}
