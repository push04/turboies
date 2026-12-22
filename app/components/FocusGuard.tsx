'use client';
import { useCallback, useEffect, useState } from 'react';
import Icon from './Icon';
/**
 * Distraction lock. Desktop: the app only shows while the page is in real full screen, visible and focused.
 * Touch devices cannot be forced into full screen (iOS Safari has no Fullscreen API), so there the lock covers
 * "page hidden or window not in focus" only; installing it to the home screen (PWA) gives true full screen.
 * Web pages cannot block OS notifications; turn on Focus / Do Not Disturb in the OS (see Settings).
 */
type Why = null | 'fullscreen' | 'away';
export default function FocusGuard({ children }: { children: React.ReactNode }) {
  const [why, setWhy] = useState<Why>(null);
  const [armed, setArmed] = useState(true);
  const [ready, setReady] = useState(false);
  const desktop = () => matchMedia('(hover:hover) and (pointer:fine)').matches;
  const check = useCallback(() => {
    if (localStorage.getItem('focus_lock') === 'off') return setWhy(null);
    const away = document.visibilityState !== 'visible' || !document.hasFocus();
    const fs = !!document.fullscreenElement || (window.innerHeight >= screen.height - 2 && window.innerWidth >= screen.width - 2);
    const w: Why = away ? 'away' : desktop() && !fs ? 'fullscreen' : null;
    setWhy((prev) => { if (w && !prev) { const n = Number(localStorage.getItem('interruptions') || 0) + 1; localStorage.setItem('interruptions', String(n)); window.dispatchEvent(new Event('focus-lost')); } return w; });
  }, []);
  useEffect(() => {
    setArmed(localStorage.getItem('focus_lock') !== 'off'); setReady(true); check();
    const ev: [EventTarget, string][] = [[document, 'visibilitychange'], [document, 'fullscreenchange'], [window, 'blur'], [window, 'focus'], [window, 'resize']];
    ev.forEach(([t, e]) => t.addEventListener(e, check)); const id = setInterval(check, 1500);
    return () => { ev.forEach(([t, e]) => t.removeEventListener(e, check)); clearInterval(id); };
  }, [check]);
  const enter = async () => {
    try {
      await document.documentElement.requestFullscreen({ navigationUI: 'hide' });
      (navigator as any).keyboard?.lock?.(['Escape']).catch(() => {});
      (navigator as any).wakeLock?.request?.('screen').catch(() => {});
    } catch {}
    window.focus(); check();
  };
  return (
    <>
      <div className={why && armed ? 'locked-content' : undefined} aria-hidden={!!(why && armed)} {...(why && armed ? { inert: true } : {})}>{children}</div>
      {ready && why && armed && (
        <div className="lock" role="alertdialog" aria-label="Focus lock">
          <div className="scan" />
          <div className="card">
            <div style={{ display: 'grid', placeItems: 'center', marginBottom: 18 }}><Icon n="lock" size={34} /></div>
            <div className="label">Focus lock engaged</div>
            <h1 style={{ fontSize: 22, margin: '8px 0 10px', fontWeight: 600 }}>{why === 'away' ? 'Return to this window' : 'Full screen required'}</h1>
            <p style={{ color: 'var(--mute)', marginBottom: 22 }}>{why === 'away' ? 'The session pauses while this window is hidden or not in focus.' : 'Practice is available only in full screen, with nothing else on show.'}</p>
            <button className="btn solid" onClick={enter}><Icon n="expand" size={18} /><span>Enter full screen</span></button>
          </div>
        </div>
      )}
    </>
  );
}
