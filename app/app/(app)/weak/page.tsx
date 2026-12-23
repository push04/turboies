'use client';
import Link from 'next/link';
import { useRouter, useSearchParams } from 'next/navigation';
import { Suspense, useEffect, useMemo, useRef, useState } from 'react';
import Icon from '@/components/Icon';
import { supabaseBrowser } from '@/lib/supabase/client';
import { Bank, Me, QI, loadBank, loadMe, newSess, saveSess, label, subjectName, topicName } from '@/lib/bank';

type TopicRow = { id: string; name: string; subject: string; n: number; c: number; wrong: QI[] };
function Weak() {
  const router = useRouter(); const params = useSearchParams(); const sb = useRef(supabaseBrowser()).current;
  const [bank, setBank] = useState<Bank | null>(null); const [me, setMe] = useState<Me | null>(null); const [err, setErr] = useState('');
  const [open, setOpen] = useState<Record<string, boolean>>({});
  useEffect(() => { (async () => { try { const b = await loadBank(sb); const m = await loadMe(sb); setBank(b); setMe(m); const t = params.get('t'); if (t) setOpen({ [t]: true }); } catch (e: any) { setErr(e.message || 'Could not load your record.'); } })(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const rows = useMemo(() => {
    if (!bank || !me) return [] as TopicRow[]; const by = new Map<string, TopicRow>();
    me.a.forEach((m, id) => {
      const q = bank.byId.get(id); if (!q || !q.t || m.lc === null || m.c >= m.n) return; // only questions you have got wrong at least once
      const r = by.get(q.t) || { id: q.t, name: topicName(bank, q.t), subject: q.s, n: 0, c: 0, wrong: [] }; r.wrong.push(q); by.set(q.t, r);
    });
    me.a.forEach((m, id) => { const q = bank.byId.get(id); const r = q && by.get(q.t); if (r && m.lc !== null) { r.n += m.n; r.c += m.c; } });
    return [...by.values()].sort((a, b) => b.wrong.length - a.wrong.length || a.c / a.n - b.c / b.n);
  }, [bank, me]);
  const chapters = useMemo(() => { const g = new Map<string, TopicRow[]>(); rows.forEach((r) => g.set(r.subject, [...(g.get(r.subject) || []), r])); return [...g.entries()].sort((a, b) => b[1].reduce((s, r) => s + r.wrong.length, 0) - a[1].reduce((s, r) => s + r.wrong.length, 0)); }, [rows]);
  const total = rows.reduce((s, r) => s + r.wrong.length, 0);
  const run = (ids: string[], title: string) => { if (!ids.length) return; saveSess(newSess('practice', title, ids)); router.push('/practice/run'); };
  if (err) return <div className="page" style={{ maxWidth: 880 }}><div className="empty">{err}</div></div>;
  if (!bank || !me) return <div className="page" style={{ maxWidth: 880 }}><div className="sk" style={{ height: 240 }} aria-busy="true" /></div>;
  return (
    <div className="page" style={{ maxWidth: 880 }}>
      <div className="sub" style={{ marginBottom: 16 }}>{rows.length ? `${total} ${total === 1 ? 'question' : 'questions'} you have got wrong, across ${rows.length} ${rows.length === 1 ? 'topic' : 'topics'} in ${chapters.length} ${chapters.length === 1 ? 'chapter' : 'chapters'}. Every wrong answer lands here, and a question leaves this list when you answer it right.` : 'Nothing here yet. Any question you answer wrongly is added to its topic.'}</div>
      {rows.length > 0 && <div className="acts" style={{ marginBottom: 18 }}>
        <button className="btn solid" onClick={() => run(rows.flatMap((r) => r.wrong.map((q) => q.id)).sort(() => Math.random() - 0.5).slice(0, 30), 'Weak topics')}><Icon n="play" size={18} /><span>Practise my wrong questions</span></button>
      </div>}
      {chapters.map(([sid, ts], ci) => (
        <section className="panel" key={sid} style={{ ['--i' as any]: ci, marginBottom: 14 }}>
          <h2><span>{subjectName(bank, sid)}</span><span>{ts.reduce((s, r) => s + r.wrong.length, 0)} wrong</span></h2>
          {ts.map((t) => { const isOpen = !!open[t.id]; const acc = t.n ? Math.round((100 * t.c) / t.n) : 0; return (
            <div key={t.id} className="wk-topic" id={t.id}>
              <button className="wk-head" aria-expanded={isOpen} onClick={() => setOpen({ ...open, [t.id]: !isOpen })}>
                <span className="wk-name">{t.name}</span>
                <span className="wk-bar" aria-hidden="true"><i style={{ width: `${acc}%` }} /></span>
                <span className="mono wk-stat">{acc}% of {t.n}</span>
                <span className="chip">{t.wrong.length} wrong</span>
                <Icon n="right" size={18} style={{ transform: isOpen ? 'rotate(90deg)' : 'none', transition: 'transform .2s' }} />
              </button>
              {isOpen && <div className="wk-body">
                <div className="acts" style={{ marginBottom: 8 }}><button className="btn" onClick={() => run(t.wrong.map((q) => q.id), t.name)}><Icon n="play" size={18} /><span>Practise these {t.wrong.length}</span></button><Link className="btn ghost" href={`/practice?topic=${t.id}`}><Icon n="target" size={18} /><span>All questions in this topic</span></Link></div>
                <ul className="list">{t.wrong.map((q, i) => <li key={q.id} style={{ ['--i' as any]: i }}><span className="mono">{label(q)}</span><span className="label">{q.y}</span><button className="linkbtn mono" onClick={() => run([q.id], label(q))}>Retry</button></li>)}</ul>
              </div>}
            </div>); })}
        </section>))}
    </div>
  );
}
export default function Page() { return <Suspense fallback={<div className="page"><div className="sk" style={{ height: 240 }} /></div>}><Weak /></Suspense>; }
