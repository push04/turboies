"""Robust question-start detection for noisy scans (idempotent). Usage: python patch_margin.py <path>
A garbled/missed number used to stall the chain (window next..next+3) and merge the rest of the paper into one
question. Now: a number up to +40 ahead is accepted when it sits on the column's number margin (hanging indent).
Also tolerates mangled option labels such as '(a/', '[a]', 'aJ', '(dj'."""
import sys
p = sys.argv[1]; s = open(p, encoding="utf-8").read()
if "_margins" in s: print("already patched"); sys.exit()
def rep(a, b):
    global s
    assert s.count(a) == 1, a[:60]; s = s.replace(a, b)
rep('OPT_RE = re.compile(r"^\\s*[\\(\\[]?\\s*([a-dA-D])\\s*[\\)\\]\\.]\\s*(.*)$")',
    'OPT_RE = re.compile(r"^\\s*[\\(\\[\\{]?\\s*([a-dA-D])\\s*[\\)\\]\\}\\.Jj/\\\\|]\\s*(.*)$")')
rep("    ys = [b[\"y0\"] - a[\"y0\"] for a, b in zip(lines, lines[1:]) if 20 < b[\"y0\"] - a[\"y0\"] < 150]\n",
'''    def _margins(ls):
        import collections
        by = collections.defaultdict(collections.Counter)
        for l in ls:
            mm = QID_RE.match(l["text"])
            if mm and "col" in l and 1 <= int(mm.group(1)) <= 200:
                by[l["col"]][round(l["x0"] / 30)] += 1
        return {c: [b * 30 for b, n in cnt.items() if n >= 2 and n >= max(cnt.values()) * 0.5] for c, cnt in by.items()}
    margins = _margins(lines)

    def aligned(l):
        return "col" in l and any(abs(l["x0"] - mx) <= 50 for mx in margins.get(l["col"], []))

    ys = [b["y0"] - a["y0"] for a, b in zip(lines, lines[1:]) if 20 < b["y0"] - a["y0"] < 150]
''')
rep("        is_start = bool(m and int(m.group(1)) >= next_num and int(m.group(1)) <= next_num + 3)\n",
    "        is_start = bool(m and int(m.group(1)) >= next_num and (int(m.group(1)) <= next_num + 3 or\n"
    "                                                              (int(m.group(1)) <= next_num + 40 and aligned(ln))))\n")
open(p, "w", encoding="utf-8").write(s); print("patched", p)
