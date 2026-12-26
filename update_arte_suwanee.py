import csv
import json
import re
from sync_all_restaurants import (
    load_or_sync_restaurants,
    extract_num,
    apply_score_update,
    MASTER_CSV,
    OUT_REST_JSON,
)

def norm_en(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())

def main():
    with open(OUT_REST_JSON, "r", encoding="utf-8") as f:
        old_json = json.load(f)

    score_preserve = {}
    for item in old_json:
        if "/" in str(item.get("score_or_grade", "")):
            num = extract_num(item.get("address", ""))
            ko = item.get("ko_name", "").strip()
            en5 = norm_en(item.get("en_name", ""))[:5]
            if ko and num:
                score_preserve[(ko, num)] = item
            if en5 and num:
                score_preserve[(en5, num)] = item

    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fieldnames = [fn for fn in reader.fieldnames if fn]
        rows = list(reader)

    for r in rows:
        r.pop(None, None)
        if r.get("ko_name", "").strip() in ("아르테 3", "아르테"):
            r["ko_name"] = "아르테"
            r["en_name"] = "Arte"
            r["search_keyword"] = "ARTE"
            r["city"] = "Suwanee"
            r["county"] = "Gwinnett"
            r["address"] = "1291 Old Peachtree Rd NW Suite 210, Suwanee, GA 30024"
            r["phone"] = "(770) 623-5200"
            print("🔄 CSV 더블체크 반영 완료: 아르테 (Suwanee / (770) 623-5200)")

    with open(MASTER_CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

    restaurants = load_or_sync_restaurants()
    for item in restaurants:
        if item["ko_name"].strip() == "아르테":
            apply_score_update(
                item,
                81,
                "B",
                "2026-12-18",
                "ARTE | 1291 Old Peachtree Rd NW Suite 210 Suwanee, GA 30024 | December 18, 2026 | 81 B",
            )
            continue

        if "/" not in str(item.get("score_or_grade", "")):
            num = extract_num(item.get("address", ""))
            ko = item.get("ko_name", "").strip()
            en5 = norm_en(item.get("en_name", ""))[:5]
            matched = score_preserve.get((ko, num)) or score_preserve.get((en5, num))
            if matched:
                for k in (
                    "score_or_grade",
                    "score_or_grade_en",
                    "status_color",
                    "updated_date",
                    "raw_details",
                    "dining_metrics",
                    "dining_metrics_en",
                ):
                    if k in matched:
                        item[k] = matched[k]

    with open(OUT_REST_JSON, "w", encoding="utf-8") as f:
        json.dump(restaurants, f, ensure_ascii=False, indent=2)

    scored = sum(1 for x in restaurants if "/" in str(x.get("score_or_grade", "")))
    print(f"✅ 최종 동기화 완료! (전체 식당: {len(restaurants)}곳 / 공식 위생점수 확보: {scored}곳)")

if __name__ == "__main__":
    main()
