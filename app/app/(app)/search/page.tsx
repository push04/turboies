'use client';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useEffect, useMemo, useRef, useState } from 'react';
import Icon from '@/components/Icon';
import { supabaseBrowser } from '@/lib/supabase/client';
import { Bank, loadBank, newSess, saveSess, label, subjectName, topicName } from '@/lib/bank';
type Hit = { id: string; year: number; paper: number; number: number; subject_id: string | null; topic_id: string | null; snippet?: string; sim?: number };
const Mark = ({ s }: { s: string }) => <>{s.split(/(«[^»]*»)/).map((p, i) => (p.startsWith('«') ? <mark key={i}>{p.slice(1, -1)}</mark> : <span key={i}>{p}</span>))}</>;
export default function Search() {
  const router = useRouter(); const sb = useRef(supabaseBrowser()).current;
  const [q, setQ] = useState(''); const [hits, setHits] = useState<Hit[] | null>(null); const [busy, setBusy] = useState(false); const [err, setErr] = useState(''); const [bank, setBank] = useState<Bank | null>(null);
  const [sub, setSub] = useState(''); const [sim, setSim] = useState<Record<string, Hit[] | 'loading'>>({});
  useEffect(() => { loadBank(sb).then(setBank).catch(() => {}); }, [sb]);
  useEffect(() => {
    const term = q.trim(); if (term.length < 2) { setHits(null); return; }
    const t = setTimeout(async () => {
      setBusy(true); setErr('');
      try {
        const ref = term.match(/^(?:ese[\s-]*)?(20\d\d)[\s,-]*(?:p(?:aper)?[\s-]*([12]))?[\s,-]*q?(?:uestion)?[\s-]*(\d{1,3})$/i); // "2019 q15", "2019 p2 15", "ese-2019-p2-q015"
        if (ref) { let r = sb.from('questions').select('id,year,paper,number,subject_id,topic_id').eq('year', +ref[1]).eq('number', +ref[3]); if (ref[2]) r = r.eq('paper', +ref[2]); const { data } = await r.order('paper'); if (data?.length) { setHits(data as Hit[]); setBusy(false); return; } }
        const { data, error } = await sb.rpc('search_questions', { q: term, lim: 60 }); if (error) throw new Error(error.message.replace(/^FREE_LIMIT:\s*/, ''));
        let rows = data as Hit[];
        if (!rows.length) { const { data: d2 } = await sb.from('questions').select('id,year,paper,number,subject_id,topic_id,stem').ilike('stem', `%${term.replace(/[%_]/g, '')}%`).limit(40); rows = (d2 || []).map((r: any) => ({ ...r, snippet: r.stem.slice(0, 160) })); }
        setHits(rows); setSub('');
      } catch (e: any) { setErr(e.message || 'Search failed.'); } finally { setBusy(false); }
    }, 280); return () => clearTimeout(t);
  }, [q, sb]);
  const subs = useMemo(() => { const m = new Map<string, number>(); (hits || []).forEach((h) => m.set(h.subject_id || '-', (m.get(h.subject_id || '-') || 0) + 1)); return [...m.entries()].sort((a, b) => b[1] - a[1]); }, [hits]);
  const shown = (hits || []).filter((h) => !sub || (h.subject_id || '-') === sub);
  const practice = (id: string) => { saveSess(newSess('practice', label({ id }), [id])); router.push('/practice/run'); };
  const similar = async (id: string) => { if (sim[id]) { const n = { ...sim }; delete n[id]; setSim(n); return; } setSim({ ...sim, [id]: 'loading' }); const { data } = await sb.rpc('similar_questions', { qid: id, lim: 8 }); setSim((s) => ({ ...s, [id]: ((data as any[]) || []).map((r) => ({ ...r, subject_id: null, sim: r.sim })) })); };
  return (
    <div className="page" style={{ maxWidth: 880 }}>
      <label className="searchbox"><Icon n="search" size={20} /><input className="in" autoFocus type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search words, a formula term, or a paper such as 2019 q15" aria-label="Search questions" /></label>
      <p className="label fine">Searches the machine-read text of every question. If the text of a question is poor, it may not be found; report it from the question page.</p>
      {err && <div className="err" role="alert">{err} {/Plus/.test(err) && <a href="/pricing" style={{ textDecoration: 'underline' }}>See Plus</a>}</div>}
      {hits && subs.length > 1 && <div className="chips" style={{ margin: '14px 0' }} role="group" aria-label="Filter by subject"><button className="tgl" aria-pressed={!sub} onClick={() => setSub('')}>All {hits.length}</button>{subs.map(([k, n]) => <button key={k} className="tgl" aria-pressed={sub === k} onClick={() => setSub(k)}>{k === '-' ? 'Unclassified' : bank ? subjectName(bank, k) : k}<span className="n">{n}</span></button>)}</div>}
      {busy && <div className="panel" style={{ marginTop: 14 }}><div className="sk" style={{ width: '50%', marginBottom: 12 }} /><div className="sk" style={{ height: 50 }} /></div>}
      {hits && !busy && !shown.length && <div className="empty" style={{ marginTop: 14 }}>No question matches "{q}". Try fewer or different words.</div>}
      <ul className="results">{shown.map((h, i) => (
        <li key={h.id} className="panel hit" style={{ ['--i' as any]: Math.min(i, 8) }}>
          <div className="hithead"><span className="mono">{label(h)}</span>{bank && h.topic_id && <span className="chip">{topicName(bank, h.topic_id)}</span>}</div>
          {h.snippet && <p className="snip"><Mark s={h.snippet} /></p>}
          <div className="acts"><button className="btn solid" onClick={() => practice(h.id)}><Icon n="play" size={18} /><span>Practise</span></button><button className="btn ghost" onClick={() => similar(h.id)} aria-expanded={!!sim[h.id]}><Icon n="link" size={18} /><span>Similar questions</span></button><Link className="btn ghost" href={`/ask?q=${h.id}`}><Icon n="ask" size={18} /><span>Ask AI</span></Link></div>
          {sim[h.id] === 'loading' && <div className="sk" style={{ height: 30, marginTop: 12 }} />}
          {Array.isArray(sim[h.id]) && <ul className="list simlist">{(sim[h.id] as Hit[]).length ? (sim[h.id] as Hit[]).map((s) => <li key={s.id}><button className="linkbtn mono" onClick={() => practice(s.id)}>{label(s)}</button><span className="label">{Math.round((s.sim || 0) * 100)}% alike</span></li>) : <li><span className="label">Nothing close enough was found.</span></li>}</ul>}
        </li>))}</ul>
    </div>
  );
}
