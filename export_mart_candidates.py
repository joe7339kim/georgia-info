import csv
import os
import re

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MASTER_CSV = os.path.join(BASE_DIR, "raw_data", "master_restaurants.csv")
OUT_CANDIDATE_CSV = os.path.join(BASE_DIR, "raw_data", "mart_foodcourt_candidates.csv")

MART_FOODCOURTS = [
    # 1. 둘루스 H마트 푸드코트 (2550 Pleasant Hill Rd, Duluth, GA 30096)
    {"mart_group": "둘루스 H마트", "ko_name": "국수나무 (둘루스 H마트)", "en_name": "Guksu Namu", "search_keyword": "Guksu Namu", "city": "Duluth", "county": "Gwinnett", "address": "2550 Pleasant Hill Rd Bldg 300, Duluth, GA 30096", "phone": "", "specialty": "한식 · 분식/면요리"},
    {"mart_group": "둘루스 H마트", "ko_name": "명동칼국수 (둘루스 H마트)", "en_name": "Myung Dong Kalguksu", "search_keyword": "Myung Dong", "city": "Duluth", "county": "Gwinnett", "address": "2550 Pleasant Hill Rd Bldg 300, Duluth, GA 30096", "phone": "", "specialty": "한식 · 칼국수/만두"},
    {"mart_group": "둘루스 H마트", "ko_name": "소공동순두부 (둘루스 H마트)", "en_name": "Sogongdong Tofu House", "search_keyword": "Sogongdong", "city": "Duluth", "county": "Gwinnett", "address": "2550 Pleasant Hill Rd Bldg 300, Duluth, GA 30096", "phone": "", "specialty": "한식 · 순두부"},
    {"mart_group": "둘루스 H마트", "ko_name": "만리장성 (둘루스 H마트)", "en_name": "Great Wall Chinese", "search_keyword": "Great Wall", "city": "Duluth", "county": "Gwinnett", "address": "2550 Pleasant Hill Rd Bldg 300, Duluth, GA 30096", "phone": "", "specialty": "중식 · 짜장/짬뽕"},
    {"mart_group": "둘루스 H마트", "ko_name": "돈까스클럽 (둘루스 H마트)", "en_name": "Tonkatsu Club", "search_keyword": "Tonkatsu", "city": "Duluth", "county": "Gwinnett", "address": "2550 Pleasant Hill Rd Bldg 300, Duluth, GA 30096", "phone": "", "specialty": "일식 · 돈카츠"},

    # 2. 스와니 H마트 푸드코트 (2700 Lawrenceville-Suwanee Rd, Suwanee, GA 30024)
    {"mart_group": "스와니 H마트", "ko_name": "북창동순두부 (스와니 H마트)", "en_name": "BCD Tofu House H-Mart Suwanee", "search_keyword": "BCD", "city": "Suwanee", "county": "Gwinnett", "address": "2700 Lawrenceville-Suwanee Rd, Suwanee, GA 30024", "phone": "", "specialty": "한식 · 순두부"},
    {"mart_group": "스와니 H마트", "ko_name": "용수산 (스와니 H마트)", "en_name": "Yong Su San", "search_keyword": "Yong Su San", "city": "Suwanee", "county": "Gwinnett", "address": "2700 Lawrenceville-Suwanee Rd, Suwanee, GA 30024", "phone": "", "specialty": "한식 · 일반"},
    {"mart_group": "스와니 H마트", "ko_name": "사쿠라 스시 (스와니 H마트)", "en_name": "Sakura Sushi H-Mart", "search_keyword": "Sakura Sushi", "city": "Suwanee", "county": "Gwinnett", "address": "2700 Lawrenceville-Suwanee Rd, Suwanee, GA 30024", "phone": "", "specialty": "일식 · 스시/롤"},
    {"mart_group": "스와니 H마트", "ko_name": "왕짜장 (스와니 H마트)", "en_name": "King Jajang", "search_keyword": "King Jajang", "city": "Suwanee", "county": "Gwinnett", "address": "2700 Lawrenceville-Suwanee Rd, Suwanee, GA 30024", "phone": "", "specialty": "중식 · 면요리"},
    {"mart_group": "스와니 H마트", "ko_name": "스노우플라워 빙수 (스와니 H마트)", "en_name": "Snow Flower Dessert", "search_keyword": "Snow Flower", "city": "Suwanee", "county": "Gwinnett", "address": "2700 Lawrenceville-Suwanee Rd, Suwanee, GA 30024", "phone": "", "specialty": "카페 · 빙수/디저트"},

    # 3. 존스크릭 H마트 푸드코트 (10820 Abbotts Bridge Rd, Johns Creek, GA 30097)
    {"mart_group": "존스크릭 H마트", "ko_name": "한밭설렁탕 (존스크릭 H마트)", "en_name": "Hanbat Seolleongtang", "search_keyword": "Hanbat", "city": "Johns Creek", "county": "Fulton", "address": "10820 Abbotts Bridge Rd, Johns Creek, GA 30097", "phone": "", "specialty": "한식 · 국밥/탕"},
    {"mart_group": "존스크릭 H마트", "ko_name": "돈카츠 하우스 (존스크릭 H마트)", "en_name": "Donkatsu House", "search_keyword": "Donkatsu", "city": "Johns Creek", "county": "Fulton", "address": "10820 Abbotts Bridge Rd, Johns Creek, GA 30097", "phone": "", "specialty": "일식 · 돈카츠"},
    {"mart_group": "존스크릭 H마트", "ko_name": "홍콩반점 코너 (존스크릭 H마트)", "en_name": "Hong Kong Express H-Mart", "search_keyword": "Hong Kong", "city": "Johns Creek", "county": "Fulton", "address": "10820 Abbotts Bridge Rd, Johns Creek, GA 30097", "phone": "", "specialty": "중식 · 요리"},
    {"mart_group": "존스크릭 H마트", "ko_name": "분식나라 (존스크릭 H마트)", "en_name": "Bunsik Nara", "search_keyword": "Bunsik", "city": "Johns Creek", "county": "Fulton", "address": "10820 Abbotts Bridge Rd, Johns Creek, GA 30097", "phone": "", "specialty": "한식 · 분식"},

    # 4. 스와니 아씨플라자 푸드코트 (1291 Old Peachtree Rd NW, Suwanee, GA 30024)
    {"mart_group": "스와니 아씨플라자", "ko_name": "아씨 순두부 (아씨플라자)", "en_name": "Assi Tofu & Grill", "search_keyword": "Assi Tofu", "city": "Suwanee", "county": "Gwinnett", "address": "1291 Old Peachtree Rd NW, Suwanee, GA 30024", "phone": "", "specialty": "한식 · 순두부"},
    {"mart_group": "스와니 아씨플라자", "ko_name": "전주비빔밥 (아씨플라자)", "en_name": "Jeonju Bibimbap Assi", "search_keyword": "Jeonju", "city": "Suwanee", "county": "Gwinnett", "address": "1291 Old Peachtree Rd NW, Suwanee, GA 30024", "phone": "", "specialty": "한식 · 비빔밥"},
    {"mart_group": "스와니 아씨플라자", "ko_name": "서울분식 (아씨플라자)", "en_name": "Seoul Bunsik Assi", "search_keyword": "Seoul Bunsik", "city": "Suwanee", "county": "Gwinnett", "address": "1291 Old Peachtree Rd NW, Suwanee, GA 30024", "phone": "", "specialty": "한식 · 분식"},
    {"mart_group": "스와니 아씨플라자", "ko_name": "스시 야마 (아씨플라자)", "en_name": "Sushi Yama Assi", "search_keyword": "Sushi Yama", "city": "Suwanee", "county": "Gwinnett", "address": "1291 Old Peachtree Rd NW, Suwanee, GA 30024", "phone": "", "specialty": "일식 · 스시"},

    # 5. 둘루스 메가마트 푸드코트 (3750 Venture Dr, Duluth, GA 30096)
    {"mart_group": "둘루스 메가마트", "ko_name": "메가 푸드홀 한식코너", "en_name": "Mega Mart Korean Kitchen", "search_keyword": "Mega Mart", "city": "Duluth", "county": "Gwinnett", "address": "3750 Venture Dr, Duluth, GA 30096", "phone": "(770) 817-6400", "specialty": "한식 · 일반"},
    {"mart_group": "둘루스 메가마트", "ko_name": "메가 중화요리", "en_name": "Mega Chinese Kitchen", "search_keyword": "Mega Chinese", "city": "Duluth", "county": "Gwinnett", "address": "3750 Venture Dr, Duluth, GA 30096", "phone": "", "specialty": "중식 · 면요리"},
    {"mart_group": "둘루스 메가마트", "ko_name": "메가 분식코너", "en_name": "Mega Bunsik Snack", "search_keyword": "Mega Bunsik", "city": "Duluth", "county": "Gwinnett", "address": "3750 Venture Dr, Duluth, GA 30096", "phone": "", "specialty": "한식 · 분식"},
    {"mart_group": "둘루스 메가마트", "ko_name": "메가 스시바", "en_name": "Mega Sushi Bar", "search_keyword": "Mega Sushi", "city": "Duluth", "county": "Gwinnett", "address": "3750 Venture Dr, Duluth, GA 30096", "phone": "", "specialty": "일식 · 스시"},

    # 6. 둘루스 시온마켓 푸드코트 (2340 Pleasant Hill Rd, Duluth, GA 30096)
    {"mart_group": "둘루스 시온마켓", "ko_name": "시온 한식당", "en_name": "Zion Market Korean Food", "search_keyword": "Zion", "city": "Duluth", "county": "Gwinnett", "address": "2340 Pleasant Hill Rd, Duluth, GA 30096", "phone": "(770) 813-3200", "specialty": "한식 · 일반"},
    {"mart_group": "둘루스 시온마켓", "ko_name": "시온 분식코너", "en_name": "Zion Bunsik", "search_keyword": "Zion Bunsik", "city": "Duluth", "county": "Gwinnett", "address": "2340 Pleasant Hill Rd, Duluth, GA 30096", "phone": "", "specialty": "한식 · 분식"},
    {"mart_group": "둘루스 시온마켓", "ko_name": "시온 일식스시", "en_name": "Zion Sushi Bar", "search_keyword": "Zion Sushi", "city": "Duluth", "county": "Gwinnett", "address": "2340 Pleasant Hill Rd, Duluth, GA 30096", "phone": "", "specialty": "일식 · 스시"},

    # 7. 도라빌 H마트 푸드코트 (6035 Peachtree Rd, Doraville, GA 30360)
    {"mart_group": "도라빌 H마트", "ko_name": "도라빌 H마트 한식코너", "en_name": "H-Mart Doraville Korean Kitchen", "search_keyword": "H-Mart", "city": "Doraville", "county": "DeKalb", "address": "6035 Peachtree Rd Bldg B, Doraville, GA 30360", "phone": "", "specialty": "한식 · 일반"},
    {"mart_group": "도라빌 H마트", "ko_name": "도라빌 H마트 중식코너", "en_name": "H-Mart Doraville Chinese", "search_keyword": "H-Mart", "city": "Doraville", "county": "DeKalb", "address": "6035 Peachtree Rd Bldg B, Doraville, GA 30360", "phone": "", "specialty": "중식 · 요리"},
    {"mart_group": "도라빌 H마트", "ko_name": "도라빌 H마트 일식스시", "en_name": "H-Mart Doraville Sushi", "search_keyword": "H-Mart", "city": "Doraville", "county": "DeKalb", "address": "6035 Peachtree Rd Bldg B, Doraville, GA 30360", "phone": "", "specialty": "일식 · 스시"},
]
def extract_num(addr):
    m = re.match(r"^\s*(\d+)", str(addr))
    return m.group(1) if m else ""

def norm_en(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())

def norm_ko(s):
    return re.sub(r"[^가-힣a-z0-9]", "", str(s).lower())

def main():
    existing_keys = set()
    existing_ko = set()
    same_addr_list = {}

    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            num = extract_num(r.get("address", ""))
            en6 = norm_en(r.get("en_name", ""))[:6]
            ko_n = norm_ko(r.get("ko_name", ""))
            if num:
                same_addr_list.setdefault(num, []).append(r.get("ko_name", ""))
                if en6:
                    existing_keys.add((num, en6))
            if ko_n:
                existing_ko.add(ko_n)

    output_rows = []
    for item in MART_FOODCOURTS:
        num = extract_num(item["address"])
        en6 = norm_en(item["en_name"])[:6]
        ko_n = norm_ko(item["ko_name"])

        is_dup = (num, en6) in existing_keys or ko_n in existing_ko
        same_building_existing = ", ".join(same_addr_list.get(num, []))

        output_rows.append({
            "approve": "" if is_dup else "Y",
            "status": "DUPLICATE_SKIP" if is_dup else "READY_TO_REVIEW",
            "mart_group": item["mart_group"],
            "ko_name": item["ko_name"],
            "en_name": item["en_name"],
            "search_keyword": item["search_keyword"],
            "city": item["city"],
            "county": item["county"],
            "address": item["address"],
            "phone": item["phone"],
            "specialty": item["specialty"],
            "existing_at_same_address": same_building_existing,
        })

    fieldnames = (
        "approve", "status", "mart_group", "ko_name", "en_name", "search_keyword",
        "city", "county", "address", "phone", "specialty", "existing_at_same_address"
    )
    with open(OUT_CANDIDATE_CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(output_rows)

    ready_cnt = sum(1 for r in output_rows if r["status"] == "READY_TO_REVIEW")
    print(f"✅ 후보 CSV 생성 완료 (마스터 파일 수정 없음): {OUT_CANDIDATE_CSV}")
    print(f"   • 전체 후보: {len(output_rows)}건 / 신규 검수 대상: {ready_cnt}건 / 기존 중복 제외: {len(output_rows) - ready_cnt}건")

if __name__ == "__main__":
    main()
