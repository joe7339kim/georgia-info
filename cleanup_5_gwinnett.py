import csv
import json
import os
import shutil
from datetime import datetime
from sync_all_restaurants import apply_score_update, MASTER_CSV, OUT_REST_JSON

# 1) 폐업 삭제 대상
DELETE_NAMES = {"신촌 포차"}

# 2) 호수 이전 수정 대상
SUITE_FIX = {
    "맛나 분식 (둘루스)": "2570 Pleasant Hill Rd. #106 Duluth GA 30096"
}

# 3) 폐업 후 새 한인 식당으로 교체 + 공식 점수 즉시 반영 대상
REPLACEMENTS = {
    "오뚜기 분식": {
        "ko_name": "테이스트 오브 민",
        "en_name": "TASTE OF MIN",
        "search_keyword": "TASTE OF MIN",
        "specialty": "한식 · 분식",
        "score": 100,
        "grade": "A",
        "date": "2026-03-23",
        "raw": "TASTE OF MIN 3360 Satellite Blvd Suite B1 Duluth, GA 30096 Food 2025 | Follow-up March 23, 2026 | 100 A",
    },
    "옥 짜장": {
        "ko_name": "제이드 누들 하우스",
        "en_name": "JADE NOODLE HOUSE",
        "search_keyword": "JADE NOODLE HOUSE",
        "specialty": "중식 · 면요리",
        "score": 84,
        "grade": "B",
        "date": "2026-11-23",
        "raw": "JADE NOODLE HOUSE 2550 Pleasant Hill Rd Suite 408 Duluth, GA 30096 Food 2025 | Routine November 23, 2026 | 84 B",
    },
    "나루 일식": {
        "ko_name": "도시 스시",
        "en_name": "Doshi Sushi",
        "search_keyword": "Doshi Sushi",
        "specialty": "일식 · 스시",
        "score": 96,
        "grade": "A",
        "date": "2026-10-09",
        "raw": "Doshi Sushi 3473 Old Norcross Rd Suite 308 Duluth, GA 30096 Food 2025 | Routine October 9, 2026 | 96 A",
    },
}

def main():
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    shutil.copy2(MASTER_CSV, f"{MASTER_CSV}.bak_5clean_{ts}")
    shutil.copy2(OUT_REST_JSON, f"{OUT_REST_JSON}.bak_5clean_{ts}")

    # 1. master_restaurants.csv 정리
    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fieldnames = [fn for fn in reader.fieldnames if fn]
        m_rows = list(reader)

    new_m_rows = []
    for row in m_rows:
        row.pop(None, None)
        ko = row.get("ko_name", "").strip()
        if ko in DELETE_NAMES:
            print(f"🗑️ CSV 폐업 삭제: {ko}")
            continue
        if ko in SUITE_FIX:
            row["address"] = SUITE_FIX[ko]
            print(f"📍 CSV 호수 수정: {ko} -> {row['address']}")
        elif ko in REPLACEMENTS:
            rep = REPLACEMENTS[ko]
            row["ko_name"] = rep["ko_name"]
            row["en_name"] = rep["en_name"]
            row["search_keyword"] = rep["search_keyword"]
            row["specialty"] = rep["specialty"]
            print(f"🔄 CSV 상호 교체: {ko} -> {rep['ko_name']} ({rep['en_name']})")
        new_m_rows.append(row)

    with open(MASTER_CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(new_m_rows)

    # 2. data/restaurants.json 정리
    with open(OUT_REST_JSON, "r", encoding="utf-8") as f:
        restaurants = json.load(f)

    new_rest = []
    for item in restaurants:
        ko = item.get("ko_name", "").strip()
        if ko in DELETE_NAMES:
            print(f"🗑️ JSON 폐업 삭제: {ko}")
            continue
        if ko in SUITE_FIX:
            item["address"] = SUITE_FIX[ko]
            item["ai_summary"]["detailed_report"] = item["ai_summary"]["detailed_report"].replace("#107", "#106")
            item["ai_summary_en"]["detailed_report"] = item["ai_summary_en"]["detailed_report"].replace("#107", "#106")
        elif ko in REPLACEMENTS:
            rep = REPLACEMENTS[ko]
            item["ko_name"] = rep["ko_name"]
            item["en_name"] = rep["en_name"]
            item["search_keyword"] = rep["search_keyword"]
            item["dining_metrics"]["history"] = f"{rep['specialty']} · 귀넷 보건국 관할"
            item["dining_metrics_en"]["history"] = f"{rep['specialty']} · GNR Health"
            apply_score_update(item, rep["score"], rep["grade"], rep["date"], rep["raw"])
        new_rest.append(item)

    with open(OUT_REST_JSON, "w", encoding="utf-8") as f:
        json.dump(new_rest, f, ensure_ascii=False, indent=2)

    total_scored = sum(1 for r in new_rest if "/" in str(r.get("score_or_grade", "")))
    print(f"\n✅ 5곳 정리 완료! (전체 식당: {len(new_rest)}곳 / 점수 공개: {total_scored}곳)")

if __name__ == "__main__":
    main()
