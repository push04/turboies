-- ESE 2028 practice app: Supabase / Postgres schema (draft v1, 2026-12-22). Private single-user app.
-- Rules: RLS on EVERY table; question images live in a PRIVATE storage bucket (signed URLs); the service_role key is
-- never shipped to the browser; the Gemini/Claude keys are server-side env vars only.
create extension if not exists vector;
create extension if not exists pg_trgm;

-- ---------- reference data (read-only for the app) ----------
create table syllabus_nodes (
  id text primary key,                       -- P1-S01 / P1-S01-T02 / P1-S01-T02-ST03 / OO-S01-T01-ST01
  level text not null check (level in ('paper','subject','topic','subtopic')),
  parent_id text references syllabus_nodes(id),
  name text not null,
  paper text,
  sort int default 0
);
create table questions (
  id text primary key,                       -- ESE-2019-P2-Q015
  year int not null, paper int not null check (paper in (1,2)), number int not null,
  stem text not null default '', options jsonb not null default '{}',
  crop_path text,                            -- storage path of the whole-question image (ground truth incl. figures)
  figure_paths text[] default '{}',
  source_page int,
  extraction_method text, extraction_confidence real,
  unclear boolean default false, options_inferred boolean default false,
  answer text check (answer in ('A','B','C','D')), answer_source text, answer_verified boolean default false,
  subject_id text references syllabus_nodes(id), topic_id text references syllabus_nodes(id), subtopic_id text references syllabus_nodes(id),
  tags jsonb, review_status text default 'new' check (review_status in ('new','needs_review','reviewed')),
  fts tsvector generated always as (to_tsvector('english', coalesce(stem,'') || ' ' || coalesce(options::text,''))) stored,
  unique (year, paper, number)
);
create index questions_fts on questions using gin (fts);
create index questions_topic on questions (topic_id);
create index questions_year on questions (year, paper);
create table question_embeddings (          -- dimension fixed when the embedding model is chosen (768 assumed)
  question_id text primary key references questions(id) on delete cascade,
  model text not null, embedding vector(768) not null
);
create index on question_embeddings using hnsw (embedding vector_cosine_ops);

-- ---------- per-user data ----------
create table attempts (
  id bigint generated always as identity primary key,
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  question_id text not null references questions(id),
  chosen text check (chosen in ('A','B','C','D')), correct boolean,
  time_ms int, confidence smallint check (confidence between 1 and 3),
  mode text default 'practice', created_at timestamptz default now()
);
create table fsrs_cards (                    -- spaced repetition state (FSRS)
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  question_id text not null references questions(id),
  due timestamptz not null default now(), stability real, difficulty real, state smallint default 0,
  reps int default 0, lapses int default 0, last_review timestamptz,
  primary key (user_id, question_id)
);
create table notes (
  id bigint generated always as identity primary key,
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  question_id text references questions(id), topic_id text references syllabus_nodes(id),
  body text not null, created_at timestamptz default now()
);
create table bookmarks (
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  question_id text not null references questions(id), flag text default 'star', primary key (user_id, question_id, flag)
);
create table ai_explanations (               -- cache of generated explanations (server writes via service role)
  question_id text primary key references questions(id) on delete cascade,
  model text, body text, numeric_check jsonb, created_at timestamptz default now()
);

-- ---------- row level security ----------
alter table syllabus_nodes enable row level security;  alter table questions enable row level security;
alter table question_embeddings enable row level security; alter table ai_explanations enable row level security;
alter table attempts enable row level security; alter table fsrs_cards enable row level security;
alter table notes enable row level security; alter table bookmarks enable row level security;
create policy read_ref on syllabus_nodes for select to authenticated using (true);
create policy read_q on questions for select to authenticated using (true);
create policy read_ai on ai_explanations for select to authenticated using (true);
create policy own_attempts on attempts for all to authenticated using (user_id = auth.uid()) with check (user_id = auth.uid());
create policy own_cards on fsrs_cards for all to authenticated using (user_id = auth.uid()) with check (user_id = auth.uid());
create policy own_notes on notes for all to authenticated using (user_id = auth.uid()) with check (user_id = auth.uid());
create policy own_bookmarks on bookmarks for all to authenticated using (user_id = auth.uid()) with check (user_id = auth.uid());
-- embeddings: no policy => only the service role (server) can read/write; search runs in a server function.
-- Storage: create PRIVATE bucket 'question-images'; no public policy; app requests signed URLs server-side.

-- ---------- issue reports (figure mismatch, missing diagram, wrong text ...) ----------
create table question_reports (
  id bigint generated always as identity primary key,
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  question_id text not null references questions(id) on delete cascade,
  kind text not null check (kind in ('figure_mismatch','diagram_missing','diagram_unclear','stem_wrong','option_wrong','options_missing','answer_wrong','duplicate','wrong_topic','crop_cut_off','other')),
  note text, status text not null default 'open' check (status in ('open','fixed','wontfix')),
  fix_note text, created_at timestamptz default now(), resolved_at timestamptz
);
create index question_reports_open on question_reports (status, kind);
alter table question_reports enable row level security;
create policy own_reports_select on question_reports for select to authenticated using (user_id = auth.uid());
create policy own_reports_insert on question_reports for insert to authenticated with check (user_id = auth.uid());
-- fixing/closing reports is done server-side with the service role (src/fetch_reports.py).
