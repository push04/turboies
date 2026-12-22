'use client';
import { useRef, useState } from 'react';
import Icon from './Icon';
/** records the microphone, converts to 16 kHz mono WAV in the browser, sends to /api/transcribe */
async function toWav(blob: Blob) {
  const ctx = new AudioContext(); const buf = await ctx.decodeAudioData(await blob.arrayBuffer()); await ctx.close();
  const off = new OfflineAudioContext(1, Math.ceil(buf.duration * 16000), 16000); const src = off.createBufferSource(); src.buffer = buf; src.connect(off.destination); src.start();
  const pcm = (await off.startRendering()).getChannelData(0); const out = new DataView(new ArrayBuffer(44 + pcm.length * 2));
  const w = (o: number, s: string) => [...s].forEach((c, i) => out.setUint8(o + i, c.charCodeAt(0)));
  w(0, 'RIFF'); out.setUint32(4, 36 + pcm.length * 2, true); w(8, 'WAVEfmt '); out.setUint32(16, 16, true); out.setUint16(20, 1, true); out.setUint16(22, 1, true);
  out.setUint32(24, 16000, true); out.setUint32(28, 32000, true); out.setUint16(32, 2, true); out.setUint16(34, 16, true); w(36, 'data'); out.setUint32(40, pcm.length * 2, true);
  pcm.forEach((s, i) => out.setInt16(44 + i * 2, Math.max(-1, Math.min(1, s)) * 32767, true));
  let bin = ''; new Uint8Array(out.buffer).forEach((b) => (bin += String.fromCharCode(b))); return btoa(bin);
}
export default function Voice({ onText, onError }: { onText: (t: string) => void; onError: (e: string) => void }) {
  const rec = useRef<MediaRecorder | null>(null); const [on, setOn] = useState(false); const [busy, setBusy] = useState(false);
  const toggle = async () => {
    if (on) { rec.current?.stop(); return; }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true }); const chunks: Blob[] = []; const mr = new MediaRecorder(stream); rec.current = mr;
      mr.ondataavailable = (e) => chunks.push(e.data);
      mr.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop()); setOn(false); setBusy(true);
        try { const wav = await toWav(new Blob(chunks)); const r = await fetch('/api/transcribe', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ wav }) }); const j = await r.json(); if (!r.ok) throw new Error(j.error); onText(j.text); }
        catch (e: any) { onError(e.message || 'Transcription failed'); } finally { setBusy(false); }
      };
      mr.start(); setOn(true);
    } catch { onError('Microphone not available'); }
  };
  return (<button type="button" className="icon-btn" onClick={toggle} disabled={busy} aria-label={on ? 'Stop recording' : 'Dictate'} title="Dictate" style={on ? { background: 'var(--ink)', color: 'var(--bg)' } : undefined}><Icon n="mic" /></button>);
}
