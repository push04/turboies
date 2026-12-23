/** Reading preferences kept on this device: text size and reduced motion. Applied as data attributes on <html>. */
export type Prefs = { fs: 0 | 1 | 2; motion: 'system' | 'reduce' };
export const DEFAULTS: Prefs = { fs: 0, motion: 'system' };
export const readPrefs = (): Prefs => { try { return { ...DEFAULTS, ...JSON.parse(localStorage.getItem('turbo.prefs') || '{}') }; } catch { return DEFAULTS; } };
export function applyPrefs(p: Prefs = readPrefs()) { const h = document.documentElement; h.dataset.fs = String(p.fs); h.dataset.motion = p.motion; }
export const savePrefs = (p: Prefs) => { localStorage.setItem('turbo.prefs', JSON.stringify(p)); applyPrefs(p); };
