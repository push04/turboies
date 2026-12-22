'use client';
import { useEffect, useRef, useState } from 'react';
import Icon from '@/components/Icon';
import Voice from '@/components/Voice';
import Rich from '@/components/Rich';
type M = { role: 'user' | 'model'; text: string };
export default function Ask() {
  const [msgs, setMsgs] = useState<M[]>([]); const [text, setText] = useState(''); const [busy, setBusy] = useState(false); const [err, setErr] = useState(''); const [qid, setQid] = useState('');
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => { setQid(new URLSearchParams(location.search).get('q') || ''); }, []);
  useEffect(() => { end.current?.scrollIntoView({ behavior: 'smooth' }); }, [msgs, busy]);
  const send = async (e?: React.FormEvent) => {
    e?.preventDefault(); const p = text.trim(); if (!p || busy) return; setErr(''); setBusy(true); setText('');
    const history = msgs; setMsgs([...msgs, { role: 'user', text: p }]);
    try {
      const r = await fetch('/api/ask', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ prompt: p, qid: msgs.length === 0 ? qid : '', history }) });
      const j = await r.json(); if (!r.ok) throw new Error(j.error || 'Request failed'); setMsgs((m) => [...m, { role: 'model', text: j.text }]);
    } catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  };
  return (
    <div className="page" style={{ maxWidth: 820 }}>
      <section className="panel">
        <h2><span>Ask</span>{qid && <span className="chip">{qid.replace('ESE-', '')} attached</span>}</h2>
        {msgs.length === 0 && <div className="empty">Ask about a concept, a derivation or a question. {qid ? 'The attached question image is sent with your first message.' : 'Open a question and press Ask AI to attach it.'}</div>}
        {msgs.map((m, i) => <div className="msg" key={i}><span className="label">{m.role === 'user' ? 'You' : 'Tutor'}</span>{m.role === 'model' ? <Rich text={m.text} /> : <div style={{ whiteSpace: 'pre-wrap' }}>{m.text}</div>}</div>)}
        {busy && <div className="msg"><span className="label">Tutor</span><span className="dots"><span /><span /><span /></span></div>}
        {err && <div className="err" role="alert">{err}</div>}<div ref={end} />
        <form onSubmit={send} style={{ display: 'flex', gap: 8, marginTop: 14, alignItems: 'flex-end' }}>
          <textarea className="ta" style={{ minHeight: 48, flex: 1 }} rows={2} value={text} placeholder="Type or dictate" onChange={(e) => setText(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) send(e); }} />
          <Voice onText={(t) => setText((x) => (x ? x + ' ' : '') + t)} onError={setErr} />
          <button className="btn solid" disabled={busy || !text.trim()} aria-label="Send"><Icon n="send" size={18} /></button>
        </form>
      </section>
    </div>
  );
}
