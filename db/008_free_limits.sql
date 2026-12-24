-- Free plan limits, enforced in the database. Plus is unlimited.
create or replace function public.is_plus(uid uuid) returns boolean language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.subscriptions s where s.user_id = uid and s.plan = 'plus'
    and ((s.source = 'grant' and s.status = 'active' and s.current_period_end is null) or (s.current_period_end is not null and s.current_period_end + interval '1 day' > now() and s.status <> 'expired')))
$$;
revoke all on function public.is_plus(uuid) from public, anon;
grant execute on function public.is_plus(uuid) to authenticated, service_role;

-- 80 answered questions a day on Free (mock-test answers are not counted here)
create or replace function public.limit_attempts() returns trigger language plpgsql security definer set search_path = public as $$
declare n int;
begin
  if public.is_plus(new.user_id) then return new; end if;
  if new.mode = 'mock' then return new; end if;
  select count(*) into n from public.attempts a where a.user_id = new.user_id and a.mode <> 'mock' and a.created_at >= date_trunc('day', now() at time zone 'Asia/Kolkata') at time zone 'Asia/Kolkata';
  if n >= 80 then raise exception 'FREE_LIMIT: You have used the 80 free questions for today. Plus is unlimited, or come back tomorrow.' using errcode = 'P0001'; end if;
  return new;
end $$;
drop trigger if exists limit_attempts on public.attempts;
create trigger limit_attempts before insert on public.attempts for each row execute function public.limit_attempts();

-- 3 mock tests a week on Free. Checked when a test is about to start (a test is saved only when submitted).
drop trigger if exists limit_mocks on public.sessions; drop function if exists public.limit_mocks();
create or replace function public.can_start_mock() returns jsonb language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); n int;
begin
  if uid is null then return jsonb_build_object('ok', false, 'used', 0); end if;
  if public.is_plus(uid) then return jsonb_build_object('ok', true, 'used', 0, 'limit', null); end if;
  select count(*) into n from public.sessions s where s.user_id = uid and s.mode = 'mock' and s.started_at > now() - interval '7 days';
  return jsonb_build_object('ok', n < 3, 'used', n, 'limit', 3);
end $$;
grant execute on function public.can_start_mock() to authenticated;

-- 100 searches a day on Free
create or replace function public.search_questions(q text, lim integer default 40)
returns table(id text, year integer, paper integer, number integer, subject_id text, topic_id text, snippet text, rank real)
language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); c int;
begin
  if uid is null then raise exception 'not signed in'; end if;
  if not public.is_plus(uid) then
    insert into public.usage_daily(user_id, day, kind, n) values (uid, current_date, 'search', 1) on conflict (user_id, day, kind) do update set n = public.usage_daily.n + 1 returning n into c;
    if c > 100 then raise exception 'FREE_LIMIT: You have used the 100 free searches for today. Plus is unlimited.' using errcode = 'P0001'; end if;
  end if;
  return query
  select s.id, s.year, s.paper, s.number, s.subject_id, s.topic_id,
         ts_headline('english', s.stem, websearch_to_tsquery('english', q), 'StartSel=«,StopSel=»,MaxFragments=1,MaxWords=30,MinWords=12'),
         ts_rank(s.fts, websearch_to_tsquery('english', q))
  from public.questions s where s.fts @@ websearch_to_tsquery('english', q)
  order by 8 desc, s.year desc limit least(greatest(lim, 1), 100);
end $$;
