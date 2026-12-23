'use client';
import Link from 'next/link';
import { useState } from 'react';
import Icon from './Icon';
import { useSpotify } from './SpotifyProvider';
const fmt = (ms: number) => { const s = Math.floor(ms / 1000); return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`; };
/** Persistent mini player: stays on every page so music continues while you practise. Hidden until a track exists. */
export default function MiniPlayer() {
  const sp = useSpotify(); const [open, setOpen] = useState(false);
  if (!sp.connected || !sp.track) return null; const t = sp.track;
  return (
    <div className={'mp' + (open ? ' open' : '')} role="region" aria-label="Music player">
      <div className="mp-row">
        {t.art && <img className="mp-art" src={t.art} alt="" width={40} height={40} />}
        <div className="mp-meta"><a href={t.url} target="_blank" rel="noreferrer" className="mp-title" title="Open in Spotify">{t.name}</a><span className="mp-artist">{t.artists}</span></div>
        <div className="mp-ctl">
          <button className="icon-btn" aria-label="Previous track" onClick={sp.prev}><Icon n="skip" size={16} style={{ transform: 'scaleX(-1)' }} /></button>
          <button className="icon-btn solid" aria-label={sp.paused ? 'Play' : 'Pause'} onClick={sp.toggle}><Icon n={sp.paused ? 'play' : 'pause'} size={18} /></button>
          <button className="icon-btn" aria-label="Next track" onClick={sp.next}><Icon n="skip" size={16} /></button>
          <button className="icon-btn mp-more" aria-label={open ? 'Hide controls' : 'More controls'} aria-expanded={open} onClick={() => setOpen(!open)}><Icon n="sliders" size={16} /></button>
        </div>
      </div>
      <div className="mp-bar"><span className="mono">{fmt(sp.pos)}</span><input type="range" min={0} max={t.duration} value={sp.pos} aria-label="Seek" onChange={(e) => sp.seek(+e.target.value)} style={{ ['--p' as any]: `${(100 * sp.pos) / Math.max(1, t.duration)}%` }} /><span className="mono">{fmt(t.duration)}</span></div>
      {open && <div className="mp-extra"><label className="mp-vol"><span className="label">Volume</span><input type="range" min={0} max={1} step={0.02} value={sp.volume} aria-label="Volume" onChange={(e) => sp.setVolume(+e.target.value)} style={{ ['--p' as any]: `${sp.volume * 100}%` }} /></label><Link className="linkbtn" href="/music">Open the music page</Link><a className="linkbtn" href={t.url} target="_blank" rel="noreferrer">Open in Spotify</a></div>}
    </div>
  );
}
