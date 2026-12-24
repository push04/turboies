'use client';
import { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react';
import { api, disconnect as drop, isConnected, login, token } from '@/lib/spotify';
export type Track = { name: string; artists: string; art: string; uri: string; url: string; duration: number };
type Ctx = {
  connected: boolean; ready: boolean; track: Track | null; paused: boolean; pos: number; volume: number; err: string; premium: boolean;
  connect: () => Promise<void>; disconnect: () => void; toggle: () => void; next: () => void; prev: () => void; seek: (ms: number) => void; setVolume: (v: number) => void;
  play: (what: { context_uri?: string; uris?: string[] }) => Promise<void>;
};
const C = createContext<Ctx | null>(null);
export const useSpotify = () => useContext(C)!;
declare global { interface Window { onSpotifyWebPlaybackSDKReady?: () => void; Spotify?: any } }

export default function SpotifyProvider({ children }: { children: React.ReactNode }) {
  const [connected, setConnected] = useState(false); const [ready, setReady] = useState(false); const [track, setTrack] = useState<Track | null>(null);
  const [paused, setPaused] = useState(true); const [pos, setPos] = useState(0); const [volume, setVol] = useState(0.6); const [err, setErr] = useState(''); const [premium, setPremium] = useState(true);
  const player = useRef<any>(null); const device = useRef(''); const at = useRef(0); const dur = useRef(0);
  useEffect(() => { setConnected(isConnected()); try { const v = localStorage.getItem('turbo.spotify.vol'); if (v) setVol(+v); } catch {} }, []);

  useEffect(() => { // load the SDK once connected, create the in-page player
    if (!connected || player.current) return;
    const boot = () => {
      const p = new window.Spotify.Player({ name: 'Crankwise study', getOAuthToken: async (cb: (t: string) => void) => { const t = await token(); if (t) cb(t); }, volume: 0.6 });
      p.addListener('ready', async ({ device_id }: any) => { device.current = device_id; setReady(true); setErr(''); try { await api('/me/player', { method: 'PUT', body: JSON.stringify({ device_ids: [device_id], play: false }) }); } catch {} });
      p.addListener('not_ready', () => setReady(false));
      p.addListener('player_state_changed', (s: any) => {
        if (!s) return; const t = s.track_window.current_track; at.current = Date.now(); dur.current = s.duration; setPaused(s.paused); setPos(s.position);
        setTrack(t ? { name: t.name, artists: t.artists.map((a: any) => a.name).join(', '), art: t.album.images?.[1]?.url || t.album.images?.[0]?.url || '', uri: t.uri, url: `https://open.spotify.com/track/${t.id}`, duration: s.duration } : null);
      });
      p.addListener('account_error', () => { setPremium(false); setErr('Spotify Premium is needed to play music inside a web page.'); });
      p.addListener('authentication_error', () => { setErr('Spotify sign-in expired. Connect again.'); drop(); setConnected(false); });
      p.addListener('initialization_error', () => setErr('This browser cannot play Spotify here. Try Chrome, Edge or Firefox on a computer or a phone.'));
      p.connect(); player.current = p;
    };
    if (window.Spotify) boot(); else { window.onSpotifyWebPlaybackSDKReady = boot; const s = document.createElement('script'); s.src = 'https://sdk.scdn.co/spotify-player.js'; s.async = true; document.body.appendChild(s); }
  }, [connected]);

  useEffect(() => { // smooth progress between SDK events
    const id = setInterval(() => { if (!paused && dur.current) setPos((p) => Math.min(dur.current, p + 500)); }, 500); return () => clearInterval(id);
  }, [paused]);

  const connect = useCallback(async () => { try { await login(); } catch (e: any) { setErr(e.message); } }, []);
  const disconnect = useCallback(() => { player.current?.disconnect(); player.current = null; drop(); setConnected(false); setReady(false); setTrack(null); }, []);
  const play = useCallback(async (what: { context_uri?: string; uris?: string[] }) => {
    setErr(''); try { await player.current?.activateElement?.(); await api(`/me/player/play?device_id=${device.current}`, { method: 'PUT', body: JSON.stringify(what) }); } catch (e: any) { setErr(e.message); }
  }, []);
  const value: Ctx = {
    connected, ready, track, paused, pos, volume, err, premium, connect, disconnect, play,
    toggle: () => player.current?.togglePlay(), next: () => player.current?.nextTrack(), prev: () => player.current?.previousTrack(),
    seek: (ms) => { player.current?.seek(ms); setPos(ms); },
    setVolume: (v) => { setVol(v); player.current?.setVolume(v); try { localStorage.setItem('turbo.spotify.vol', String(v)); } catch {} },
  };
  return <C.Provider value={value}>{children}</C.Provider>;
}
