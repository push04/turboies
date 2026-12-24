-- Hardening after the security review.
-- 1. Students may read only the public settings, not the allowed-email list.
drop policy if exists read_settings on public.app_settings;
create policy read_settings on public.app_settings for select to authenticated using (key in ('features','announcement','signups_open'));
-- 2. Feedback and reports always start as new/open and carry the real sign-in email.
drop policy if exists fb_insert on public.feedback;
create policy fb_insert on public.feedback for insert to authenticated with check (user_id = auth.uid() and status = 'new' and (email is null or lower(email) = lower(coalesce(auth.jwt() ->> 'email', ''))));
drop policy if exists own_reports_insert on public.question_reports;
create policy own_reports_insert on public.question_reports for insert to authenticated with check (user_id = auth.uid() and status = 'open');
-- 3. The sign-up gate is a trigger function, nobody should call it directly.
revoke execute on function public.gate_signup() from public, anon, authenticated;
