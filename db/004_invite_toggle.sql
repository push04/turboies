-- Admin can switch the college-only rule on or off (key: restrict_domain, default on).
insert into public.app_settings(key,value) values ('restrict_domain','true'::jsonb) on conflict (key) do nothing;
create or replace function public.gate_signup() returns trigger language plpgsql security definer set search_path = public as $$
declare e text := lower(coalesce(new.email, '')); is_open boolean; restrict boolean; doms jsonb; ex jsonb;
begin
  select coalesce((value #>> '{}')::boolean, true) into is_open from public.app_settings where key = 'signups_open';
  select coalesce((value #>> '{}')::boolean, true) into restrict from public.app_settings where key = 'restrict_domain';
  select value into doms from public.app_settings where key = 'allowed_domains';
  select value into ex from public.app_settings where key = 'allowed_emails';
  if ex is not null and ex ? e then return new; end if;
  if is_open is false then raise exception 'Sign-ups are closed right now.'; end if;
  if restrict is false then return new; end if;
  if doms is not null and exists (select 1 from jsonb_array_elements_text(doms) d where e like '%@' || lower(d)) then return new; end if;
  raise exception 'Invite only for GSV students.';
end $$;
