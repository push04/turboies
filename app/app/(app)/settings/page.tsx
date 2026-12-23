'use client';
import { useEffect, useState } from 'react';
import Icon from '@/components/Icon';
import { Prefs, readPrefs, savePrefs, DEFAULTS } from '@/lib/prefs';
export default function Settings() {
  const [pf, setPf] = useState<Prefs>(DEFAULTS); useEffect(() => setPf(readPrefs()), []);
  const upd = (p: Partial<Prefs>) => { const n = { ...pf, ...p }; setPf(n); savePrefs(n); };
  const [lock, setLock] = useState(true); const [n, setN] = useState(0); const [confirm, setConfirm] = useState(false);
  useEffect(() => { setLock(localStorage.getItem('focus_lock') !== 'off'); setN(Number(localStorage.getItem('interruptions') || 0)); }, []);
  const set = (on: boolean) => { localStorage.setItem('focus_lock', on ? 'on' : 'off'); setLock(on); setConfirm(false); };
  return (
    <div className="page" style={{ maxWidth: 760 }}>
      <section className="panel" style={{ ['--i' as any]: 0, marginBottom: 16 }}>
        <h2><span>Reading</span></h2>
        <div className="field"><span className="label">Text size</span><div className="seg" role="group" aria-label="Text size">{([[0, 'Normal'], [1, 'Large'], [2, 'Larger']] as const).map(([k, v]) => <button key={k} aria-pressed={pf.fs === k} onClick={() => upd({ fs: k })}><Icon n="text" size={16 + k * 2} style={{ marginRight: 6, verticalAlign: -3 }} />{v}</button>)}</div></div>
        <div className="field"><span className="label">Animation</span><div className="seg" role="group" aria-label="Animation">{([['system', 'Follow my device'], ['reduce', 'Reduce motion']] as const).map(([k, v]) => <button key={k} aria-pressed={pf.motion === k} onClick={() => upd({ motion: k })}>{v}</button>)}</div></div>
        <p className="sub">Question images can be pinched or double-tapped to zoom on a phone, and zoomed with the plus and minus buttons on a computer.</p>
      </section>
      <section className="panel" style={{ ['--i' as any]: 0 }}>
        <h2><span>Focus lock</span><span className="chip">{lock ? 'on' : 'off'}</span></h2>
        <p style={{ marginBottom: 14 }}>On a computer the app opens only in full screen, and covers itself when the window is hidden or loses focus. On a phone it covers itself when you leave the app. Time stops counting while it is covered.</p>
        <p className="sub" style={{ marginBottom: 16 }}>Interruptions recorded on this device: <span className="mono">{n}</span></p>
        {lock ? (confirm ? <div style={{ display: 'flex', gap: 10 }}><button className="btn solid" onClick={() => set(false)}><span>Yes, turn it off</span></button><button className="btn ghost" onClick={() => setConfirm(false)}><span>Keep it on</span></button></div>
          : <button className="btn ghost" onClick={() => setConfirm(true)}><Icon n="lock" size={18} /><span>Turn off</span></button>)
          : <button className="btn solid" onClick={() => set(true)}><Icon n="lock" size={18} /><span>Turn on</span></button>}
      </section>
      <section className="panel" style={{ ['--i' as any]: 1, marginTop: 16 }}>
        <h2><span>Notifications</span></h2>
        <p>A web page cannot silence your system notifications. This app never asks to send any. To remove the rest, switch on Do Not Disturb (Windows: Focus, Android and iPhone: Do Not Disturb) before you start.</p>
        <p style={{ marginTop: 14 }}><a className="btn" href="ms-settings:quietmomentspresentation"><Icon n="sliders" size={18} /><span>Open Windows focus settings</span></a></p>
      </section>
    </div>
  );
}
