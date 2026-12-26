import csv
import json
from sync_all_restaurants import (
    load_or_sync_restaurants,
    extract_num,
    MASTER_CSV,
    OUT_REST_JSON,
)

def main():
    # 1. 기존 JSON 위생점수(140곳) 보존 맵 생성
    with open(OUT_REST_JSON, "r", encoding="utf-8") as f:
        old_json = json.load(f)

    score_map = {}
    for item in old_json:
        if "/" in str(item.get("score_or_grade", "")):
            num = extract_num(item.get("address", ""))
            kw = item.get("search_keyword", "").strip().lower()
            if num and kw:
                score_map[(num, kw)] = item

    # 2. 마스터 CSV 로드 및 중복 정리
    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fieldnames = [fn for fn in reader.fieldnames if fn]
        rows = list(reader)

    cleaned = []
    removed = 0
    for r in rows:
        r.pop(None, None)
        ko = r.get("ko_name", "").strip()
        addr = r.get("address", "")

        # 뒤쪽 중복 행('스시 유카') 제거
        if ko == "스시 유카" and "1197" in addr:
            removed += 1
            print(f"🗑️ 중복 행 제거: {ko} ({addr})")
            continue

        # 앞쪽 기존 행('유카 스시 & 포')의 상호명을 '스시 유카'로 업데이트 (검색 키워드 'Yuka' 보존)
        if ko == "유카 스시 & 포" and "1197" in addr:
            r["ko_name"] = "스시 유카"
            r["en_name"] = "Sushi Yuka: Roll & Pho"
            print("🔄 기존 행 상호 업데이트: 유카 스시 & 포 -> 스시 유카 (Sushi Yuka: Roll & Pho)")

        cleaned.append(r)

    with open(MASTER_CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(cleaned)

    # 3. JSON 1:1 동기화 및 기존 140곳 위생점수 복원
    restaurants = load_or_sync_restaurants()
    for item in restaurants:
        num = extract_num(item.get("address", ""))
        kw = item.get("search_keyword", "").strip().lower()
        if (num, kw) in score_map:
            src = score_map[(num, kw)]
            for k in (
                "score_or_grade",
                "score_or_grade_en",
                "status_color",
                "updated_date",
                "raw_details",
                "dining_metrics",
                "dining_metrics_en",
                "ai_summary",
                "ai_summary_en",
            ):
                if k in src:
                    item[k] = src[k]

    with open(OUT_REST_JSON, "w", encoding="utf-8") as f:
        json.dump(restaurants, f, ensure_ascii=False, indent=2)

    scored = sum(1 for x in restaurants if "/" in str(x.get("score_or_grade", "")))
    print(f"\n🎉 병합 완료! (중복 제거: {removed}건 / 최종 식당: {len(restaurants)}곳 / 공식 위생점수 확보: {scored}곳)")

if __name__ == "__main__":
    main()
