import json

with open(r"C:\JOE\georgia-info\data\dining.json", "r", encoding="utf-8") as f:
    dining = json.load(f)

with open(r"C:\JOE\georgia-info\sample_data.json", "r", encoding="utf-8") as f:
    sample = json.load(f)

# dining.json의 데이터를 id 기준으로 매핑
dining_map = {item["id"]: item for item in dining}

updated_sample = []
seen_ids = set()

# 1) 기존 sample_data.json 내 식당 항목을 dining.json 최신본으로 교체
for item in sample:
    if item.get("category") == "dining":
        if item["id"] in dining_map and item["id"] not in seen_ids:
            updated_sample.append(dining_map[item["id"]])
            seen_ids.add(item["id"])
    else:
        updated_sample.append(item)

# 2) sample_data.json에 아직 없는 dining.json 신규 항목 추가
for d_item in dining:
    if d_item["id"] not in seen_ids:
        updated_sample.append(d_item)
        seen_ids.add(d_item["id"])

with open(r"C:\JOE\georgia-info\sample_data.json", "w", encoding="utf-8") as f:
    json.dump(updated_sample, f, ensure_ascii=False, indent=2)

print(f"✅ 동기화 완료! sample_data.json 총 {len(updated_sample)}건 (식당 {len(seen_ids)}곳 한국어 반영)")
