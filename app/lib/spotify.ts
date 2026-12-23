/** Spotify sign-in (Authorization Code with PKCE: no client secret anywhere) and a small Web API helper. Browser only. */
export const CLIENT_ID = process.env.NEXT_PUBLIC_SPOTIFY_CLIENT_ID || '';
// Least privilege: playback in this page, reading your playlists and library, and what is playing.
export const SCOPES = ['streaming', 'user-read-email', 'user-read-private', 'user-read-playback-state', 'user-modify-playback-state', 'user-read-currently-playing', 'playlist-read-private', 'playlist-read-collaborative', 'user-library-read', 'user-read-recently-played'];
const K = 'turbo.spotify'; const V = 'turbo.spotify.pkce';
type Tok = { access: string; refresh: string; exp: number };
export const redirectUri = () => `${location.origin}/spotify/callback`;
const b64 = (buf: ArrayBuffer) => btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const rand = (n: number) => b64(crypto.getRandomValues(new Uint8Array(n)).buffer);
const read = (): Tok | null => { try { return JSON.parse(localStorage.getItem(K) || 'null'); } catch { return null; } };
export const isConnected = () => !!read();
export const disconnect = () => localStorage.removeItem(K);
export async function login() {
  if (!CLIENT_ID) throw new Error('Spotify is not configured for this site yet.');
  const verifier = rand(64); const state = rand(16); const challenge = b64(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(verifier)));
  sessionStorage.setItem(V, JSON.stringify({ verifier, state }));
  const q = new URLSearchParams({ client_id: CLIENT_ID, response_type: 'code', redirect_uri: redirectUri(), scope: SCOPES.join(' '), code_challenge_method: 'S256', code_challenge: challenge, state, show_dialog: 'false' });
  location.href = `https://accounts.spotify.com/authorize?${q}`;
}
async function tokenReq(body: Record<string, string>): Promise<Tok> {
  const r = await fetch('https://accounts.spotify.com/api/token', { method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded' }, body: new URLSearchParams({ client_id: CLIENT_ID, ...body }) });
  const j = await r.json().catch(() => ({})); if (!r.ok) throw new Error(j.error_description || j.error || 'Spotify sign-in failed.');
  const old = read(); return { access: j.access_token, refresh: j.refresh_token || old?.refresh || '', exp: Date.now() + (j.expires_in - 60) * 1000 };
}
/** Called on /spotify/callback with the ?code and ?state from Spotify. */
export async function finishLogin(code: string, state: string) {
  const s = JSON.parse(sessionStorage.getItem(V) || 'null'); sessionStorage.removeItem(V);
  if (!s || s.state !== state) throw new Error('The sign-in did not match. Start again from the Music page.');
  localStorage.setItem(K, JSON.stringify(await tokenReq({ grant_type: 'authorization_code', code, redirect_uri: redirectUri(), code_verifier: s.verifier })));
}
export async function token(): Promise<string | null> {
  const t = read(); if (!t) return null; if (Date.now() < t.exp) return t.access;
  try { const n = await tokenReq({ grant_type: 'refresh_token', refresh_token: t.refresh }); localStorage.setItem(K, JSON.stringify(n)); return n.access; } catch { disconnect(); return null; }
}
export async function api<T = any>(path: string, init: RequestInit = {}): Promise<T | null> {
  const a = await token(); if (!a) throw new Error('Not connected to Spotify.');
  const r = await fetch(`https://api.spotify.com/v1${path}`, { ...init, headers: { Authorization: `Bearer ${a}`, 'Content-Type': 'application/json', ...(init.headers || {}) } });
  if (r.status === 204 || r.status === 202) return null;
  const j = await r.json().catch(() => null); if (!r.ok) throw new Error(j?.error?.message || `Spotify error ${r.status}`); return j;
}
