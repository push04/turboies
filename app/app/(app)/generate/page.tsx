'use client';
import { useEffect, useMemo, useRef, useState } from 'react';
import Icon from '@/components/Icon';
import Rich from '@/components/Rich';
import { supabaseBrowser } from '@/lib/supabase/client';
import { Bank, loadBank } from '@/lib/bank';

type GQ = { stem: string; options: Record<string, string>; answer: string; explanation: string };
export default function Generate() {
  const sb = useRef(supabaseBrowser()).current;
  const [bank, setBank] = useState<Bank | null>(null); const [sub, setSub] = useState(''); const [topic, setTopic] = useState(''); const [count, setCount] = useState(3);
  const [busy, setBusy] = useState(false); const [err, setErr] = useState(''); const [qs, setQs] = useState<GQ[]>([]); const [pick, setPick] = useState<Record<number, string>>({});
  useEffect(() => { loadBank(sb).then(setBank).catch((e) => setErr(e.message)); }, [sb]);
  const topics = useMemo(() => (bank && sub ? bank.topicsOf.get(sub) || [] : []), [bank, sub]);
  const stats = useMemo(() => { const r = Object.keys(pick).length; const c = qs.filter((q, i) => pick[i] === q.answer).length; return { r, c }; }, [pick, qs]);
  const make = async () => {
    if (!topic) return; setBusy(true); setErr(''); setQs([]); setPick({});
    try { const r = await fetch('/api/generate', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ topic, count }) }); const j = await r.json(); if (!r.ok) throw new Error(j.error || 'Could not generate questions.'); setQs(j.questions); }
    catch (e: any) { setErr(e.message || 'Could not generate questions.'); } finally { setBusy(false); }
  };
  return (
    <div>
      <h1 className="pagetitle">Generate questions</h1>
      <div className="sub" style={{ marginBottom: 16 }}>New questions written by AI from the past-paper questions of the topic you choose. They use only what those questions cover. They are practice material, not UPSC questions, so check anything that looks off.</div>
      <section className="panel" style={{ marginBottom: 16 }}>
        <div className="field"><span className="label">Subject</span>
          <select className="in" value={sub} onChange={(e) => { setSub(e.target.value); setTopic(''); }} aria-label="Subject"><option value="">Choose a subject</option>{(bank?.subjects || []).map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}</select></div>
        <div className="field"><span className="label">Topic</span>
          <select className="in" value={topic} onChange={(e) => setTopic(e.target.value)} disabled={!sub} aria-label="Topic"><option value="">{sub ? 'Choose a topic' : 'Choose a subject first'}</option>{topics.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}</select></div>
        <div className="field"><span className="label">How many</span><div className="seg" role="group" aria-label="Number of questions">{[1, 3, 5].map((c) => <button key={c} aria-pressed={count === c} onClick={() => setCount(c)}>{c}</button>)}</div></div>
        <div className="acts"><button className="btn solid" onClick={make} disabled={!topic || busy}><Icon n="play" size={18} /><span>{busy ? 'Writing questions' : qs.length ? 'Generate more' : 'Generate'}</span></button></div>
        {err && <div className="err" role="alert" style={{ marginTop: 12 }}>{err}</div>}
      </section>
      {busy && <div className="sk" style={{ height: 160 }} aria-busy="true" />}
      {qs.map((q, i) => { const p = pick[i]; return (
        <section className="panel qcard" key={i} style={{ ['--i' as any]: i, marginBottom: 14 }}>
          <h2><span>AI question {i + 1}</span><span className="chip">AI written</span></h2>
          <div style={{ fontSize: 17, lineHeight: 1.55 }}><Rich text={q.stem} /></div>
          <div style={{ marginTop: 14 }}>{(['A', 'B', 'C', 'D'] as const).map((l) => (
            <button key={l} className={'opt' + (p ? (l === q.answer ? ' right' : p === l ? ' wrong' : '') : '')} aria-pressed={p === l} disabled={!!p} onClick={() => setPick({ ...pick, [i]: l })}><b>{l}</b><span><Rich text={q.options[l]} /></span></button>))}</div>
          {p && <div className={'verdict ' + (p === q.answer ? 'ok' : 'bad')} style={{ display: 'flex', alignItems: 'center', gap: 8 }}><Icon n={p === q.answer ? 'check' : 'x'} size={18} />{p === q.answer ? 'Correct.' : `Not correct. Answer: ${q.answer}.`}</div>}
          {p && q.explanation && <div className="sub" style={{ marginTop: 10 }}><Rich text={q.explanation} /></div>}
        </section>); })}
      {qs.length > 0 && <div className="sub">{stats.c} of {stats.r} answered correct</div>}
    </div>
  );
}
