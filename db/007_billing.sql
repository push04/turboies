-- Plans and billing. Written only by the server (service role); students can read their own row.
create table if not exists public.subscriptions (
  user_id uuid primary key references auth.users(id) on delete cascade,
  plan text not null default 'free' check (plan in ('free','plus')),
  status text not null default 'active' check (status in ('created','active','halted','cancelled','completed','expired')),
  plan_key text, source text not null default 'razorpay' check (source in ('razorpay','grant')),
  razorpay_subscription_id text unique, current_period_end timestamptz,
  created_at timestamptz not null default now(), updated_at timestamptz not null default now());
alter table public.subscriptions enable row level security;
drop policy if exists own_sub on public.subscriptions;
create policy own_sub on public.subscriptions for select to authenticated using (user_id = auth.uid());
create table if not exists public.billing_events (id bigserial primary key, event_id text unique, kind text, payload jsonb, created_at timestamptz default now());
alter table public.billing_events enable row level security;
-- monthly counter (Listen lessons): one row per user and month
create or replace function public.bump_usage_month(uid uuid, k text, cap int) returns boolean language plpgsql security definer set search_path = public as $$
declare c int;
begin
  insert into public.usage_daily(user_id, day, kind, n) values (uid, date_trunc('month', current_date)::date, k, 1)
    on conflict (user_id, day, kind) do update set n = public.usage_daily.n + 1 returning n into c;
  return c <= cap;
end $$;
revoke all on function public.bump_usage_month(uuid, text, int) from public, anon, authenticated;
grant execute on function public.bump_usage_month(uuid, text, int) to service_role;
