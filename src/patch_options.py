"""Recover unlabelled / mangled option lines (idempotent): usage python patch_options.py <path>"""
import sys
p = sys.argv[1]; s = open(p, encoding="utf-8").read()
if "_recover_options" in s: print("already patched"); sys.exit()
a = '        stem = " ".join(cur["stem"]).strip()\n        opts = {k: " ".join(v).strip() for k, v in cur["opts"].items() if " ".join(v).strip()}\n'
assert s.count(a) == 1
b = '''        _recover_options(cur)
''' + a
s = s.replace(a, b)
helper = '''def _recover_options(cur):
    """Options often lose their (a)(b)(c)(d) labels. If the last labelled option swallowed exactly the
    lines of the missing options, split it one line each; if there are no labels at all and the last four
    lines are short numeric values, treat them as A-D."""
    opts = cur["opts"]
    if 0 < len(opts) < 4:
        last = max(opts)
        idx = "ABCD".index(last) if last in "ABCD" else -1
        missing = [c for c in "ABCD"[idx + 1:] if c not in opts]
        if idx >= 0 and missing and "ABCD"[:idx + 1] == "".join(sorted(opts)) and len(opts[last]) == 1 + len(missing):
            lines = opts[last]
            opts[last] = [lines[0]]
            for c, ln in zip(missing, lines[1:]):
                opts[c] = [ln]
    elif not opts and len(cur["stem"]) >= 5:
        tail = cur["stem"][-4:]
        if all(len(t) <= 30 and any(ch.isdigit() for ch in t) for t in tail):
            cur["stem"] = cur["stem"][:-4]
            opts.update({c: [t] for c, t in zip("ABCD", tail)})


def reconstruct('''
assert s.count("def reconstruct(") == 1
s = s.replace("def reconstruct(", helper, 1)
open(p, "w", encoding="utf-8").write(s); print("patched", p)
