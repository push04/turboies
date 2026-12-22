'use client';
import { useEffect, useRef, useState } from 'react';
import Icon from '@/components/Icon';
import Voice from '@/components/Voice';
import Rich from '@/components/Rich';
type M = { role: 'user' | 'model'; text: string; images?: string[] };
// downscale a photo to <=1600px JPEG so it stays small on mobile data
async function shrink(f: File): Promise<string> {
  const bmp = await createImageBitmap(f); const k = Math.min(1, 1600 / Math.max(bmp.width, bmp.height));
  const c = document.createElement('canvas'); c.width = Math.round(bmp.width * k); c.height = Math.round(bmp.height * k);
  const g = c.getContext('2d')!; g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height); g.drawImage(bmp, 0, 0, c.width, c.height);
  return c.toDataURL('image/jpeg', 0.82).split(',')[1];
}
export default function Ask() {
  const [msgs, setMsgs] = useState<M[]>([]); const [text, setText] = useState(''); const [busy, setBusy] = useState(false); const [err, setErr] = useState(''); const [qid, setQid] = useState(''); const [pics, setPics] = useState<string[]>([]); const fileRef = useRef<HTMLInputElement>(null);
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => { setQid(new URLSearchParams(location.search).get('q') || ''); }, []);
  useEffect(() => { end.current?.scrollIntoView({ behavior: 'smooth' }); }, [msgs, busy]);
  const addFiles = async (files: FileList | File[] | null) => {
    if (!files) return; setErr('');
    try { const list = [...files].filter((f) => f.type.startsWith('image/')).slice(0, 4 - pics.length); const out = await Promise.all(list.map(shrink)); setPics((p) => [...p, ...out].slice(0, 4)); }
    catch { setErr('That image could not be read. Try a JPG or PNG.'); }
  };
  const send = async (e?: React.FormEvent) => {
    e?.preventDefault(); const p = text.trim() || (pics.length ? 'Check my working and tell me where it goes wrong.' : ''); if (!p || busy) return; setErr(''); setBusy(true); setText(''); const sent = pics; setPics([]);
    const history = msgs; setMsgs([...msgs, { role: 'user', text: p, images: sent }]);
    try {
      const r = await fetch('/api/ask', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ prompt: p, qid: msgs.length === 0 ? qid : '', history, images: sent }) });
      const j = await r.json(); if (!r.ok) throw new Error(j.error || 'Request failed'); setMsgs((m) => [...m, { role: 'model', text: j.text }]);
    } catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  };
  return (
    <div className="page" style={{ maxWidth: 820 }}>
      <section className="panel">
        <h2><span>Ask</span>{qid && <span className="chip">{qid.replace('ESE-', '')} attached</span>}</h2>
        {msgs.length === 0 && <div className="empty">Ask about a concept, a derivation or a question. {qid ? 'The attached question image is sent with your first message.' : 'Open a question and press Ask AI to attach it.'}</div>}
        {msgs.map((m, i) => <div className="msg" key={i}><span className="label">{m.role === 'user' ? 'You' : 'Tutor'}</span>{m.role === 'model' ? <Rich text={m.text} /> : <div style={{ whiteSpace: 'pre-wrap' }}>{m.text}{!!m.images?.length && <div className="thumbs">{m.images.map((d, k) => <img key={k} src={`data:image/jpeg;base64,${d}`} alt={`Attachment ${k + 1}`} />)}</div>}</div>}</div>)}
        {busy && <div className="msg"><span className="label">Tutor</span><span className="dots"><span /><span /><span /></span></div>}
        {err && <div className="err" role="alert">{err}</div>}<div ref={end} />
        {pics.length > 0 && <div className="thumbs" style={{ marginTop: 14 }}>{pics.map((d, k) => <span className="thumb" key={k}><img src={`data:image/jpeg;base64,${d}`} alt={`Attachment ${k + 1}`} /><button type="button" aria-label="Remove image" onClick={() => setPics((p) => p.filter((_, j) => j !== k))}><Icon n="x" size={14} /></button></span>)}</div>}
        <form onSubmit={send} style={{ display: 'flex', gap: 8, marginTop: 14, alignItems: 'flex-end' }}>
          <textarea className="ta" style={{ minHeight: 48, flex: 1 }} rows={2} value={text} placeholder="Type, dictate, or attach a photo of your working" onChange={(e) => setText(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) send(e); }} onPaste={(e) => { const f = [...e.clipboardData.files]; if (f.length) { e.preventDefault(); addFiles(f); } }} />
          <input ref={fileRef} type="file" accept="image/*" multiple hidden onChange={(e) => { addFiles(e.target.files); e.target.value = ''; }} />
          <button type="button" className="btn" aria-label="Attach photo or handwritten solution" title="Attach photo or handwritten solution" onClick={() => fileRef.current?.click()} disabled={pics.length >= 4} style={{ padding: 0, width: 44, minWidth: 44 }}><Icon n="image" size={18} /></button>
          <Voice onText={(t) => setText((x) => (x ? x + ' ' : '') + t)} onError={setErr} />
          <button className="btn solid" disabled={busy || (!text.trim() && !pics.length)} aria-label="Send"><Icon n="send" size={18} /></button>
        </form>
      </section>
    </div>
  );
}
