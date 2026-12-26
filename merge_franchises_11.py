import csv
import json
import re
from sync_all_restaurants import (
    load_or_sync_restaurants,
    extract_num,
    MASTER_CSV,
    OUT_REST_JSON,
)

FRANCHISE_11 = [
    {"ko_name": "헨젤과 그레텔 (스와니 아씨몰)", "en_name": "Hansel & Gretel Bakery Cafe", "search_keyword": "Hansel", "city": "Suwanee", "county": "Gwinnett", "address": "1291 Old Peachtree Rd, Suwanee, GA 30024", "phone": "(770) 667-7884", "specialty": "카페 · 베이커리 · 떡집"},
    {"ko_name": "헨젤과 그레텔 (존스크릭 H마트)", "en_name": "Hansel & Gretel Bakery Cafe", "search_keyword": "Hansel", "city": "Johns Creek", "county": "Fulton", "address": "10820 Abbotts Bridge Rd, Johns Creek, GA 30097", "phone": "(770) 497-9000", "specialty": "카페 · 베이커리 · 떡집"},
    {"ko_name": "헨젤과 그레텔 (둘루스 피치트리)", "en_name": "Hansel & Gretel Bakery Cafe", "search_keyword": "Hansel", "city": "Duluth", "county": "Gwinnett", "address": "3585 Peachtree Industrial Blvd, Duluth, GA 30096", "phone": "(678) 957-3003", "specialty": "카페 · 베이커리 · 떡집"},
    {"ko_name": "헨젤과 그레텔 (조지아텍)", "en_name": "Hansel and Gretel", "search_keyword": "Hansel", "city": "Atlanta", "county": "Fulton", "address": "130 Luckie St NW, Atlanta, GA 30303", "phone": "(404) 797-7422", "specialty": "카페 · 베이커리 · 떡집"},
    {"ko_name": "뚜레쥬르 (뷰포드점)", "en_name": "Tous Les Jours", "search_keyword": "Tous Les Jours", "city": "Buford", "county": "Gwinnett", "address": "2725 Hamilton Mill Rd, Buford, GA 30519", "phone": "(470) 915-5573", "specialty": "카페 · 베이커리 · 떡집"},
    {"ko_name": "뚜레쥬르 (스와니 H마트)", "en_name": "Tous Les Jours", "search_keyword": "Tous Les Jours", "city": "Suwanee", "county": "Gwinnett", "address": "2700 Lawrenceville Suwanee Rd, Suwanee, GA 30024", "phone": "(678) 546-1526", "specialty": "카페 · 베이커리 · 떡집"},
    {"ko_name": "모짜르트 베이커리 (둘루스 H마트)", "en_name": "Mozart Bakery", "search_keyword": "Mozart", "city": "Duluth", "county": "Gwinnett", "address": "2550 Pleasant Hill Rd, Duluth, GA 30096", "phone": "(770) 623-4258", "specialty": "카페 · 베이커리 · 떡집"},
    {"ko_name": "페리카나 치킨 (도라빌 H마트)", "en_name": "Pelicana Chicken", "search_keyword": "Pelicana", "city": "Doraville", "county": "DeKalb", "address": "6035 Peachtree Rd, Doraville, GA 30360", "phone": "(770) 905-7590", "specialty": "치킨 · 펍"},
    {"ko_name": "페리카나 치킨 (에모리)", "en_name": "Pelicana Chicken", "search_keyword": "Pelicana", "city": "Atlanta", "county": "DeKalb", "address": "1540 Avenue Pl B260, Atlanta, GA 30329", "phone": "(404) 549-2109", "specialty": "치킨 · 펍"},
    {"ko_name": "비비큐 치킨 (커밍)", "en_name": "bb.q Chicken Cumming", "search_keyword": "bb q", "city": "Cumming", "county": "Forsyth", "address": "2095 Market Place Blvd, Cumming, GA 30041", "phone": "(770) 789-5423", "specialty": "치킨 · 펍"},
    {"ko_name": "비비큐 치킨 (둘루스 올드노크로스)", "en_name": "BBQ Chicken & Beer", "search_keyword": "bb q", "city": "Duluth", "county": "Gwinnett", "address": "3473 Old Norcross Rd, Duluth, GA 30096", "phone": "(678) 417-6464", "specialty": "치킨 · 펍"},
]

def norm_en(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())

def main():
    with open(OUT_REST_JSON, "r", encoding="utf-8") as f:
        old_json = json.load(f)

    score_map = {}
    for item in old_json:
        if "/" in str(item.get("score_or_grade", "")):
            num = extract_num(item.get("address", ""))
            kw = item.get("search_keyword", "").strip().lower()
            if num and kw:
                score_map[(num, kw)] = item

    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fieldnames = [fn for fn in reader.fieldnames if fn]
        rows = list(reader)

    existing_keys = {
        (extract_num(r.get("address", "")), norm_en(r.get("en_name", ""))[:5])
        for r in rows
    }

    added = 0
    for c in FRANCHISE_11:
        r_clean = {k: v for k, v in c.items()}
        key = (extract_num(r_clean["address"]), norm_en(r_clean["en_name"])[:5])
        if key in existing_keys:
            continue
        existing_keys.add(key)
        new_row = {fn: "" for fn in fieldnames}
        new_row.update(r_clean)
        rows.append(new_row)
        added += 1
        print(f"➕ 프랜차이즈 지점 추가: {r_clean['ko_name']} ({r_clean['city']})")

    with open(MASTER_CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

    restaurants = load_or_sync_restaurants()
    for item in restaurants:
        num = extract_num(item.get("address", ""))
        kw = item.get("search_keyword", "").strip().lower()
        if (num, kw) in score_map:
            src = score_map[(num, kw)]
            for k in ("score_or_grade", "score_or_grade_en", "status_color", "updated_date", "raw_details", "dining_metrics", "dining_metrics_en", "ai_summary", "ai_summary_en"):
                if k in src:
                    item[k] = src[k]

    with open(OUT_REST_JSON, "w", encoding="utf-8") as f:
        json.dump(restaurants, f, ensure_ascii=False, indent=2)

    scored = sum(1 for x in restaurants if "/" in str(x.get("score_or_grade", "")))
    print(f"\n🎉 프랜차이즈 {added}곳 병합 완료! -> 최종 식당: {len(restaurants)}곳 / 공식 위생점수 확보: {scored}곳")

if __name__ == "__main__":
    main()

