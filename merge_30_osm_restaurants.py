import csv
import json
import os
import re
import shutil
from datetime import datetime
from sync_all_restaurants import load_or_sync_restaurants, MASTER_CSV, OUT_REST_JSON

NEW_30 = [
    {"ko_name": "케이팟 코리안 바베큐 & 핫팟", "en_name": "KPot Korean BBQ & Hot Pot", "search_keyword": "KPot", "city": "Atlanta", "county": "Fulton", "address": "1715 Howell Mill Rd NW, Atlanta, GA 30318", "phone": "(404) 343-0819", "specialty": "한식 · 고기구이/샤브"},
    {"ko_name": "엄마 키친", "en_name": "Umma Kitchen", "search_keyword": "Umma Kitchen", "city": "Atlanta", "county": "Fulton", "address": "931 Monroe Dr NE, Atlanta, GA 30308", "phone": "(404) 875-0800", "specialty": "한식 · 일반"},
    {"ko_name": "충만치킨 & 쏭스핫도그 (미드타운)", "en_name": "CM Chicken & Ssong's Hotdogs", "search_keyword": "CM Chicken", "city": "Atlanta", "county": "Fulton", "address": "525 10th St NW, Atlanta, GA 30318", "phone": "", "specialty": "한식 · 치킨/분식"},
    {"ko_name": "ATL 곰 바베큐", "en_name": "ATL Gom BBQ", "search_keyword": "ATL Gom", "city": "Suwanee", "county": "Gwinnett", "address": "1291 Old Peachtree Rd NW, Suwanee, GA 30024", "phone": "", "specialty": "한식 · 고기구이"},
    {"ko_name": "스와니 치킨 & 피자", "en_name": "Suwanee Chicken & Pizza", "search_keyword": "Suwanee Chicken", "city": "Suwanee", "county": "Gwinnett", "address": "1291 Old Peachtree Rd NW, Suwanee, GA 30024", "phone": "", "specialty": "한식 · 치킨"},
    {"ko_name": "제이스 미니 핫팟", "en_name": "J's Mini Hot Pot", "search_keyword": "Mini Hot Pot", "city": "Duluth", "county": "Gwinnett", "address": "2174 Pleasant Hill Rd, Duluth, GA 30096", "phone": "(678) 417-8888", "specialty": "중식 · 훠궈/핫팟"},
    {"ko_name": "해와 달 카페", "en_name": "Sun And Moon Cafe", "search_keyword": "Sun And Moon", "city": "Duluth", "county": "Gwinnett", "address": "3555 Gwinnett Place Dr NW, Duluth, GA 30096", "phone": "(678) 417-6755", "specialty": "한식 · 분식/카페"},
    {"ko_name": "9292 코리안 바베큐 2호점", "en_name": "9292 Korean BBQ #2", "search_keyword": "9292", "city": "Duluth", "county": "Gwinnett", "address": "3500 Gwinnett Place Dr NW, Duluth, GA 30096", "phone": "", "specialty": "한식 · 고기구이"},
    {"ko_name": "파리바게트 (뷰포드점)", "en_name": "Paris Baguette", "search_keyword": "Paris Baguette", "city": "Buford", "county": "Gwinnett", "address": "2925 Buford Dr, Buford, GA 30519", "phone": "(470) 266-2084", "specialty": "제과 · 베이커리 카페"},
    {"ko_name": "스릴 코리안 스테이크 & 바", "en_name": "Thrill Korean Steak and Bar", "search_keyword": "Thrill", "city": "Buford", "county": "Gwinnett", "address": "2925 Buford Dr, Buford, GA 30519", "phone": "(470) 238-3656", "specialty": "한식 · 고기구이"},
    {"ko_name": "크레이브 코리안 그릴", "en_name": "Krave Korean Grill", "search_keyword": "Krave", "city": "Atlanta", "county": "Fulton", "address": "1170 Collier Rd NW, Atlanta, GA 30318", "phone": "(404) 228-0840", "specialty": "한식 · 퓨전"},
    {"ko_name": "딘스 윙 & K-키친", "en_name": "Dean's Wings & K-Kitchen", "search_keyword": "Dean's Wings", "city": "Peachtree Corners", "county": "Gwinnett", "address": "4015 Holcomb Bridge Rd, Peachtree Corners, GA 30092", "phone": "(770) 687-2367", "specialty": "한식 · 치킨"},
    {"ko_name": "비비큐 치킨 & 펍 (미드타운)", "en_name": "bb.q Chicken & Pub", "search_keyword": "bb q", "city": "Atlanta", "county": "Fulton", "address": "903 Peachtree St NE, Atlanta, GA 30309", "phone": "(706) 518-2486", "specialty": "한식 · 치킨"},
    {"ko_name": "아리 코리안 바베큐", "en_name": "Ari Korean BBQ", "search_keyword": "Ari Korean", "city": "Johns Creek", "county": "Fulton", "address": "9700 Medlock Bridge Rd, Johns Creek, GA 30097", "phone": "(770) 802-8800", "specialty": "한식 · 고기구이"},
    {"ko_name": "차코 가이즈", "en_name": "Charkor Guys", "search_keyword": "Charkor", "city": "Duluth", "county": "Gwinnett", "address": "3675 Satellite Blvd, Duluth, GA 30096", "phone": "", "specialty": "한식 · 고기구이"},
    {"ko_name": "9292 샤브", "en_name": "9292 Shabu", "search_keyword": "9292 Shabu", "city": "Duluth", "county": "Gwinnett", "address": "3780 Old Norcross Rd, Duluth, GA 30096", "phone": "", "specialty": "한식 · 샤브샤브"},
    {"ko_name": "삼봉냉면", "en_name": "Sambong NaengMyun", "search_keyword": "Sambong", "city": "Suwanee", "county": "Gwinnett", "address": "2820 Lawrenceville Suwanee Rd, Suwanee, GA 30024", "phone": "(470) 266-1870", "specialty": "한식 · 냉면/분식"},
    {"ko_name": "에이징 카츠", "en_name": "Aging Katsu", "search_keyword": "Aging Katsu", "city": "Suwanee", "county": "Gwinnett", "address": "2820 Lawrenceville Suwanee Rd, Suwanee, GA 30024", "phone": "", "specialty": "일식 · 돈카츠"},
    {"ko_name": "올댓 코리안 바베큐", "en_name": "Korean All That BBQ", "search_keyword": "All That BBQ", "city": "Suwanee", "county": "Gwinnett", "address": "2820 Lawrenceville Suwanee Rd, Suwanee, GA 30024", "phone": "", "specialty": "한식 · 고기구이"},
    {"ko_name": "투쌈", "en_name": "Two Ssam", "search_keyword": "Two Ssam", "city": "Suwanee", "county": "Gwinnett", "address": "2820 Lawrenceville Suwanee Rd, Suwanee, GA 30024", "phone": "", "specialty": "한식 · 보쌈/한식"},
    {"ko_name": "카우와우", "en_name": "Cow Wow", "search_keyword": "Cow Wow", "city": "Suwanee", "county": "Gwinnett", "address": "2820 Lawrenceville Suwanee Rd, Suwanee, GA 30024", "phone": "", "specialty": "한식 · 고기구이"},
    {"ko_name": "비비큐 치킨 (스와니)", "en_name": "bb.q Chicken", "search_keyword": "bb q", "city": "Suwanee", "county": "Gwinnett", "address": "2820 Lawrenceville Suwanee Rd, Suwanee, GA 30024", "phone": "", "specialty": "한식 · 치킨"},
    {"ko_name": "곱창살롱", "en_name": "Gopchang Salon", "search_keyword": "Gopchang Salon", "city": "Suwanee", "county": "Gwinnett", "address": "2820 Lawrenceville Suwanee Rd, Suwanee, GA 30024", "phone": "(678) 765-7922", "specialty": "한식 · 곱창/구이"},
    {"ko_name": "큐 코리안 스테이크하우스", "en_name": "Q Korean Steakhouse", "search_keyword": "Q Korean", "city": "Cumming", "county": "Forsyth", "address": "872 Buford Hwy, Cumming, GA 30041", "phone": "", "specialty": "한식 · 고기구이"},
    {"ko_name": "나주면옥", "en_name": "Naju Myunok", "search_keyword": "Naju", "city": "Duluth", "county": "Gwinnett", "address": "3505 Gwinnett Place Dr NW, Duluth, GA 30096", "phone": "(470) 709-4892", "specialty": "한식 · 국밥/냉면"},
    {"ko_name": "678 코리안 바베큐", "en_name": "678 Korean BBQ", "search_keyword": "678", "city": "Duluth", "county": "Gwinnett", "address": "3880 Satellite Blvd, Duluth, GA 30096", "phone": "(678) 417-6780", "specialty": "한식 · 고기구이"},
    {"ko_name": "차르 코리안 바베큐", "en_name": "Char Korean Bar & Grill", "search_keyword": "Char", "city": "Atlanta", "county": "Fulton", "address": "299 North Highland Ave NE, Atlanta, GA 30307", "phone": "", "specialty": "한식 · 고기구이"},
    {"ko_name": "에어룸 마켓 바베큐", "en_name": "Heirloom Market BBQ", "search_keyword": "Heirloom Market", "city": "Atlanta", "county": "Fulton", "address": "2243 Akers Mill Rd SE, Atlanta, GA 30339", "phone": "(770) 612-2502", "specialty": "한식 · 퓨전 바베큐"},
    {"ko_name": "한국 타케리아", "en_name": "Hankook Taqueria", "search_keyword": "Hankook", "city": "Atlanta", "county": "Fulton", "address": "1341 Collier Rd NW, Atlanta, GA 30318", "phone": "(404) 352-8881", "specialty": "한식 · 퓨전"},
    {"ko_name": "BQ 윙스", "en_name": "BQ Wings", "search_keyword": "BQ Wings", "city": "Duluth", "county": "Gwinnett", "address": "3631 Peachtree Industrial Blvd, Duluth, GA 30096", "phone": "(770) 497-0088", "specialty": "한식 · 치킨"},
]

def main():
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    shutil.copy2(MASTER_CSV, f"{MASTER_CSV}.bak_osm_{ts}")

    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fieldnames = [fn for fn in reader.fieldnames if fn]
        rows = list(reader)

    existing_keys = {
        (re.match(r"^\d+", r["address"]).group(0), re.sub(r"[^a-z0-9]", "", r["en_name"].lower())[:5])
        for r in rows
        if re.match(r"^\d+", str(r.get("address", "")))
    }

    added = 0
    for item in NEW_30:
        num = re.match(r"^\d+", item["address"]).group(0)
        key = (num, re.sub(r"[^a-z0-9]", "", item["en_name"].lower())[:5])
        if key in existing_keys:
            continue
        existing_keys.add(key)

        new_row = {fn: "" for fn in fieldnames}
        new_row.update(item)
        rows.append(new_row)
        added += 1
        print(f"➕ 신규 편입: {item['ko_name']} ({item['en_name']} / {item['city']})")

    with open(MASTER_CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

    restaurants = load_or_sync_restaurants()
    with open(OUT_REST_JSON, "w", encoding="utf-8") as f:
        json.dump(restaurants, f, ensure_ascii=False, indent=2)

    print(f"\n🎉 OSM 신규 {added}곳 병합 및 동기화 완료! (전체 식당: {len(restaurants)}곳)")

if __name__ == "__main__":
    main()
