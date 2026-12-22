'use client';
import { useState } from 'react';
import { useRouter } from 'next/navigation';
import Icon from '@/components/Icon';
import ThemeToggle from '@/components/ThemeToggle';
import { supabaseBrowser } from '@/lib/supabase/client';
export default function Login() {
  const [mode, setMode] = useState<'in' | 'up'>('in'); const [email, setEmail] = useState(''); const [pw, setPw] = useState('');
  const [err, setErr] = useState(''); const [info, setInfo] = useState(''); const [busy, setBusy] = useState(false); const router = useRouter();
  const go = async (e: React.FormEvent) => {
    e.preventDefault(); setErr(''); setInfo(''); setBusy(true);
    const sb = supabaseBrowser();
    const id = email.trim().includes('@') ? email.trim() : `${email.trim().toLowerCase()}@turboies.online`;
    const { data, error } = mode === 'in' ? await sb.auth.signInWithPassword({ email: id, password: pw }) : await sb.auth.signUp({ email: id, password: pw });
    setBusy(false);
    if (error) return setErr(error.message);
    if (mode === 'up' && !data.session) return setInfo('Account created. Check your email to confirm it, then sign in.');
    router.replace('/'); router.refresh();
  };
  return (
    <main style={{ minHeight: '100dvh', display: 'grid', placeItems: 'center', padding: 20 }}>
      <div style={{ position: 'fixed', top: 16, right: 16 }}><ThemeToggle /></div>
      <form className="panel" onSubmit={go} style={{ width: '100%', maxWidth: 400, padding: 30 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 26 }}>
          <span className="rail brand" style={{ all: 'unset' }}><Icon n="logo" size={34} /></span>
          <div><div style={{ fontWeight: 600, fontSize: 18, letterSpacing: '.01em' }}>turboIES</div><div className="label">Mechanical, ESE objective</div></div>
        </div>
        <div className="tabs" role="tablist">
          <button type="button" role="tab" aria-selected={mode === 'in'} onClick={() => setMode('in')}>Sign in</button>
          <button type="button" role="tab" aria-selected={mode === 'up'} onClick={() => setMode('up')}>Create account</button>
        </div>
        <label className="field"><span className="label">Email or username</span><input className="in" type="text" required autoComplete="username" autoCapitalize="none" spellCheck={false} value={email} onChange={(e) => setEmail(e.target.value)} /></label>
        <label className="field"><span className="label">Password</span><input className="in" type="password" required minLength={8} autoComplete={mode === 'in' ? 'current-password' : 'new-password'} value={pw} onChange={(e) => setPw(e.target.value)} /></label>
        {err && <div className="err" role="alert">{err}</div>}{info && <div className="err" role="status">{info}</div>}
        <button className="btn solid" style={{ width: '100%', marginTop: 8 }} disabled={busy}><span>{busy ? 'Please wait' : mode === 'in' ? 'Sign in' : 'Create account'}</span><Icon n="arrow" size={18} /></button>
      </form>
    </main>
  );
}
