create table if not exists public.welcome_sent (user_id uuid primary key references auth.users(id) on delete cascade, sent_at timestamptz not null default now());
alter table public.welcome_sent enable row level security;
