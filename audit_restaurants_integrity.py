import csv
import json
import os
import re

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MASTER_CSV = os.path.join(BASE_DIR, "raw_data", "master_restaurants.csv")
REST_JSON = os.path.join(BASE_DIR, "data", "restaurants.json")

REQUIRED_FIELDS = [
    "id", "category", "city", "city_ko", "county",
    "en_name", "ko_name", "address", "score_or_grade",
    "status_color", "updated_date"
]

def main():
    with open(REST_JSON, "r", encoding="utf-8") as f:
        items = json.load(f)
    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        csv_rows = list(csv.DictReader(f))

    ids = [x.get("id") for x in items]
    dup_ids = len(ids) - len(set(ids))
    missing_fields = []
    bad_dates = []
    scored_list = []

    for idx, x in enumerate(items):
        for rf in REQUIRED_FIELDS:
            if not str(x.get(rf, "")).strip():
                missing_fields.append((x.get("ko_name"), rf))
        dt = str(x.get("updated_date", ""))
        if not re.match(r"^\d{4}-\d{2}(-\d{2})?$", dt):
            bad_dates.append((x.get("ko_name"), dt))
        if "/" in str(x.get("score_or_grade", "")):
            scored_list.append(x)

    grade_a = sum(1 for x in scored_list if "/ A" in x["score_or_grade"])
    grade_b = sum(1 for x in scored_list if "/ B" in x["score_or_grade"])
    grade_c_u = len(scored_list) - grade_a - grade_b

    print("==========================================")
    print("📊 식당 데이터(data/restaurants.json) 최종 무결성 감사")
    print("==========================================")
    print(f"• 총 식당 수: {len(items)}곳 (마스터 CSV 행 수: {len(csv_rows)}행)")
    print(f"• 중복 ID 건수: {dup_ids}건")
    print(f"• 필수 필드 누락 건수: {len(missing_fields)}건")
    print(f"• 날짜 포맷 오류 건수: {len(bad_dates)}건")
    print(f"• 공식 위생점수 확보: {len(scored_list)}곳 (A등급: {grade_a}곳 / B등급: {grade_b}곳 / C·U등급: {grade_c_u}곳)")
    print("==========================================")

if __name__ == "__main__":
    main()
