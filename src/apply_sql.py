"""Apply a SQL file to the Supabase database: python -I src/apply_sql.py db/002_practice.sql"""
import sys, psycopg
env = dict(l.strip().split('=', 1) for l in open('.env', encoding='utf-8') if '=' in l and not l.startswith('#'))
sql = open(sys.argv[1], encoding='utf-8').read()
with psycopg.connect(env['SUPABASE_DB_URL'], connect_timeout=20, autocommit=True) as c:
    c.execute(sql); print('applied', sys.argv[1])
    cur = c.cursor()
    cur.execute("select jsonb_array_length(bank_index())"); print('bank_index rows', cur.fetchone()[0])
    cur.execute("select count(*) from search_questions('carnot efficiency', 5)"); print('search rows', cur.fetchone()[0])
    cur.execute("select count(*) from similar_questions('ESE-2019-P2-Q015', 5)"); print('similar rows', cur.fetchone()[0])
    cur.execute("select count(*) from question_embeddings"); print('embeddings', cur.fetchone()[0])
