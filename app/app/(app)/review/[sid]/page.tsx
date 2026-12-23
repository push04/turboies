'use client';
import Link from 'next/link';
import { useParams, useRouter } from 'next/navigation';
import { useEffect, useMemo, useRef, useState } from 'react';
import Counter from '@/components/Counter';
import Icon from '@/components/Icon';
import { supabaseBrowser } from '@/lib/supabase/client';
import { Bank, MARKS, loadBank, newSess, saveSess, label, subjectName, topicName, score } from '@/lib/bank';
type Item = { id: string; chosen: string | null; correct: boolean | null; ms: number; ch: number; flag: boolean };
type Row = { id: string; mode: string; title: string; started_at: string; ended_at: string; summary: { items: any[]; auto?: boolean } };
const fmt = (ms: number) => { const s = Math.round(ms / 1000); return s >= 60 ? `${Math.floor(s / 60)} min ${String(s % 60).padStart(2, '0')} s` : `${s} s`; };
export default function Review() {
  const { sid } = useParams<{ sid: string }>(); const router = useRouter(); const sb = useRef(supabaseBrowser()).current;
  const [row, setRow] = useState<Row | null>(null); const [bank, setBank] = useState<Bank | null>(null); const [err, setErr] = useState('');
  useEffect(() => { (async () => { try { const [r, b] = await Promise.all([sb.from('sessions').select('*').eq('id', sid).single(), loadBank(sb)]); if (r.error) throw new Error('This session was not found.'); setRow(r.data as Row); setBank(b); } catch (e: any) { setErr(e.message); } })(); }, [sb, sid]);
  const items: Item[] = useMemo(() => (row?.summary.items || []).map((r: any[]) => ({ id: r[0], chosen: r[1], correct: r[2], ms: r[3], ch: r[4], flag: !!r[5] })), [row]);
  const sc = useMemo(() => score(items), [items]);
  const byTopic = useMemo(() => {
    if (!bank) return [];
    const g = new Map<string, { sub: string; n: number; right: number; graded: number; ms: number }>();
    items.forEach((i) => { const q = bank.byId.get(i.id); const k = q?.t || '-'; const x = g.get(k) || { sub: q?.s || '-', n: 0, right: 0, graded: 0, ms: 0 }; x.n++; x.ms += i.ms; if (i.chosen && i.correct !== null) { x.graded++; if (i.correct) x.right++; } g.set(k, x); });
    return [...g.entries()].map(([t, x]) => ({ t, ...x })).sort((a, b) => (a.graded ? a.right / a.graded : 2) - (b.graded ? b.right / b.graded : 2) || b.n - a.n);
  }, [items, bank]);
  const start = (ids: string[], title: string) => { if (!ids.length) return; saveSess(newSess('practice', title, ids)); router.push('/practice/run'); };
  if (err) return <div className="page"><div className="err" role="alert">{err}</div><Link className="btn" href="/practice"><span>Back to practice</span></Link></div>;
  if (!row || !bank) return <div className="page"><div className="panel"><div className="sk" style={{ width: '40%', marginBottom: 18 }} /><div className="sk" style={{ height: 160 }} /></div></div>;
  const total = items.reduce((s, i) => s + i.ms, 0); const wrong = items.filter((i) => i.chosen && i.correct === false); const blank = items.filter((i) => !i.chosen); const changed = items.filter((i) => i.ch > 0); const flagged = items.filter((i) => i.flag);
  const slow = [...items].sort((a, b) => b.ms - a.ms).slice(0, 5); const maxMs = Math.max(1, ...items.map((i) => i.ms)); const noKey = sc.ungraded > 0;
  const acc = sc.graded ? Math.round((100 * sc.right) / sc.graded) : null;
  const List = ({ list, extra }: { list: Item[]; extra?: (i: Item) => string }) => <ul className="list">{list.slice(0, 40).map((i, k) => <li key={i.id} style={{ ['--i' as any]: k }}><button className="linkbtn mono" onClick={() => start([i.id], label({ id: i.id }))}>{label({ id: i.id })}</button><span className="label">{extra ? extra(i) : fmt(i.ms)}</span></li>)}</ul>;
  return (
    <div className="page">
      <div className="reviewhead"><div><span className="label">{row.mode === 'mock' ? 'Mock test' : 'Practice'} review{row.summary.auto ? ', submitted when time ran out' : ''}</span><h2 className="rt">{row.title || 'Session'}</h2></div>
        <div className="acts"><Link className="btn solid" href="/practice"><Icon n="target" size={18} /><span>New session</span></Link>{wrong.length > 0 && <button className="btn" onClick={() => start(wrong.map((i) => i.id), 'Retry: wrong answers')}><Icon n="retry" size={18} /><span>Retry the {wrong.length} wrong</span></button>}{blank.length > 0 && <button className="btn ghost" onClick={() => start(blank.map((i) => i.id), 'Retry: unattempted')}><Icon n="skip" size={18} /><span>Do the {blank.length} blank</span></button>}</div></div>
      <div className="grid g4" style={{ marginBottom: 16 }}>
        <section className="panel" style={{ ['--i' as any]: 0 }}><h2>Score with negative marking</h2><div className="big"><Counter to={Math.max(0, sc.withNeg)} decimals={1} /><span className="unit">/ {sc.max}</span></div><div className="sub">{sc.right} right x {MARKS.right}, minus {sc.wrong} wrong x {(MARKS.right * MARKS.wrongFraction).toFixed(2)}</div></section>
        <section className="panel" style={{ ['--i' as any]: 1 }}><h2>Without negative marking</h2><div className="big"><Counter to={sc.without} decimals={0} /><span className="unit">/ {sc.max}</span></div><div className="sub">what the same answers score if wrong answers cost nothing</div></section>
        <section className="panel" style={{ ['--i' as any]: 2 }}><h2>Accuracy</h2><div className="big">{acc === null ? '--' : <><Counter to={acc} decimals={0} /><span className="unit">%</span></>}</div><div className="sub">{sc.graded} graded, {sc.answered} answered, {items.length - sc.answered} blank</div></section>
        <section className="panel" style={{ ['--i' as any]: 3 }}><h2>Time</h2><div className="big"><Counter to={total / 60000} decimals={0} /><span className="unit">min</span></div><div className="sub">about {fmt(total / Math.max(1, items.length))} per question</div></section>
      </div>
      {noKey && <div className="notice" role="status"><Icon n="alert" size={18} /><span>{sc.ungraded} of your answers could not be scored because their answer key is not loaded yet. Scores count only the {sc.graded} that have a key.</span></div>}
      <div className="grid g2e" style={{ marginBottom: 16 }}>
        <section className="panel" style={{ ['--i' as any]: 4 }}>
          <h2><span>By topic</span><span>weakest first</span></h2>
          {byTopic.map((x, i) => { const pct = x.graded ? (100 * x.right) / x.graded : 0; return (
            <div className="row topicrow" key={x.t} style={{ ['--i' as any]: i }}><span title={x.t === '-' ? 'Unclassified' : `${subjectName(bank, x.sub)}`}>{x.t === '-' ? 'Unclassified' : topicName(bank, x.t)}</span>
              <div className="scale" style={{ ['--v' as any]: x.graded ? pct : 0, ['--i' as any]: i }}><i /></div><span className="num">{x.graded ? `${x.right}/${x.graded}` : `${x.n}`}</span></div>); })}
        </section>
        <section className="panel" style={{ ['--i' as any]: 5 }}>
          <h2><span>Time per question</span><span>slowest bar {fmt(maxMs)}</span></h2>
          <div className="tbars" role="img" aria-label="Time spent on each question">{items.map((i, k) => <i key={i.id} title={`Q${k + 1}: ${fmt(i.ms)}${i.correct === false ? ', wrong' : i.correct ? ', right' : i.chosen ? '' : ', blank'}`} data-s={!i.chosen ? 'b' : i.correct === false ? 'w' : i.correct ? 'r' : 'u'} style={{ height: `${Math.max(4, (100 * i.ms) / maxMs)}%`, ['--d' as any]: k }} />)}</div>
          <div className="legend"><span><i className="sw r" />Right</span><span><i className="sw w" />Wrong</span><span><i className="sw u" />Unscored</span><span><i className="sw b" />Blank</span></div>
          <div className="label" style={{ margin: '16px 0 4px' }}>Slowest five</div><List list={slow} />
        </section>
      </div>
      <div className="grid g2e">
        <section className="panel" style={{ ['--i' as any]: 6 }}><h2><span>Answers you changed</span><span>{changed.length}</span></h2>{changed.length ? <List list={changed} extra={(i) => `changed ${i.ch}x, now ${i.chosen || 'blank'}${i.correct === true ? ' (right)' : i.correct === false ? ' (wrong)' : ''}`} /> : <div className="empty">You did not change any answer.</div>}</section>
        <section className="panel" style={{ ['--i' as any]: 7 }}><h2><span>Wrong answers</span><span>{wrong.length}</span></h2>{wrong.length ? <List list={wrong} extra={(i) => `you chose ${i.chosen}`} /> : <div className="empty">{sc.graded ? 'None wrong.' : 'Nothing to show until answer keys are loaded.'}</div>}</section>
      </div>
      {flagged.length > 0 && <section className="panel" style={{ ['--i' as any]: 8, marginTop: 16 }}><h2><span>Flagged for review</span><span>{flagged.length}</span></h2><List list={flagged} /></section>}
    </div>
  );
}
