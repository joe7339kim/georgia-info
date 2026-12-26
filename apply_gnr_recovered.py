import csv
import json
import os
import shutil
from datetime import datetime
from sync_all_restaurants import apply_score_update, MASTER_CSV, OUT_REST_JSON

# address_candidates_report.csv에서 100% 검증된 8개 업소 매핑 데이터
RECOVERED_GNR = {
    "Mama's Pho": {
        "en_name": "MAMAS PHO",
        "search_keyword": "MAMAS PHO",
        "score": 84,
        "grade": "B",
        "date": "2026-10-16",
        "raw": "MAMAS PHO 1950 Buford Mill Dr Suite B Buford, GA 30519 Food 2025 | Routine October 16, 2026 | 84 B",
    },
    "Dai- Saki 스시": {
        "en_name": "DAI SAKI SUSHI",
        "search_keyword": "DAI SAKI SUSHI",
        "score": 94,
        "grade": "A",
        "date": "2026-10-28",
        "raw": "DAI SAKI SUSHI 2725 Hamilton Mill Rd Suite B2200 Buford, GA 30519 Food 2025 | Routine October 28, 2026 | 94 A",
    },
    "슈퍼 그랜드 부페": {
        "en_name": "SUPER HIBACHI BUFFET",
        "search_keyword": "SUPER HIBACHI BUFFET",
        "score": 81,
        "grade": "B",
        "date": "2026-07-27",
        "raw": "SUPER HIBACHI BUFFET 1630 Pleasant Hill Rd Suite 300 Duluth, GA 30096 Food 2025 | Routine July 27, 2026 | 81 B",
    },
    "I Hop": {
        "en_name": "IHOP",
        "search_keyword": "IHOP",
        "score": 90,
        "grade": "A",
        "date": "2026-10-28",
        "raw": "IHOP 2178 Pleasant Hill Rd Duluth, GA 30096 MOST RECENT INSPECTION Food 2025 | Routine October 28, 2026 | 90 A",
    },
    "싱싱한 회 센타(To Go 전문)": {
        "en_name": "SING SING SUSHI",
        "search_keyword": "SING SING SUSHI",
        "score": 100,
        "grade": "A",
        "date": "2026-11-09",
        "raw": "SING SING SUSHI 2476 Pleasant Hill Rd Suite 103 Duluth, GA 30096 MOST RECENT INSPECTION Food 2025 | Routine November 9, 2026 | 100 A",
    },
    "두부공방 둘루스": {
        "en_name": "DUBU GONG BANG",
        "search_keyword": "DUBU GONG BANG",
        "score": 91,
        "grade": "A",
        "date": "2026-12-11",
        "raw": "DUBU GONG BANG 2180 Pleasant Hill Rd Unit D Duluth, GA 30096 Food 2025 | Follow-up December 11, 2026 | 91 A",
    },
    "무봉리 순대국(둘루스)": {
        "en_name": "MOOBONGRI",
        "search_keyword": "MOOBONGRI",
        "score": 81,
        "grade": "B",
        "date": "2026-12-10",
        "raw": "MOOBONGRI 2550 Pleasant Hill Rd Suite 111 Duluth, GA 30096 Food 2025 | Required Additional Routine December 10, 2026 | 81 B",
    },
    "이엠밥 (둘루스)": {
        "en_name": "E.M. BOP",
        "search_keyword": "E.M. BOP",
        "score": 88,
        "grade": "B",
        "date": "2026-09-30",
        "raw": "E.M. BOP 2442 Pleasant Hill Rd Suite 2 Duluth, GA 30096 Food 2025 | Routine September 30, 2026 | 88 B",
    },
}

def main():
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    shutil.copy2(MASTER_CSV, f"{MASTER_CSV}.bak_rec_{ts}")
    shutil.copy2(OUT_REST_JSON, f"{OUT_REST_JSON}.bak_rec_{ts}")
    print("📦 master_restaurants.csv 및 restaurants.json 백업 완료")

    # 1. master_restaurants.csv 업데이트
    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fieldnames = [fn for fn in reader.fieldnames if fn]
        m_rows = list(reader)

    csv_updated = 0
    for row in m_rows:
        row.pop(None, None)
        ko = row.get("ko_name", "").strip()
        if ko in RECOVERED_GNR:
            info = RECOVERED_GNR[ko]
            row["en_name"] = info["en_name"]
            row["search_keyword"] = info["search_keyword"]
            csv_updated += 1

    with open(MASTER_CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(m_rows)

    # 2. data/restaurants.json 업데이트
    with open(OUT_REST_JSON, "r", encoding="utf-8") as f:
        restaurants = json.load(f)

    json_updated = 0
    for item in restaurants:
        ko = item.get("ko_name", "").strip()
        if ko in RECOVERED_GNR:
            info = RECOVERED_GNR[ko]
            item["en_name"] = info["en_name"]
            item["search_keyword"] = info["search_keyword"]
            apply_score_update(item, info["score"], info["grade"], info["date"], info["raw"])
            json_updated += 1
            print(f"✅ 반영 완료: {ko} -> {info['en_name']} ({info['score']} / {info['grade']})")

    with open(OUT_REST_JSON, "w", encoding="utf-8") as f:
        json.dump(restaurants, f, ensure_ascii=False, indent=2)

    total_scored = sum(1 for r in restaurants if "/" in str(r.get("score_or_grade", "")))
    print(f"\n🎉 로컬 반영 완료! (CSV {csv_updated}건 / JSON {json_updated}건 업데이트 -> 전체 점수 공개 식당: {total_scored}곳)")

if __name__ == "__main__":
    main()
