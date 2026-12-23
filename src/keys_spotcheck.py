import json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
cover = json.load(open("question_bank/answer_keys/cover_series.json", encoding="utf-8"))
parsed_path = sys.argv[1]
series = sys.argv[2]
paper_file = sys.argv[3]
nums = [int(x) for x in sys.argv[4:]]
d = json.load(open(parsed_path, encoding="utf-8"))
recs = [json.loads(l) for l in open(paper_file, encoding="utf-8") if l.strip()]
by = {r["number"]: r for r in recs}
for n in nums:
    r = by.get(n)
    ans = d["series"][series]["answers"].get(str(n))
    stem = (r["stem"][:100].replace("\n"," ") if r else "MISSING")
    opt = r["options"].get(ans, "")[:60] if (r and ans) else ""
    print(n, "ans", ans, "| stem:", stem, "| opt:", opt)
