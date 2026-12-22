"""Render question_bank/syllabus.json as a readable tree for approval."""
import json
from pathlib import Path

QB = Path("question_bank")
data = json.loads((QB / "syllabus.json").read_text(encoding="utf-8"))
lines = [
    "# Syllabus tree (from official UPSC ESE 2027 notification)",
    "",
    f"Source: {data['meta']['source_url']}",
    f"Pages: {data['meta']['pages']}",
    "",
    "All subject and topic names are transcribed from the official notification. "
    "Subtopics with `source: added` are analytical tags, not additional official syllabus text.",
    "",
]

def walk_node(node, depth):
    indent = "  " * depth
    label = f"{node['id']} — {node['name']}"
    if "source" in node:
        label += f" [{node['source']}]"
    lines.append(f"{indent}- {label}")
    for key in ("topics", "subtopics"):
        for child in node.get(key, []):
            walk_node(child, depth + 1)

for paper in data["papers"]:
    walk_node(paper, 0)
    lines.append("")

for sp in data.get("special", []):
    walk_node(sp, 0)
    lines.append("")

(QB / "syllabus_tree.md").write_text("\n".join(lines), encoding="utf-8")

# Compact outline for chat: paper > subjects > topics, with added-subtopic counts.
print("PAPER / SUBJECT / TOPIC COUNT / ADDED-SUBTOPIC COUNT")
for paper in data["papers"]:
    print(f"{paper['id']} {paper['name']}")
    for s in paper["subjects"]:
        topics = len(s["topics"])
        added = sum(1 for t in s["topics"] for st in t["subtopics"] if st["source"] == "added")
        total = sum(len(t["subtopics"]) for t in s["topics"])
        print(f"  {s['id']} {s['name']} — {topics} topics, {total} leaves ({added} added)")
        for t in s["topics"]:
            ta = sum(1 for st in t["subtopics"] if st["source"] == "added")
            print(f"    {t['id']} {t['name']}" + (f" [+{ta} added]" if ta else ""))
print("Full tree with every subtopic: question_bank/syllabus_tree.md")
