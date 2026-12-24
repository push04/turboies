-- Admin dashboard, feature switches, feedback, and the college-only sign-up gate.
create table if not exists app_settings (key text primary key, value jsonb not null, updated_at timestamptz not null default now());
alter table app_settings enable row level security;
drop policy if exists read_settings on app_settings;
create policy read_settings on app_settings for select to authenticated using (true);   -- no secrets live here; writes only through the server (service role)
insert into app_settings(key, value) values
  ('signups_open', 'true'),
  ('allowed_domains', '["gsv.ac.in"]'),
  ('allowed_emails', '[]'),
  ('features', '{"practice":true,"mock":true,"weak":true,"search":true,"generate":true,"ask":true,"listen":true,"music":true,"feedback":true}'),
  ('announcement', '{"on":false,"text":""}')
on conflict (key) do nothing;

create table if not exists admins (user_id uuid primary key references auth.users(id) on delete cascade, email text, created_at timestamptz not null default now());
alter table admins enable row level security;   -- no policy: only the service role reads or writes
create or replace function public.is_admin() returns boolean language sql stable security definer set search_path = public as
  $$ select exists (select 1 from public.admins where user_id = auth.uid()) $$;
revoke all on function public.is_admin() from public, anon; grant execute on function public.is_admin() to authenticated;

create table if not exists feedback (
  id bigint generated always as identity primary key,
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  email text, category text not null default 'other' check (category in ('bug','idea','question','other')),
  rating smallint check (rating between 1 and 5), message text not null check (char_length(message) between 3 and 2000),
  page text, status text not null default 'new' check (status in ('new','seen','done')), created_at timestamptz not null default now());
alter table feedback enable row level security;
drop policy if exists fb_insert on feedback; drop policy if exists fb_own on feedback;
create policy fb_insert on feedback for insert to authenticated with check (user_id = auth.uid());
create policy fb_own on feedback for select to authenticated using (user_id = auth.uid());

-- Sign-up gate: runs for EVERY new account (Google, password, or created by the server), so it cannot be bypassed from the browser.
create or replace function public.gate_signup() returns trigger language plpgsql security definer set search_path = public as $$
declare e text := lower(coalesce(new.email, '')); is_open boolean; doms jsonb; ex jsonb;
begin
  select coalesce((value #>> '{}')::boolean, true) into is_open from public.app_settings where key = 'signups_open';
  select value into doms from public.app_settings where key = 'allowed_domains';
  select value into ex from public.app_settings where key = 'allowed_emails';
  if ex is not null and ex ? e then return new; end if;
  if is_open is false then raise exception 'Sign-ups are closed right now.'; end if;
  if doms is not null and exists (select 1 from jsonb_array_elements_text(doms) d where e like '%@' || lower(d)) then return new; end if;
  raise exception 'Only college email addresses can join.';
end $$;
drop trigger if exists gate_signup on auth.users;
create trigger gate_signup before insert on auth.users for each row execute function public.gate_signup();

create or replace function public.admin_users() returns table (id uuid, email text, provider text, created_at timestamptz, last_sign_in_at timestamptz, banned_until timestamptz, attempts bigint, last_attempt timestamptz, is_admin boolean)
language sql security definer set search_path = public, auth as $$
  select u.id, u.email::text, u.raw_app_meta_data->>'provider', u.created_at, u.last_sign_in_at, u.banned_until, coalesce(a.n, 0), a.last, exists (select 1 from public.admins x where x.user_id = u.id)
  from auth.users u left join (select user_id, count(*) n, max(created_at) last from public.attempts group by user_id) a on a.user_id = u.id order by u.created_at desc $$;
create or replace function public.admin_overview() returns json language sql security definer set search_path = public, auth as $$
  select json_build_object(
    'users', (select count(*) from auth.users), 'new_7d', (select count(*) from auth.users where created_at > now() - interval '7 days'),
    'active_7d', (select count(distinct user_id) from public.attempts where created_at > now() - interval '7 days'),
    'attempts', (select count(*) from public.attempts), 'attempts_7d', (select count(*) from public.attempts where created_at > now() - interval '7 days'),
    'questions', (select count(*) from public.questions), 'answered', (select count(*) from public.questions where answer is not null),
    'reports_open', (select count(*) from public.question_reports where status = 'open'), 'feedback_new', (select count(*) from public.feedback where status = 'new'),
    'daily', (select coalesce(json_agg(json_build_object('d', d, 'n', n) order by d), '[]'::json) from (select g::date d, (select count(*) from public.attempts a where a.created_at::date = g::date) n from generate_series(current_date - 13, current_date, interval '1 day') g) t)) $$;
revoke all on function public.admin_users() from public, anon, authenticated; revoke all on function public.admin_overview() from public, anon, authenticated;
grant execute on function public.admin_users() to service_role; grant execute on function public.admin_overview() to service_role;
