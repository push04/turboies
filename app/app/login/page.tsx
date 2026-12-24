'use client';
import { useEffect, useRef, useState } from 'react';
import { useRouter } from 'next/navigation';
import Icon from '@/components/Icon';
import ThemeToggle from '@/components/ThemeToggle';
import { supabaseBrowser } from '@/lib/supabase/client';
export default function Login() {
  const [mode, setMode] = useState<'in' | 'up'>('in'); const [email, setEmail] = useState(''); const [pw, setPw] = useState('');
  const [show, setShow] = useState(false); const [pw2, setPw2] = useState(''); const [caps, setCaps] = useState(false); const [remember, setRemember] = useState(true); const idRef = useRef<HTMLInputElement>(null); const pwRef = useRef<HTMLInputElement>(null);
  const [err, setErr] = useState(''); const [info, setInfo] = useState(''); const [busy, setBusy] = useState(false); const router = useRouter();
  useEffect(() => { const back = () => setBusy(false); window.addEventListener('pageshow', back); return () => window.removeEventListener('pageshow', back); }, []);
  useEffect(() => { const qs = new URLSearchParams(location.search); if (qs.get('e') === 'domain') setErr('Invite only for GSV students. Sign in with your @gsv.ac.in account.'); if (qs.get('e') === 'google') setErr('Google sign-in did not finish' + (qs.get('m') ? ` (${qs.get('m')})` : '') + '. Try again in the same browser tab, or use a username and password.'); const u = localStorage.getItem('turboies.user'); if (u) { setEmail(u); pwRef.current?.focus(); } else idRef.current?.focus(); }, []);
  const score = (() => { let n = 0; if (pw.length >= 8) n++; if (pw.length >= 12) n++; if (/[a-z]/.test(pw) && /[A-Z]/.test(pw)) n++; if (/\d/.test(pw) && /[^A-Za-z0-9]/.test(pw)) n++; return n; })();
  const nice = (m: string) => /invalid login/i.test(m) ? 'That username or password is not right.' : /already registered/i.test(m) ? 'An account with this name already exists. Try signing in.' : /rate limit|too many/i.test(m) ? 'Too many attempts. Wait a minute and try again.' : /fetch|network/i.test(m) ? 'No connection. Check your network.' : m;
  const google = async () => {
    setErr(''); setBusy(true);
    const { error } = await supabaseBrowser().auth.signInWithOAuth({ provider: 'google', options: { redirectTo: `${location.origin}/auth/callback`, queryParams: { prompt: 'select_account', hd: 'gsv.ac.in' } } });
    if (error) { setBusy(false); setErr(error.message); }
  };
  const go = async (e: React.FormEvent) => {
    e.preventDefault(); setErr(''); setInfo('');
    if (mode === 'up' && pw !== pw2) return setErr('The two passwords do not match.');
    setBusy(true);
    const sb = supabaseBrowser();
    const bare = !email.trim().includes('@'); const id = bare ? `${email.trim().toLowerCase()}@crankwise.online` : email.trim();
    if (mode === 'up') {
      const r = await fetch('/api/signup', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id: email, password: pw }) });
      if (!r.ok) { setBusy(false); return setErr((await r.json().catch(() => ({}))).error || 'Could not create the account.'); }
    }
    let { error } = await sb.auth.signInWithPassword({ email: id, password: pw });
    if (error && bare) ({ error } = await sb.auth.signInWithPassword({ email: `${email.trim().toLowerCase()}@turboies.online`, password: pw })); // accounts made before the rename
    setBusy(false);
    if (error) return setErr(nice(error.message));
    if (remember) localStorage.setItem('turboies.user', email.trim()); else localStorage.removeItem('turboies.user');
    router.replace('/'); router.refresh();
  };
  return (
    <main style={{ minHeight: '100dvh', display: 'grid', placeItems: 'center', padding: 20 }}>
      <div style={{ position: 'fixed', top: 16, right: 16 }}><ThemeToggle /></div>
      <form className="panel" onSubmit={go} style={{ width: '100%', maxWidth: 400, padding: 30 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 26 }}>
          <span className="rail brand" style={{ all: 'unset' }}><Icon n="logo" size={34} /></span>
          <div><div style={{ fontWeight: 600, fontSize: 18, letterSpacing: '.01em' }}>Crankwise</div><div className="label">Practice tool for mechanical engineering exams</div></div>
        </div>
        <div className="tabs" role="tablist">
          <button type="button" role="tab" aria-selected={mode === 'in'} onClick={() => { setMode('in'); setErr(''); setInfo(''); }}>Sign in</button>
        </div>
        <button type="button" className="btn gbtn" onClick={google} disabled={busy}><span className="gmark" aria-hidden="true"><Icon n="google" size={20} /></span><span>Continue with GSV Google</span></button>
        <p className="note">Invite only for GSV students. Use your @gsv.ac.in account.</p>
        <div className="or" aria-hidden="true"><span>or sign in with a username</span></div>
        <label className="field"><span className="label">{mode === 'up' ? 'Choose a username (or use your email)' : 'Email or username'}</span><input ref={idRef} className="in" type="text" required autoComplete="username" autoCapitalize="none" spellCheck={false} value={email} onChange={(e) => setEmail(e.target.value)} /></label>
        <label className="field"><span className="label">Password</span>
          <span className="pwrap">
            <input ref={pwRef} className="in" type={show ? 'text' : 'password'} required minLength={8} autoComplete={mode === 'in' ? 'current-password' : 'new-password'} value={pw}
              onChange={(e) => setPw(e.target.value)} onKeyUp={(e) => setCaps(e.getModifierState('CapsLock'))} onBlur={() => setCaps(false)} />
            <button type="button" className="eye" onClick={() => setShow((v) => !v)} aria-label={show ? 'Hide password' : 'Show password'} aria-pressed={show} title={show ? 'Hide password' : 'Show password'}><Icon n={show ? 'eyeoff' : 'eye'} size={18} /></button>
          </span>
        </label>
        {caps && <div className="hint" role="status"><Icon n="alert" size={14} /> Caps Lock is on</div>}
        {mode === 'up' && (<>
          <div className="meter" aria-hidden="true">{[0, 1, 2, 3].map((i) => <i key={i} className={i < score ? 'on' : ''} />)}<span className="label">{['Too short', 'Weak', 'Fair', 'Good', 'Strong'][score]}</span></div>
          <label className="field"><span className="label">Confirm password</span><input className="in" type={show ? 'text' : 'password'} required minLength={8} autoComplete="new-password" value={pw2} onChange={(e) => setPw2(e.target.value)} /></label>
        </>)}
        <label className="check"><input type="checkbox" checked={remember} onChange={(e) => setRemember(e.target.checked)} /><span>Remember my username on this device</span></label>
        {err && <div className="err" role="alert">{err}</div>}{info && <div className="err" role="status">{info}</div>}
        <button className="btn solid" style={{ width: '100%', marginTop: 8 }} disabled={busy}><span>{busy ? 'Please wait' : mode === 'in' ? 'Sign in' : 'Create account'}</span><Icon n="arrow" size={18} /></button>
        <p className="legalnote">By continuing you accept the <a href="/terms" target="_blank" rel="noreferrer">terms</a> and <a href="/privacy" target="_blank" rel="noreferrer">privacy policy</a>.</p>
      </form>
    </main>
  );
}
