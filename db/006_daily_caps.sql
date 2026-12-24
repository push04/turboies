-- Per-user daily usage caps (images, AI calls). Server-side only.
create table if not exists public.usage_daily (user_id uuid not null, day date not null default current_date, kind text not null, n int not null default 0, primary key (user_id, day, kind));
alter table public.usage_daily enable row level security;
create or replace function public.bump_usage(uid uuid, k text, cap int) returns boolean language plpgsql security definer set search_path = public as $$
declare c int;
begin
  insert into public.usage_daily(user_id, day, kind, n) values (uid, current_date, k, 1)
    on conflict (user_id, day, kind) do update set n = public.usage_daily.n + 1 returning n into c;
  return c <= cap;
end $$;
revoke all on function public.bump_usage(uuid, text, int) from public, anon, authenticated;
grant execute on function public.bump_usage(uuid, text, int) to service_role;
delete from public.usage_daily where day < current_date - 30;
