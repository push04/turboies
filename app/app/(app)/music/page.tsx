'use client';
import { useCallback, useEffect, useRef, useState } from 'react';
import Icon from '@/components/Icon';
import { useSpotify } from '@/components/SpotifyProvider';
import { api } from '@/lib/spotify';
type Pl = { id: string; name: string; uri: string; img: string; sub: string };
type Tr = { id: string; name: string; uri: string; img: string; sub: string };
const PICKS = ['deep focus', 'lofi study', 'instrumental study', 'classical focus', 'brown noise', 'ambient'];
const img = (a?: any[]) => a?.[1]?.url || a?.[0]?.url || '';
export default function Music() {
  const sp = useSpotify(); const [mine, setMine] = useState<Pl[]>([]); const [res, setRes] = useState<{ pl: Pl[]; tr: Tr[] } | null>(null); const [q, setQ] = useState(''); const [busy, setBusy] = useState(false); const [err, setErr] = useState('');
  const tm = useRef<any>(null);
  useEffect(() => { if (!sp.connected) return; api('/me/playlists?limit=30').then((j) => setMine((j?.items || []).filter(Boolean).map((p: any) => ({ id: p.id, name: p.name, uri: p.uri, img: img(p.images), sub: `${p.tracks?.total ?? ''} tracks` })))).catch((e) => setErr(e.message)); }, [sp.connected]);
  const search = useCallback(async (term: string) => {
    setBusy(true); setErr(''); try { const j = await api(`/search?q=${encodeURIComponent(term)}&type=playlist,track&limit=8`);
      setRes({ pl: (j?.playlists?.items || []).filter(Boolean).map((p: any) => ({ id: p.id, name: p.name, uri: p.uri, img: img(p.images), sub: p.owner?.display_name || '' })), tr: (j?.tracks?.items || []).filter(Boolean).map((t: any) => ({ id: t.id, name: t.name, uri: t.uri, img: img(t.album?.images), sub: t.artists.map((a: any) => a.name).join(', ') })) });
    } catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  }, []);
  useEffect(() => { clearTimeout(tm.current); if (q.trim().length < 2) { setRes(null); return; } tm.current = setTimeout(() => search(q.trim()), 350); return () => clearTimeout(tm.current); }, [q, search]);
  const Card = ({ p, track }: { p: Pl | Tr; track?: boolean }) => (
    <button className="mcard" onClick={() => sp.play(track ? { uris: [p.uri] } : { context_uri: p.uri })} disabled={!sp.ready} title={sp.ready ? 'Play' : 'The player is still starting'}>
      {p.img ? <img src={p.img} alt="" width={56} height={56} loading="lazy" /> : <span className="mph"><Icon n="wave" size={22} /></span>}
      <span className="mt"><b>{p.name}</b><span className="label">{p.sub}</span></span><Icon n="play" size={18} />
    </button>);
  if (!sp.connected) return (
    <div className="page" style={{ maxWidth: 640 }}><section className="panel">
      <h2><span>Music while you study</span></h2>
      <p style={{ marginBottom: 12 }}>Connect Spotify to play your playlists and focus music inside this app. The music keeps playing as you move between pages and during a mock test.</p>
      <ul className="list" style={{ marginBottom: 16 }}><li><span>Needs</span><span className="label">Spotify Premium</span></li><li><span>Permissions asked</span><span className="label">play music, read your playlists and library</span></li><li><span>Never asked</span><span className="label">changing playlists, following, your email is not stored here</span></li></ul>
      {sp.err && <div className="err" role="alert">{sp.err}</div>}
      <button className="btn solid" onClick={sp.connect}><Icon n="play" size={18} /><span>Connect Spotify</span></button>
      <p className="fine">You sign in on Spotify's own page. This app never sees your Spotify password.</p>
    </section></div>);
  return (
    <div className="page" style={{ maxWidth: 980 }}>
      {(sp.err || err) && <div className="err" role="alert">{sp.err || err}</div>}
      {!sp.premium && <div className="notice"><Icon n="alert" size={18} /><span>This Spotify account is not Premium, so Spotify blocks playback inside web pages. You can still open music in the Spotify app.</span></div>}
      <label className="searchbox"><Icon n="search" size={20} /><input className="in" type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search a playlist, song or artist" aria-label="Search Spotify" /></label>
      <div className="chips" style={{ margin: '14px 0 18px' }} role="group" aria-label="Focus picks">{PICKS.map((p) => <button key={p} className="tgl" onClick={() => setQ(p)}>{p}</button>)}</div>
      {!sp.ready && <p className="fine" role="status">Starting the player...</p>}
      {busy && <div className="sk" style={{ height: 60 }} />}
      {res && <>{res.pl.length > 0 && <section className="panel" style={{ marginBottom: 16 }}><h2><span>Playlists</span></h2><div className="mgrid">{res.pl.map((p) => <Card key={p.id} p={p} />)}</div></section>}
        {res.tr.length > 0 && <section className="panel" style={{ marginBottom: 16 }}><h2><span>Songs</span></h2><div className="mgrid">{res.tr.map((t) => <Card key={t.id} p={t} track />)}</div></section>}
        {!res.pl.length && !res.tr.length && <div className="empty">Nothing found for "{q}".</div>}</>}
      {!res && <section className="panel"><h2><span>Your playlists</span><span>{mine.length}</span></h2>{mine.length ? <div className="mgrid">{mine.map((p) => <Card key={p.id} p={p} />)}</div> : <div className="empty">No playlists found yet. Search above, or pick a focus tag.</div>}</section>}
      <div className="acts" style={{ marginTop: 18 }}><button className="btn ghost" onClick={sp.disconnect}><Icon n="x" size={18} /><span>Disconnect Spotify</span></button></div>
      <p className="fine">Music and artwork are provided by Spotify. Use the title in the player to open a track in Spotify.</p>
    </div>
  );
}
