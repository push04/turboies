'use client';
import Link from 'next/link';
import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { finishLogin } from '@/lib/spotify';
export default function Callback() {
  const router = useRouter(); const [msg, setMsg] = useState('Connecting to Spotify...'); const [bad, setBad] = useState(false);
  useEffect(() => {
    const q = new URLSearchParams(location.search); const code = q.get('code'); const state = q.get('state'); const e = q.get('error');
    if (e || !code || !state) { setBad(true); setMsg(e === 'access_denied' ? 'You chose not to allow access, so Spotify was not connected.' : 'Spotify did not return a sign-in code.'); return; }
    finishLogin(code, state).then(() => { setMsg('Connected.'); location.replace('/music'); }).catch((x) => { setBad(true); setMsg(x.message); });
  }, [router]);
  return <div className="page" style={{ maxWidth: 560 }}><section className="panel"><h2><span>Spotify</span></h2><p role="status">{msg}</p>{bad && <div className="acts"><Link className="btn solid" href="/music"><span>Back to Music</span></Link></div>}</section></div>;
}
