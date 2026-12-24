'use client';
import { useCallback, useEffect, useMemo, useState } from 'react';
import Icon from '@/components/Icon';
import { FEATURES, DEFAULTS, merge, type Settings } from '@/lib/flags';

type Ov = { users: number; new_7d: number; active_7d: number; attempts: number; attempts_7d: number; questions: number; answered: number; reports_open: number; feedback_new: number; daily: { d: string; n: number }[] };
type U = { id: string; email: string; provider: string; created_at: string; last_sign_in_at: string | null; banned_until: string | null; attempts: number; last_attempt: string | null; is_admin: boolean };
type F = { id: number; email: string; category: string; rating: number | null; message: string; page: string | null; status: 'new' | 'seen' | 'done'; created_at: string };
const TABS = ['Overview', 'Features', 'Users', 'Feedback', 'Access'] as const;
const ago = (t: string | null) => { if (!t) return 'never'; const s = (Date.now() - new Date(t).getTime()) / 1000; if (s < 90) return 'just now'; if (s < 5400) return `${Math.round(s / 60)} min ago`; if (s < 129600) return `${Math.round(s / 3600)} h ago`; return `${Math.round(s / 86400)} days ago`; };
const Switch = ({ on, set, label }: { on: boolean; set: (v: boolean) => void; label: string }) => <button type="button" role="switch" aria-checked={on} aria-label={label} className="swt" onClick={() => set(!on)}><i /></button>;
const api = async (url: string, body?: unknown, method = 'POST') => { const r = await fetch(url, body === undefined ? undefined : { method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }); const j = await r.json().catch(() => ({})); if (!r.ok) throw new Error(j.error || 'Request failed'); return j; };

export default function Admin() {
  const [tab, setTab] = useState<(typeof TABS)[number]>('Overview'); const [denied, setDenied] = useState(false); const [err, setErr] = useState(''); const [msg, setMsg] = useState('');
  const [ov, setOv] = useState<Ov | null>(null); const [users, setUsers] = useState<U[] | null>(null); const [fb, setFb] = useState<F[] | null>(null); const [st, setSt] = useState<Settings>(DEFAULTS);
  const [q, setQ] = useState(''); const [fstat, setFstat] = useState<'all' | 'new' | 'seen' | 'done'>('all'); const [dom, setDom] = useState(''); const [mail, setMail] = useState('');
  const flash = (m: string) => { setMsg(m); setTimeout(() => setMsg(''), 2200); };
  const load = useCallback(async () => {
    try {
      const [o, s] = await Promise.all([api('/api/admin/overview'), api('/api/admin/settings')]); setOv(o); setSt(merge(s));
      api('/api/admin/users').then(setUsers).catch(() => {}); api('/api/admin/feedback').then(setFb).catch(() => {});
    } catch (e: any) { if (/forbidden/i.test(e.message)) setDenied(true); else setErr(e.message); }
  }, []);
  useEffect(() => { load(); }, [load]);
  const save = async (patch: Record<string, unknown>, ok = 'Saved') => { try { await api('/api/admin/settings', patch); flash(ok); } catch (e: any) { setErr(e.message); load(); } };
  const setFeature = (k: string, v: boolean) => { const features = { ...st.features, [k]: v }; setSt({ ...st, features }); save({ features }); };
  const userAct = async (id: string, action: string) => { try { await api('/api/admin/users', { id, action }); setUsers(await api('/api/admin/users')); flash('Done'); } catch (e: any) { setErr(e.message); } };
  const setStatus = async (id: number, status: F['status']) => { setFb((l) => (l || []).map((x) => (x.id === id ? { ...x, status } : x))); try { await api('/api/admin/feedback', { id, status }, 'PATCH'); } catch (e: any) { setErr(e.message); } };
  const shownUsers = useMemo(() => (users || []).filter((u) => !q || u.email.toLowerCase().includes(q.toLowerCase())), [users, q]);
  const shownFb = useMemo(() => (fb || []).filter((x) => fstat === 'all' || x.status === fstat), [fb, fstat]);
  const link = typeof location !== 'undefined' ? `${location.origin}/invite` : '/invite';
  const maxN = Math.max(1, ...(ov?.daily || []).map((d) => d.n));
  if (denied) return <div className="page" style={{ maxWidth: 640 }}><section className="panel"><h2><span>Admin</span></h2><div className="empty">This area is for admins only.</div></section></div>;
  return (
    <div className="page" style={{ maxWidth: 1000 }}>
      <div className="tabs" role="tablist" style={{ marginBottom: 16, overflowX: 'auto' }}>{TABS.map((t) => <button key={t} role="tab" aria-selected={tab === t} onClick={() => setTab(t)}>{t}{t === 'Feedback' && ov?.feedback_new ? ` (${ov.feedback_new})` : ''}</button>)}</div>
      {err && <div className="err" role="alert" style={{ marginBottom: 12 }} onClick={() => setErr('')}>{err}</div>}
      {msg && <div className="toast-ok" role="status">{msg}</div>}

      {tab === 'Overview' && (!ov ? <div className="sk" style={{ height: 220 }} aria-busy="true" /> : <>
        <div className="grid g3" style={{ marginBottom: 16 }}>
          {([['Students', ov.users, `${ov.new_7d} joined this week`], ['Active this week', ov.active_7d, 'answered at least one question'], ['Answers given', ov.attempts, `${ov.attempts_7d} this week`], ['Questions in bank', ov.questions, `${ov.answered} with an answer`], ['Open reports', ov.reports_open, 'wrong questions flagged'], ['New feedback', ov.feedback_new, 'waiting to be read']] as [string, number, string][]).map(([h, n, s], i) => (
            <section className="panel" key={h} style={{ ['--i' as any]: i }}><h2><span>{h}</span></h2><div className="big">{n.toLocaleString()}</div><div className="sub">{s}</div></section>))}
        </div>
        <section className="panel"><h2><span>Answers per day, last 14 days</span></h2>
          <div className="adbars" role="img" aria-label="Answers per day">{ov.daily.map((d, i) => <div key={d.d} title={`${d.d}: ${d.n}`}><i style={{ height: `${Math.max(3, (100 * d.n) / maxN)}%`, ['--d' as any]: i }} /><span>{d.d.slice(8)}</span></div>)}</div></section>
      </>)}

      {tab === 'Features' && <>
        <section className="panel" style={{ marginBottom: 16 }}><h2><span>Switch features on or off</span><span>takes effect at once</span></h2>
          {FEATURES.map((f) => <div className="adrow" key={f.key}><div><b>{f.label}</b><div className="sub">{f.note}</div></div><Switch on={st.features[f.key] !== false} set={(v) => setFeature(f.key, v)} label={`${f.label} on or off`} /></div>)}
          <div className="sub" style={{ marginTop: 10 }}>A switched-off feature disappears from the menu and its page and AI calls are refused for students. Admins still see everything.</div></section>
        <section className="panel"><h2><span>Announcement banner</span></h2>
          <div className="adrow"><div><b>Show the banner</b><div className="sub">Appears under the top bar for everyone.</div></div><Switch on={st.announcement.on} set={(on) => { const announcement = { ...st.announcement, on }; setSt({ ...st, announcement }); save({ announcement }); }} label="Banner on or off" /></div>
          <label className="field"><span className="label">Text (280 characters)</span><textarea className="in" rows={2} maxLength={280} value={st.announcement.text} onChange={(e) => setSt({ ...st, announcement: { ...st.announcement, text: e.target.value } })} onBlur={() => save({ announcement: st.announcement })} /></label></section>
      </>}

      {tab === 'Users' && <section className="panel"><h2><span>Students and accounts</span><span>{users ? users.length : '...'} total</span></h2>
        <input className="in" type="search" placeholder="Search by email" aria-label="Search users" value={q} onChange={(e) => setQ(e.target.value)} style={{ marginBottom: 12 }} />
        {!users ? <div className="sk" style={{ height: 120 }} /> : shownUsers.map((u) => { const banned = !!u.banned_until && new Date(u.banned_until) > new Date(); return (
          <div className="aduser" key={u.id}>
            <div className="adwho"><b>{u.email}</b><span className="sub">{u.provider}, joined {ago(u.created_at)}, last sign-in {ago(u.last_sign_in_at)}</span></div>
            <div className="adnum"><span className="mono">{u.attempts}</span><span className="sub">answers{u.last_attempt ? `, last ${ago(u.last_attempt)}` : ''}</span></div>
            <div className="adact">{u.is_admin && <span className="chip">admin</span>}{banned && <span className="chip bad">blocked</span>}
              <button className="btn ghost sm" onClick={() => userAct(u.id, u.is_admin ? 'remove_admin' : 'make_admin')}>{u.is_admin ? 'Remove admin' : 'Make admin'}</button>
              <button className="btn ghost sm" onClick={() => userAct(u.id, 'grant_plus')}>Give Plus</button><button className="btn ghost sm" onClick={() => userAct(u.id, 'revoke_plus')}>Remove Plus</button>
              <button className="btn ghost sm" onClick={() => userAct(u.id, banned ? 'unban' : 'ban')}>{banned ? 'Unblock' : 'Block'}</button></div>
          </div>); })}
      </section>}

      {tab === 'Feedback' && <section className="panel"><h2><span>What students sent</span><span>{fb ? fb.length : '...'}</span></h2>
        <div className="seg" role="group" aria-label="Filter feedback" style={{ marginBottom: 12 }}>{(['all', 'new', 'seen', 'done'] as const).map((s) => <button key={s} aria-pressed={fstat === s} onClick={() => setFstat(s)}>{s}</button>)}</div>
        {!fb ? <div className="sk" style={{ height: 120 }} /> : !shownFb.length ? <div className="empty">Nothing here.</div> : shownFb.map((x) => (
          <article className="adfb" key={x.id}><div className="adfbh"><span className="chip">{x.category}</span>{x.rating ? <span className="mono">{'*'.repeat(x.rating)}{'-'.repeat(5 - x.rating)}</span> : null}<span className="sub">{x.email}, {ago(x.created_at)}{x.page ? `, from ${x.page}` : ''}</span><span className={'chip ' + (x.status === 'new' ? 'bad' : x.status === 'done' ? 'ok' : '')}>{x.status}</span></div>
            <p>{x.message}</p><div className="acts"><button className="btn ghost sm" onClick={() => setStatus(x.id, 'seen')} disabled={x.status === 'seen'}>Seen</button><button className="btn ghost sm" onClick={() => setStatus(x.id, 'done')} disabled={x.status === 'done'}>Done</button><button className="btn ghost sm" onClick={() => setStatus(x.id, 'new')} disabled={x.status === 'new'}>Mark new</button></div></article>))}
      </section>}

      {tab === 'Access' && <>
        <section className="panel" style={{ marginBottom: 16 }}><h2><span>Invite link</span></h2>
          <div className="adlink"><input className="in" readOnly value={link} aria-label="Invite link" onFocus={(e) => e.currentTarget.select()} /><button className="btn solid" onClick={() => { navigator.clipboard?.writeText(link); flash('Link copied'); }}><Icon n="link" size={18} /><span>Copy</span></button></div>
          <div className="sub" style={{ marginTop: 8 }}>Share this with students. It lists the features and takes them to Google sign-in.</div></section>
        <section className="panel" style={{ marginBottom: 16 }}><h2><span>Who can join</span></h2>
          <div className="adrow"><div><b>Sign-ups open</b><div className="sub">Turn off to stop every new account, including college ones. People already in are not affected.</div></div><Switch on={st.signups_open} set={(v) => { setSt({ ...st, signups_open: v }); save({ signups_open: v }); }} label="Sign-ups open or closed" /></div>
          <div className="adrow"><div><b>Invite only for GSV students</b><div className="sub">On: only the domains and emails below can create an account. Off: anyone with a Google account can join.</div></div><Switch on={st.restrict_domain} set={(v) => { setSt({ ...st, restrict_domain: v }); save({ restrict_domain: v }); }} label="Invite only on or off" /></div>
          <div className="field"><span className="label">Allowed email domains</span><div className="chips">{st.allowed_domains.map((d) => <span className="chip" key={d}>@{d} <button className="x" aria-label={`Remove ${d}`} onClick={() => { const v = st.allowed_domains.filter((x) => x !== d); if (!v.length) return setErr('Keep at least one domain.'); setSt({ ...st, allowed_domains: v }); save({ allowed_domains: v }); }}>x</button></span>)}</div>
            <div className="adlink"><input className="in" placeholder="gsv.ac.in" value={dom} onChange={(e) => setDom(e.target.value)} aria-label="Add a domain" /><button className="btn" onClick={() => { const d = dom.trim().toLowerCase().replace(/^@/, ''); if (!d) return; const v = [...new Set([...st.allowed_domains, d])]; setSt({ ...st, allowed_domains: v }); setDom(''); save({ allowed_domains: v }); }}>Add domain</button></div></div>
          <div className="field"><span className="label">Individual emails allowed outside those domains</span><div className="chips">{st.allowed_emails.map((d) => <span className="chip" key={d}>{d} <button className="x" aria-label={`Remove ${d}`} onClick={() => { const v = st.allowed_emails.filter((x) => x !== d); setSt({ ...st, allowed_emails: v }); save({ allowed_emails: v }); }}>x</button></span>)}{!st.allowed_emails.length && <span className="sub">None</span>}</div>
            <div className="adlink"><input className="in" type="email" placeholder="name@example.com" value={mail} onChange={(e) => setMail(e.target.value)} aria-label="Add an email" /><button className="btn" onClick={() => { const d = mail.trim().toLowerCase(); if (!d) return; const v = [...new Set([...st.allowed_emails, d])]; setSt({ ...st, allowed_emails: v }); setMail(''); save({ allowed_emails: v }); }}>Add email</button></div></div>
          <div className="sub">The rule is enforced in the database for every sign-up method. While invite only is on, nobody outside these domains can create an account.</div></section>
      </>}
    </div>
  );
}
