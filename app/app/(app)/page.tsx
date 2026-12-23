import Link from 'next/link';
import Counter from '@/components/Counter';
import Icon from '@/components/Icon';
import { supabaseServer } from '@/lib/supabase/server';
export const dynamic = 'force-dynamic';
const IST = 19800000; const day = (t: number | string) => new Date(new Date(t).getTime() + IST).toISOString().slice(0, 10);
export default async function Dashboard() {
  const sb = await supabaseServer();
  const since = new Date(Date.now() - 182 * 864e5).toISOString();
  const [att, qc, rep, ts, nodes, due] = await Promise.all([
    sb.from('attempts').select('question_id,correct,time_ms,created_at').gte('created_at', since).order('created_at', { ascending: false }).limit(5000),
    sb.from('question_counts').select('year,paper,n'),
    sb.from('question_reports').select('id', { count: 'exact', head: true }).eq('status', 'open'),
    sb.rpc('topic_stats'),
    sb.from('syllabus_nodes').select('id,name,level').in('level', ['subject', 'topic']),
    sb.from('fsrs_cards').select('question_id', { count: 'exact', head: true }).lte('due', new Date().toISOString()),
  ]);
  const nm = new Map<string, string>((nodes.data || []).map((x: any) => [x.id, x.name]));
  const subj = new Map<string, { n: number; g: number; c: number }>(); const tops: { id: string; sub: string; g: number; c: number }[] = [];
  ((ts.data as any[]) || []).forEach((r) => { const k = r.subject_id || '-'; const x = subj.get(k) || { n: 0, g: 0, c: 0 }; x.n += +r.n; x.g += +r.graded; x.c += +r.correct; subj.set(k, x); if (r.topic_id && +r.graded >= 3) tops.push({ id: r.topic_id, sub: k, g: +r.graded, c: +r.correct }); });
  const subjRows = [...subj.entries()].sort((a, b) => b[1].n - a[1].n); const weak = tops.sort((a, b) => a.c / a.g - b.c / b.g).slice(0, 5); const dueN = due.count || 0;
  const A = att.data || []; const today = day(Date.now());
  const perDay = new Map<string, number>(); A.forEach((a) => perDay.set(day(a.created_at), (perDay.get(day(a.created_at)) || 0) + 1));
  const todayN = perDay.get(today) || 0; const todayMs = A.filter((a) => day(a.created_at) === today).reduce((s, a) => s + (a.time_ms || 0), 0);
  let streak = 0; for (let i = perDay.has(today) ? 0 : 1; perDay.has(day(Date.now() - i * 864e5)); i++) streak++;
  const graded = A.filter((a) => a.correct !== null && Date.now() - +new Date(a.created_at) < 30 * 864e5); const acc = graded.length ? (100 * graded.filter((a) => a.correct).length) / graded.length : null;
  const first = new Date(Date.now() - 181 * 864e5); const pad = (new Date(+first + IST).getUTCDay() + 6) % 7;
  const cells = Array.from({ length: 182 }, (_, i) => { const n = perDay.get(day(+first + i * 864e5)) || 0; return n === 0 ? 0 : n < 5 ? 1 : n < 15 ? 2 : 3; });
  const byYear = new Map<number, number>(); (qc.data || []).forEach((r) => byYear.set(r.year, (byYear.get(r.year) || 0) + r.n));
  const years = [...byYear.keys()].sort((a, b) => b - a); const total = [...byYear.values()].reduce((a, b) => a + b, 0);
  return (
    <div className="page">
      <div className="grid g4" style={{ marginBottom: 16 }}>
        <section className="panel" style={{ ['--i' as any]: 0 }}><h2>Attempted today</h2><div className="big"><Counter to={todayN} /></div><div className="sub">questions</div></section>
        <section className="panel" style={{ ['--i' as any]: 1 }}><h2>Streak</h2><div className="big"><Counter to={streak} /><span className="unit">days</span></div><div className="sub">consecutive practice days</div></section>
        <section className="panel" style={{ ['--i' as any]: 2 }}><h2>Time today</h2><div className="big"><Counter to={todayMs / 60000} decimals={0} /><span className="unit">min</span></div><div className="sub">active, paused when you leave</div></section>
        <section className="panel" style={{ ['--i' as any]: 3 }}><h2>Accuracy, 30 days</h2>{acc === null ? <><div className="big">--</div><div className="sub">answer keys not loaded yet</div></> : <><div className="big"><Counter to={acc} decimals={0} /><span className="unit">%</span></div><div className="sub">{graded.length} graded</div></>}</section>
      </div>
      <div className="grid g2" style={{ marginBottom: 16 }}>
        <section className="panel" style={{ ['--i' as any]: 4 }}>
          <h2><span>Practice record, 26 weeks</span><span>{A.length} attempts</span></h2>
          <div className="heat" style={{ gridTemplateColumns: `repeat(${Math.ceil((182 + pad) / 7)},1fr)` }}>
            {Array.from({ length: pad }).map((_, i) => <i key={'p' + i} style={{ background: 'transparent' }} />)}
            {cells.map((l, i) => <i key={i} data-l={l} style={{ ['--d' as any]: i }} />)}
          </div>
          <div style={{ marginTop: 18, display: 'flex', gap: 10, flexWrap: 'wrap' }}>
            <Link href="/practice" className="btn solid"><Icon n="target" size={18} /><span>Start practice</span></Link>
            <Link href="/ask" className="btn"><Icon n="ask" size={18} /><span>Ask a doubt</span></Link>
          </div>
        </section>
        <section className="panel" style={{ ['--i' as any]: 5 }}>
          <h2><span>Recent</span></h2>
          {A.length === 0 ? <div className="empty">No attempts yet. Your answers appear here.</div> :
            <ul className="list">{A.slice(0, 7).map((a, i) => <li key={i} style={{ ['--i' as any]: i }}><span className="mono">{a.question_id.replace('ESE-', '')}</span><span className="label">{Math.round((a.time_ms || 0) / 1000)} s</span></li>)}</ul>}
        </section>
      </div>
      <div className="grid g2e" style={{ marginBottom: 16 }}>
        <section className="panel" style={{ ['--i' as any]: 6 }}>
          <h2><span>Accuracy by subject</span><span>{subjRows.reduce((s, [, x]) => s + x.n, 0)} attempts</span></h2>
          {subjRows.length === 0 ? <div className="empty">Answer a few questions and each subject shows up here.</div> : subjRows.map(([k, x], i) => (
            <div className="row topicrow" key={k}><span>{k === '-' ? 'Unclassified' : nm.get(k) || k}</span>
              <div className="scale" style={{ ['--v' as any]: x.g ? (100 * x.c) / x.g : 0, ['--i' as any]: i }}><i /></div><span className="num">{x.g ? `${Math.round((100 * x.c) / x.g)}%` : `${x.n}`}</span></div>))}
          {subjRows.length > 0 && subjRows.every(([, x]) => !x.g) && <div className="sub">Bars appear once answer keys are loaded. The numbers show how many you have attempted.</div>}
        </section>
        <section className="panel" style={{ ['--i' as any]: 7 }}>
          <h2><span>What to do next</span></h2>
          <ul className="list">
            <li><span>Due for review</span><Link className="linkbtn mono" href="/practice?preset=due">{dueN} due</Link></li>
            {weak.length ? weak.map((t, i) => <li key={t.id} style={{ ['--i' as any]: i }}><span>{nm.get(t.id) || t.id}</span><Link className="linkbtn mono" href="/practice?preset=weak">{Math.round((100 * t.c) / t.g)}% of {t.g}</Link></li>) : <li><span className="label">Weak topics appear after about 3 graded answers in a topic.</span></li>}
          </ul>
          <div className="acts" style={{ marginTop: 14 }}><Link href="/practice?preset=mix" className="btn solid"><Icon n="play" size={18} /><span>Daily mix</span></Link><Link href="/mock" className="btn"><Icon n="timer" size={18} /><span>Mock test</span></Link></div>
        </section>
      </div>
      <section className="panel" style={{ ['--i' as any]: 8 }}>
        <h2><span>Question bank, by year</span><span>{total} loaded{(rep.count || 0) > 0 ? ` / ${rep.count} open reports` : ''}</span></h2>
        {years.length === 0 ? <div className="empty">The question bank is empty.</div> : years.map((y, i) => { const n = byYear.get(y)!; const exp = y >= 2017 ? 150 : 240; return (
          <div className="row" key={y}><span className="mono">{y}</span><div className="scale" style={{ ['--v' as any]: Math.min(100, (100 * n) / exp), ['--i' as any]: i }}><i /></div><span className="num">{n}</span></div>); })}
      </section>
    </div>
  );
}
