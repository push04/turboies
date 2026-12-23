-- 002: practice sessions, search, similar questions, per-user stats. Everything runs as the signed-in user (RLS applies).
alter table attempts add column if not exists session_id uuid;
alter table attempts add column if not exists changes smallint default 0;
alter table attempts add column if not exists flagged boolean default false;
create index if not exists attempts_user_time on attempts (user_id, created_at desc);
create index if not exists attempts_user_q on attempts (user_id, question_id);
create index if not exists questions_subject on questions (subject_id);
create index if not exists questions_stem_trgm on questions using gin (stem gin_trgm_ops);

create table if not exists sessions (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  mode text not null check (mode in ('practice','mock')),
  title text, config jsonb, summary jsonb,
  started_at timestamptz default now(), ended_at timestamptz
);
alter table sessions enable row level security;
drop policy if exists own_sessions on sessions;
create policy own_sessions on sessions for all to authenticated using (user_id = auth.uid()) with check (user_id = auth.uid());
create index if not exists sessions_user_time on sessions (user_id, started_at desc);

-- compact index of the whole bank, one round trip: [id, year, paper, number, subject, topic, type, has_image, unclear, has_answer, confidence]
create or replace function bank_index() returns jsonb language sql stable as $$
  select coalesce(jsonb_agg(jsonb_build_array(id, year, paper, number, coalesce(subject_id,''), coalesce(topic_id,''),
         coalesce(tags->>'question_type',''), crop_path is not null, unclear, answer is not null,
         coalesce((tags->>'classification_confidence')::real, 0)) order by year, paper, number), '[]'::jsonb) from questions
$$;

-- what the signed-in user has done: a = [qid, attempts, correct, last_correct, last_epoch, avg_ms], b = bookmarked, d = due now, cards = count
create or replace function my_state() returns jsonb language sql stable as $$
  select jsonb_build_object(
    'a', coalesce((select jsonb_agg(jsonb_build_array(question_id, n, c, lc, la, am)) from (
        select question_id, count(*) n, count(*) filter (where correct) c, (array_agg(correct order by created_at desc))[1] lc,
               extract(epoch from max(created_at))::bigint la, coalesce(avg(time_ms) filter (where time_ms > 0), 0)::int am
        from attempts where user_id = auth.uid() group by question_id) s), '[]'::jsonb),
    'b', coalesce((select jsonb_agg(distinct question_id) from bookmarks where user_id = auth.uid()), '[]'::jsonb),
    'd', coalesce((select jsonb_agg(question_id) from fsrs_cards where user_id = auth.uid() and due <= now()), '[]'::jsonb),
    'cards', (select count(*) from fsrs_cards where user_id = auth.uid()))
$$;

create or replace function topic_stats() returns table(subject_id text, topic_id text, n bigint, graded bigint, correct bigint, avg_ms int, last_at timestamptz)
language sql stable as $$
  select q.subject_id, q.topic_id, count(*), count(a.correct), count(*) filter (where a.correct), coalesce(avg(a.time_ms) filter (where a.time_ms > 0), 0)::int, max(a.created_at)
  from attempts a join questions q on q.id = a.question_id where a.user_id = auth.uid() group by q.subject_id, q.topic_id
$$;

-- full-text search; matches are wrapped in « » so the app can highlight without HTML
create or replace function search_questions(q text, lim int default 40)
returns table(id text, year int, paper int, number int, subject_id text, topic_id text, snippet text, rank real)
language sql stable as $$
  select s.id, s.year, s.paper, s.number, s.subject_id, s.topic_id,
         ts_headline('english', s.stem, websearch_to_tsquery('english', q), 'StartSel=«,StopSel=»,MaxFragments=1,MaxWords=30,MinWords=12'),
         ts_rank(s.fts, websearch_to_tsquery('english', q))
  from questions s where s.fts @@ websearch_to_tsquery('english', q)
  order by 8 desc, s.year desc limit least(greatest(lim, 1), 100)
$$;

-- similar questions: wording similarity (trigram) with a small bonus for the same topic
create or replace function similar_questions(qid text, lim int default 8)
returns table(id text, year int, paper int, number int, topic_id text, sim real)
language sql stable as $$
  select b.id, b.year, b.paper, b.number, b.topic_id,
         (similarity(a.stem, b.stem) + case when b.topic_id is not null and b.topic_id = a.topic_id then 0.05 else 0 end)::real
  from questions a join questions b on b.id <> a.id
  where a.id = qid and length(a.stem) > 25 and similarity(a.stem, b.stem) > 0.22
  order by 6 desc limit least(greatest(lim, 1), 30)
$$;
grant execute on function bank_index(), my_state(), topic_stats(), search_questions(text, int), similar_questions(text, int) to authenticated;
