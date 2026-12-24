import type { SupabaseClient } from '@supabase/supabase-js';
/** Features the admin can switch on or off. The path decides which screen a switch controls. */
export const FEATURES: { key: string; label: string; path: string; note: string }[] = [
  { key: 'practice', label: 'Practice', path: '/practice', note: 'Choose filters and work through questions' },
  { key: 'mock', label: 'Mock tests', path: '/mock', note: 'Timed tests with negative marking' },
  { key: 'weak', label: 'Weak topics', path: '/weak', note: 'Every wrong answer grouped by chapter and topic' },
  { key: 'search', label: 'Search', path: '/search', note: 'Find questions by words or paper' },
  { key: 'generate', label: 'Generate questions', path: '/generate', note: 'AI-written practice from bank questions' },
  { key: 'ask', label: 'Ask the tutor', path: '/ask', note: 'AI explanations, voice and photos' },
  { key: 'listen', label: 'Listen', path: '/listen', note: 'Short spoken lessons' },
  { key: 'music', label: 'Music', path: '/music', note: 'Spotify player' },
  { key: 'feedback', label: 'Feedback', path: '/feedback', note: 'Students can send feedback' },
];
export type Flags = Record<string, boolean>;
export type Settings = { features: Flags; announcement: { on: boolean; text: string }; signups_open: boolean; restrict_domain: boolean; allowed_domains: string[]; allowed_emails: string[] };
export const DEFAULTS: Settings = { features: Object.fromEntries(FEATURES.map((f) => [f.key, true])), announcement: { on: false, text: '' }, signups_open: true, restrict_domain: true, allowed_domains: ['gsv.ac.in'], allowed_emails: [] };
export const featureOfPath = (p: string) => FEATURES.find((f) => p === f.path || p.startsWith(f.path + '/'))?.key;
export function merge(rows: { key: string; value: unknown }[] | null): Settings {
  const s: Settings = { ...DEFAULTS, features: { ...DEFAULTS.features } };
  (rows || []).forEach(({ key, value }) => {
    if (key === 'features' && value && typeof value === 'object') s.features = { ...s.features, ...(value as Flags) };
    else if (key === 'announcement' && value && typeof value === 'object') s.announcement = { ...s.announcement, ...(value as Settings['announcement']) };
    else if (key === 'signups_open') s.signups_open = value !== false;
    else if (key === 'restrict_domain') s.restrict_domain = value !== false;
    else if (key === 'allowed_domains' && Array.isArray(value)) s.allowed_domains = value as string[];
    else if (key === 'allowed_emails' && Array.isArray(value)) s.allowed_emails = value as string[];
  });
  return s;
}
export async function loadSettings(sb: SupabaseClient): Promise<Settings> {
  const { data } = await sb.from('app_settings').select('key,value'); return merge(data as any);
}
