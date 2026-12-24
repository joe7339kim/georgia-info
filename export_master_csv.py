import csv
import json
import os

BASE_DIR = r"C:\JOE\georgia-info"
SAMPLE_PATH = os.path.join(BASE_DIR, "sample_data.json")
CSV_PATH = os.path.join(BASE_DIR, "raw_data", "curated_korean_places.csv")

with open(SAMPLE_PATH, "r", encoding="utf-8") as f:
    data = json.load(f)

os.makedirs(os.path.dirname(CSV_PATH), exist_ok=True)

rows = []
for item in data:
    cat = item.get("category")
    # 학교(school)는 제외하고 식당(restaurant)과 병원(hospital)만 추출
    if cat not in ("restaurant", "hospital"):
        continue

    # 연방 CMS 종합병원 6곳은 원본 그대로 유지하기 위해 CSV 편집 대상에서 분리
    if item.get("score_or_grade") in ("CMS 종합병원", "종합병원") or "medical center" in item.get("en_name", "").lower():
        continue

    spec = ""
    if cat == "hospital":
        spec = item.get("hospital_metrics", {}).get("specialties", "")
    else:
        spec = item.get("dining_metrics", {}).get("history", "")

    tip = item.get("ai_summary", {}).get("tip", "")
    rows.append([
        item.get("id", ""),
        cat,
        item.get("city", ""),
        item.get("city_ko", ""),
        item.get("county", ""),
        item.get("ko_name", ""),
        item.get("en_name", ""),
        item.get("address", ""),
        item.get("score_or_grade", ""),
        spec,
        tip
    ])

with open(CSV_PATH, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["id", "category", "city", "city_ko", "county", "ko_name", "en_name", "address", "score_or_grade", "specialty_or_type", "tip"])
    writer.writerows(rows)

print(f"✅ 마스터 CSV 추출 완료: {CSV_PATH} (총 {len(rows)}건)")
