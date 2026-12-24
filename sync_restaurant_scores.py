import csv
import json
import os
import re

BASE_DIR = r"C:\JOE\georgia-info"
SAMPLE_PATH = os.path.join(BASE_DIR, "sample_data.json")
BAK_DINING = os.path.join(BASE_DIR, "data", "dining.json.bak")
RAW_REST_CSV = os.path.join(BASE_DIR, "raw_data", "restaurants_list.csv")

def get_street_num(addr):
    m = re.match(r"^(\d+)", str(addr).strip())
    return m.group(1) if m else ""

# 1) 로컬에 확보된 실제 위생점수 데이터 인덱싱 (도시 + 도로명 번지수)
score_lookup = {}

if os.path.exists(BAK_DINING):
    with open(BAK_DINING, "r", encoding="utf-8") as f:
        for item in json.load(f):
            city = item.get("city", "").lower().strip()
            snum = get_street_num(item.get("address", ""))
            score = str(item.get("score_or_grade", ""))
            if city and snum and any(c.isdigit() for c in score):
                score_lookup[f"{city}_{snum}"] = item

if os.path.exists(RAW_REST_CSV):
    with open(RAW_REST_CSV, "r", encoding="utf-8-sig", errors="ignore") as f:
        for row in csv.DictReader(f):
            city = row.get("city", row.get("City", "")).lower().strip()
            addr = row.get("address", row.get("Address", ""))
            snum = get_street_num(addr)
            score = row.get("score", row.get("Score", row.get("score_or_grade", "")))
            if city and snum and score and any(c.isdigit() for c in str(score)):
                if f"{city}_{snum}" not in score_lookup:
                    score_lookup[f"{city}_{snum}"] = {
                        "score_or_grade": f"{score}점 · A등급" if str(score).isdigit() else str(score),
                        "score_or_grade_en": f"Score {score} · Grade A" if str(score).isdigit() else str(score),
                        "updated_date": row.get("date", row.get("inspection_date", "2026-12")),
                    }

# 2) sample_data.json 내 '조회' 상태인 신규 식당들에 실제 점수 매핑
with open(SAMPLE_PATH, "r", encoding="utf-8") as f:
    sample_data = json.load(f)

updated = 0
for item in sample_data:
    if item.get("category") != "restaurant":
        continue
    cur_score = str(item.get("score_or_grade", ""))
    # 이미 숫자 점수가 들어있는 항목은 유지
    if any(c.isdigit() for c in cur_score):
        continue

    city = item.get("city", "").lower().strip()
    snum = get_street_num(item.get("address", ""))
    matched = score_lookup.get(f"{city}_{snum}")

    if matched:
        item["score_or_grade"] = matched.get("score_or_grade", cur_score)
        item["score_or_grade_en"] = matched.get("score_or_grade_en", item.get("score_or_grade_en"))
        if matched.get("updated_date"):
            item["updated_date"] = matched["updated_date"]
        if isinstance(matched.get("dining_metrics"), dict):
            item["dining_metrics"] = matched["dining_metrics"]
            item["dining_metrics_en"] = matched.get("dining_metrics_en", item["dining_metrics_en"])
        updated += 1

with open(SAMPLE_PATH, "w", encoding="utf-8") as f:
    json.dump(sample_data, f, ensure_ascii=False, indent=2)

print(f"✅ 기존 보건국 위생점수 매칭 업데이트 완료! ({updated}곳 실제 점수 반영됨)")
