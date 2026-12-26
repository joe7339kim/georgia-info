import csv
import json
import re
from sync_all_restaurants import (
    load_or_sync_restaurants,
    extract_num,
    MASTER_CSV,
    OUT_REST_JSON,
)

CAFES_25 = [
    {"ko_name": "카페 104", "en_name": "Cafe 104", "search_keyword": "Cafe 104", "city": "Duluth", "county": "Gwinnett", "address": "3705 Old Norcross Rd, Duluth, GA 30096", "phone": "(470) 395-9142", "specialty": "카페 · 베이커리 · 떡집"},
    {"ko_name": "카페인", "en_name": "Kafeiin", "search_keyword": "Kafeiin", "city": "Duluth", "county": "Gwinnett", "address": "3865 Venture Dr, Duluth, GA 30096", "phone": "", "specialty": "카페 · 베이커리 · 떡집"},
    {"ko_name": "조지아 프렌치 베이커리 & 카페", "en_name": "Georgia French Bakery & Cafe", "search_keyword": "Georgia French", "city": "Duluth", "county": "Gwinnett", "address": "3512 Satellite Blvd, Duluth, GA 30096", "phone": "(770) 622-2682", "specialty": "카페 · 베이커리 · 떡집"},
    {"ko_name": "포레스트 카페", "en_name": "Forest Cafe", "search_keyword": "Forest Cafe", "city": "Duluth", "county": "Gwinnett", "address": "3780 Old Norcross Rd, Duluth, GA 30096", "phone": "(678) 614-0797", "specialty": "카페 · 베이커리 · 떡집"},
    {"ko_name": "카페 순", "en_name": "Cafe Soon", "search_keyword": "Cafe Soon", "city": "Duluth", "county": "Gwinnett", "address": "3300 Peachtree Industrial Blvd, Duluth, GA 30096", "phone": "(678) 779-4470", "specialty": "카페 · 베이커리 · 떡집"},
    {"ko_name": "플러피 플러피 디저트 카페", "en_name": "Fluffy Fluffy Dessert Cafe", "search_keyword": "Fluffy Fluffy", "city": "Duluth", "county": "Gwinnett", "address": "2180 Pleasant Hill Rd, Duluth, GA 30096", "phone": "(470) 657-6259", "specialty": "카페 · 베이커리 · 떡집"},
    {"ko_name": "레몬 스위츠 베이커리 & 카페", "en_name": "Lemon Sweets Bakery & Cafe", "search_keyword": "Lemon Sweets", "city": "Duluth", "county": "Gwinnett", "address": "3531 Peachtree Industrial Blvd, Duluth, GA 30096", "phone": "(470) 429-7889", "specialty": "카페 · 베이커리 · 떡집"},
    {"ko_name": "골드 버니 도넛", "en_name": "Gold Bunny Donut", "search_keyword": "Gold Bunny", "city": "Duluth", "county": "Gwinnett", "address": "2131 Pleasant Hill Rd, Duluth, GA 30096", "phone": "(470) 292-3066", "specialty": "카페 · 베이커리 · 떡집"},
    {"ko_name": "아트 베이커리 & 카페", "en_name": "Art's Bakery & Cafe", "search_keyword": "Art's Bakery", "city": "Duluth", "county": "Gwinnett", "address": "4500 Satellite Blvd, Duluth, GA 30096", "phone": "(770) 446-5656", "specialty": "카페 · 베이커리 · 떡집"},
    {"ko_name": "바스키아 베이커리", "en_name": "Basquia Bakery", "search_keyword": "Basquia", "city": "Duluth", "county": "Gwinnett", "address": "2106 Pleasant Hill Rd, Duluth, GA 30096", "phone": "", "specialty": "카페 · 베이커리 · 떡집"},
    {"ko_name": "포 굿 티", "en_name": "For Good Tea", "search_keyword": "For Good Tea", "city": "Duluth", "county": "Gwinnett", "address": "2180 Pleasant Hill Rd, Duluth, GA 30096", "phone": "", "specialty": "카페 · 베이커리 · 떡집"},
    {"ko_name": "누아르 아틀리에", "en_name": "Noir Atelier", "search_keyword": "Noir Atelier", "city": "Duluth", "county": "Gwinnett", "address": "2645 N Berkeley Lake Rd NW, Duluth, GA 30096", "phone": "(470) 269-9969", "specialty": "카페 · 베이커리 · 떡집"},
    {"ko_name": "부산어묵 베이커리 (존스크릭)", "en_name": "Busan Fish Cake Bakery", "search_keyword": "Busan Fish Cake", "city": "Johns Creek", "county": "Fulton", "address": "10820 Abbotts Bridge Rd, Johns Creek, GA 30097", "phone": "", "specialty": "분식 · 떡볶이"},
    {"ko_name": "카페 폼", "en_name": "Cafe Foam", "search_keyword": "Cafe Foam", "city": "Suwanee", "county": "Gwinnett", "address": "7788 McGinnis Ferry Rd, Suwanee, GA 30024", "phone": "", "specialty": "카페 · 베이커리 · 떡집"},
    {"ko_name": "이 버블 카페", "en_name": "E Bubble Cafe", "search_keyword": "E Bubble", "city": "Suwanee", "county": "Gwinnett", "address": "2855 Lawrenceville Suwanee Rd, Suwanee, GA 30024", "phone": "(470) 595-2545", "specialty": "카페 · 베이커리 · 떡집"},
    {"ko_name": "카페 시소", "en_name": "Cafe SeeSaw", "search_keyword": "SeeSaw", "city": "Suwanee", "county": "Gwinnett", "address": "2870 Lawrenceville-Suwanee Rd, Suwanee, GA 30024", "phone": "(678) 288-9121", "specialty": "카페 · 베이커리 · 떡집"},
    {"ko_name": "브레드빌 베이커리", "en_name": "Breadville Bakery", "search_keyword": "Breadville", "city": "Suwanee", "county": "Gwinnett", "address": "2850 Lawrenceville-Suwanee Rd, Suwanee, GA 30024", "phone": "(470) 595-9432", "specialty": "카페 · 베이커리 · 떡집"},
    {"ko_name": "어웨이크 커피", "en_name": "Awake Coffee", "search_keyword": "Awake Coffee", "city": "Suwanee", "county": "Gwinnett", "address": "3265 Lawrenceville-Suwanee Rd, Suwanee, GA 30024", "phone": "(470) 621-5614", "specialty": "카페 · 베이커리 · 떡집"},
    {"ko_name": "타다 커피 & 디저트", "en_name": "Tada Coffee & Dessert", "search_keyword": "Tada Coffee", "city": "Suwanee", "county": "Gwinnett", "address": "3463 Lawrenceville Suwanee Rd, Suwanee, GA 30024", "phone": "(470) 589-1285", "specialty": "카페 · 베이커리 · 떡집"},
    {"ko_name": "카페 코지", "en_name": "Cafe Ko z", "search_keyword": "Cafe Ko z", "city": "Suwanee", "county": "Gwinnett", "address": "1500 Peachtree Industrial Blvd, Suwanee, GA 30024", "phone": "", "specialty": "카페 · 베이커리 · 떡집"},
    {"ko_name": "도토리 베이커리 & 카페", "en_name": "Dotori Bakery & Cafe", "search_keyword": "Dotori", "city": "Suwanee", "county": "Gwinnett", "address": "2615 Peachtree Pkwy, Suwanee, GA 30024", "phone": "(470) 786-9660", "specialty": "카페 · 베이커리 · 떡집"},
    {"ko_name": "순스 베이커리", "en_name": "Soon's Bakery", "search_keyword": "Soon's Bakery", "city": "Suwanee", "county": "Gwinnett", "address": "2855 Lawrenceville-Suwanee Rd, Suwanee, GA 30024", "phone": "(678) 541-5110", "specialty": "카페 · 베이커리 · 떡집"},
    {"ko_name": "케이크 하우스 크라운", "en_name": "Cake House Crown", "search_keyword": "Cake House Crown", "city": "Suwanee", "county": "Gwinnett", "address": "3370 Lawrenceville Suwanee Rd, Suwanee, GA 30024", "phone": "(770) 932-0088", "specialty": "카페 · 베이커리 · 떡집"},
    {"ko_name": "헨젤과 그레텔 (피치트리코너스)", "en_name": "Hansel & Gretel Bakery Cafe", "search_keyword": "Hansel", "city": "Peachtree Corners", "county": "Gwinnett", "address": "6135 Peachtree Pkwy, Peachtree Corners, GA 30092", "phone": "", "specialty": "카페 · 베이커리 · 떡집"},
    {"ko_name": "하얀풍차 베이커리 (미드타운)", "en_name": "White Windmill Bakery & Cafe", "search_keyword": "White Windmill", "city": "Atlanta", "county": "Fulton", "address": "1331 Spring St NW, Atlanta, GA 30309", "phone": "(770) 209-2557", "specialty": "카페 · 베이커리 · 떡집"},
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
    for c in CAFES_25:
        r_clean = {k: v for k, v in c.items()}
        key = (extract_num(r_clean["address"]), norm_en(r_clean["en_name"])[:5])
        if key in existing_keys:
            continue
        existing_keys.add(key)
        new_row = {fn: "" for fn in fieldnames}
        new_row.update(r_clean)
        rows.append(new_row)
        added += 1
        print(f"➕ 한인 카페·베이커리 추가: {r_clean['ko_name']} ({r_clean['city']})")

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
    print(f"\n🎉 한인 카페·베이커리 {added}곳 병합 완료! -> 최종 식당: {len(restaurants)}곳 / 공식 위생점수 확보: {scored}곳")

if __name__ == "__main__":
    main()
