import csv
import json
import os
import re
import shutil
from datetime import datetime
from sync_all_restaurants import load_or_sync_restaurants, extract_num, MASTER_CSV, OUT_REST_JSON

VERIFIED_11 = [
    # 스와니 H마트 (4곳)
    {"ko_name": "북창동순두부 (스와니 H마트)", "en_name": "BCD Tofu House H-Mart Suwanee", "search_keyword": "BCD", "city": "Suwanee", "county": "Gwinnett", "address": "2700 Lawrenceville-Suwanee Rd, Suwanee, GA 30024", "phone": "", "specialty": "한식 · 순두부"},
    {"ko_name": "용수산 (스와니 H마트)", "en_name": "Yong Su San", "search_keyword": "Yong Su San", "city": "Suwanee", "county": "Gwinnett", "address": "2700 Lawrenceville-Suwanee Rd, Suwanee, GA 30024", "phone": "", "specialty": "한식 · 일반"},
    {"ko_name": "사쿠라 스시 (스와니 H마트)", "en_name": "Sakura Sushi H-Mart", "search_keyword": "Sakura Sushi", "city": "Suwanee", "county": "Gwinnett", "address": "2700 Lawrenceville-Suwanee Rd, Suwanee, GA 30024", "phone": "", "specialty": "일식 · 스시/롤"},
    {"ko_name": "왕짜장 (스와니 H마트)", "en_name": "King Jajang", "search_keyword": "King Jajang", "city": "Suwanee", "county": "Gwinnett", "address": "2700 Lawrenceville-Suwanee Rd, Suwanee, GA 30024", "phone": "", "specialty": "중식 · 면요리"},
    # 둘루스 메가마트 (3곳)
    {"ko_name": "메가 푸드홀 한식코너", "en_name": "Mega Mart Korean Kitchen", "search_keyword": "Mega Mart", "city": "Duluth", "county": "Gwinnett", "address": "3750 Venture Dr, Duluth, GA 30096", "phone": "(770) 817-6400", "specialty": "한식 · 일반"},
    {"ko_name": "메가 중화요리", "en_name": "Mega Chinese Kitchen", "search_keyword": "Mega Chinese", "city": "Duluth", "county": "Gwinnett", "address": "3750 Venture Dr, Duluth, GA 30096", "phone": "", "specialty": "중식 · 면요리"},
    {"ko_name": "메가 스시바", "en_name": "Mega Sushi Bar", "search_keyword": "Mega Sushi", "city": "Duluth", "county": "Gwinnett", "address": "3750 Venture Dr, Duluth, GA 30096", "phone": "", "specialty": "일식 · 스시"},
    # 둘루스 시온마켓 (2곳)
    {"ko_name": "시온 한식당", "en_name": "Zion Market Korean Food", "search_keyword": "Zion", "city": "Duluth", "county": "Gwinnett", "address": "2340 Pleasant Hill Rd, Duluth, GA 30096", "phone": "(770) 813-3200", "specialty": "한식 · 일반"},
    {"ko_name": "시온 일식스시", "en_name": "Zion Sushi Bar", "search_keyword": "Zion Sushi", "city": "Duluth", "county": "Gwinnett", "address": "2340 Pleasant Hill Rd, Duluth, GA 30096", "phone": "", "specialty": "일식 · 스시"},
    # 도라빌 H마트 (2곳)
    {"ko_name": "도라빌 H마트 한식코너", "en_name": "H-Mart Doraville Korean Kitchen", "search_keyword": "H-Mart", "city": "Doraville", "county": "DeKalb", "address": "6035 Peachtree Rd Bldg B, Doraville, GA 30360", "phone": "", "specialty": "한식 · 일반"},
    {"ko_name": "도라빌 H마트 일식스시", "en_name": "H-Mart Doraville Sushi", "search_keyword": "H-Mart", "city": "Doraville", "county": "DeKalb", "address": "6035 Peachtree Rd Bldg B, Doraville, GA 30360", "phone": "", "specialty": "일식 · 스시"},
]

def norm_en(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())

def main():
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    shutil.copy2(MASTER_CSV, f"{MASTER_CSV}.bak_mart11_{ts}")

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

    existing_ko = {r.get("ko_name", "").strip() for r in rows}
    added = 0
    for item in VERIFIED_11:
        r_clean = {k: v for k, v in item.items()}
        if r_clean["ko_name"] in existing_ko:
            continue
        new_row = {fn: "" for fn in fieldnames}
        new_row.update(r_clean)
        rows.append(new_row)
        added += 1

    with open(MASTER_CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

    restaurants = load_or_sync_restaurants()
    for item in restaurants:
        if "/" not in str(item.get("score_or_grade", "")):
            num = extract_num(item.get("address", ""))
            ko = item.get("ko_name", "").strip()
            en5 = norm_en(item.get("en_name", ""))[:5]
            matched = score_preserve.get((ko, num)) or score_preserve.get((en5, num))
            if matched:
                for k in ("score_or_grade", "score_or_grade_en", "status_color", "updated_date", "raw_details", "dining_metrics", "dining_metrics_en"):
                    if k in matched:
                        item[k] = matched[k]

    with open(OUT_REST_JSON, "w", encoding="utf-8") as f:
        json.dump(restaurants, f, ensure_ascii=False, indent=2)

    scored = sum(1 for x in restaurants if "/" in str(x.get("score_or_grade", "")))
    print(f"✅ 선별된 11곳 병합 완료! (추가: {added}곳 / 전체 식당: {len(restaurants)}곳 / 점수 확보: {scored}곳)")

if __name__ == "__main__":
    main()
