from docx import Document
from pathlib import Path
import json, re

ROOT = Path(__file__).resolve().parents[1]
SOURCES = [("p2", "二年級", "sources/小二上學期教學進度.docx"), ("p6", "六年級", "sources/小六上學期教學進度.docx")]
FIELDS = ["date", "week", "strand", "unit", "learningUnit", "lesson", "objectives", "resources", "periods", "content", "worksheets", "notes"]

def clean(s):
    s = s.replace("\u00a0", " ").replace("\r", "\n")
    return "\n".join(re.sub(r"[ \t]+", " ", line).strip() for line in s.splitlines()).strip()

def date_label(raw):
    parts = re.findall(r"\d{1,2}/\d{1,2}", raw)
    return " — ".join(parts[:2]) if len(parts) >= 2 else clean(raw)

out = {"title": "2026–27 數學科上學期教學進度", "school": "郭怡雅神父紀念學校", "grades": []}
for code, name, rel in SOURCES:
    doc = Document(ROOT / rel)
    grade = {"id": code, "name": name, "source": Path(rel).name, "rows": [], "references": []}
    seen = {}
    for ti, table in enumerate(doc.tables[:2]):
        for ri, row in enumerate(table.rows[1:], 2):
            vals = [clean(c.text) for c in row.cells]
            item = dict(zip(FIELDS, vals))
            item["id"] = f"{code}-t{ti+1}-r{ri}"
            item["sourceLocation"] = f"表{ti+1}／第{ri}列"
            item["dateLabel"] = date_label(item["date"])
            item["kind"] = "lesson" if item["lesson"] else "note"
            key = tuple(vals)
            if key in seen:
                seen[key]["duplicates"].append(item["sourceLocation"])
                continue
            item["duplicates"] = []
            seen[key] = item
            grade["rows"].append(item)
    reference_names = ["國安教育二十範疇", "智慧表現指標", "堅毅表現指標", "喜樂表現指標", "仁愛表現指標"] if code == "p2" else ["仁愛表現指標", "喜樂表現指標", "堅毅表現指標", "智慧表現指標"]
    for ti, table in enumerate(doc.tables[2:], 3):
        reference = {"title": reference_names[ti-3], "sourceLocation": f"表{ti}", "items": []}
        for row in table.rows:
            reference["items"].append([clean(c.text) for c in row.cells])
        grade["references"].append(reference)
    out["grades"].append(grade)
(ROOT / "data.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
for g in out["grades"]:
    print(g["name"], len(g["rows"]), "課次", sum(x["kind"] == "lesson" for x in g["rows"]), "補充列", sum(x["kind"] == "note" for x in g["rows"]), "重複列", sum(len(x["duplicates"]) for x in g["rows"]))
