import json, os

bak_path = r"C:\JOE\georgia-info\data\dining.json.bak"
cur_path = r"C:\JOE\georgia-info\data\dining.json"

with open(bak_path, "r", encoding="utf-8") as f:
    bak_list = json.load(f)
with open(cur_path, "r", encoding="utf-8") as f:
    cur_list = json.load(f)

cur_ids = {x["id"] for x in cur_list}
dropped = [x for x in bak_list if x["id"] not in cur_ids]

print(f"📌 백업 원본 {len(bak_list)}곳 중 제외된 {len(dropped)}곳 전체 목록:")
for i, d in enumerate(dropped, 1):
    print(f"{i:3d}. [{d.get('city')}] {d.get('en_name')} (점수: {d.get('score_or_grade')})")
