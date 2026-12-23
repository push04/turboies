"""Download a URL into question_bank/answer_keys/raw/<year>/ with a .url.txt sidecar."""
import re
import sys
from pathlib import Path
import requests

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
url, year, fname = sys.argv[1], sys.argv[2], sys.argv[3]
out = Path("question_bank/answer_keys/raw") / year / fname
out.parent.mkdir(parents=True, exist_ok=True)
r = requests.get(url, timeout=60)
r.raise_for_status()
out.write_bytes(r.content)
(out.with_suffix(out.suffix + ".url.txt")).write_text(url + "\n", encoding="utf-8")
print("saved", out, len(r.content), "bytes", r.headers.get("content-type"))
