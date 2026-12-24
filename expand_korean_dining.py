import json
import os
import re

BASE_DIR = r"C:\JOE\georgia-info"
DINING_PATH = os.path.join(BASE_DIR, "data", "dining.json")
BAK_PATH = os.path.join(BASE_DIR, "data", "dining.json.bak")
SAMPLE_PATH = os.path.join(BASE_DIR, "sample_data.json")

with open(DINING_PATH, "r", encoding="utf-8") as f:
    current_dining = json.load(f)

existing_ids = {item["id"] for item in current_dining}

# 1) 백업에서 한인 운영 일식/퓨전 식당 복구
RESTORE_FROM_BAK = ["sushi nami", "doshi sushi", "sushi misong", "haru ichiban", "kang nam"]
restored_count = 0

if os.path.exists(BAK_PATH):
    with open(BAK_PATH, "r", encoding="utf-8") as f:
        bak_list = json.load(f)
    for item in bak_list:
        en_lower = item.get("en_name", "").lower()
        if any(k in en_lower for k in RESTORE_FROM_BAK) and item["id"] not in existing_ids:
            item["category"] = "restaurant"
            item["category_label"] = "식당 위생"
            current_dining.append(item)
            existing_ids.add(item["id"])
            restored_count += 1

# 2) 귀넷 · 풀턴(존스크릭·알파레타) · 포사이스(커밍) 핵심 한인 식당 50곳
EXPANDED_KOREAN_RESTAURANTS = [
    {"en": "678 Korean BBQ", "ko": "강호동 백정 (678 BBQ)", "city": "Duluth", "city_ko": "둘루스", "county": "Gwinnett", "addr": "3880 Satellite Blvd, Duluth, GA 30096"},
    {"en": "9292 Korean BBQ", "ko": "9292 코리안 BBQ (둘루스)", "city": "Duluth", "city_ko": "둘루스", "county": "Gwinnett", "addr": "3360 Satellite Blvd, Duluth, GA 30096"},
    {"en": "Seo Ra Beol Korean Restaurant", "ko": "서라벌 한식당", "city": "Duluth", "city_ko": "둘루스", "county": "Gwinnett", "addr": "3040 Steve Reynolds Blvd, Duluth, GA 30096"},
    {"en": "Jang Dok Dae", "ko": "장독대", "city": "Duluth", "city_ko": "둘루스", "county": "Gwinnett", "addr": "3585 Peachtree Industrial Blvd, Duluth, GA 30096"},
    {"en": "Yet Tuh Korean Restaurant", "ko": "옛터 (둘루스)", "city": "Duluth", "city_ko": "둘루스", "county": "Gwinnett", "addr": "3042 Oakcliff Rd, Doraville, GA 30340"},
    {"en": "So Kong Dong Tofu House", "ko": "소공동 순두부 (둘루스)", "city": "Duluth", "city_ko": "둘루스", "county": "Gwinnett", "addr": "2180 Pleasant Hill Rd, Duluth, GA 30096"},
    {"en": "Cho Dang Tofu House", "ko": "초당 순두부", "city": "Duluth", "city_ko": "둘루스", "county": "Gwinnett", "addr": "3525 Mall Blvd NW, Duluth, GA 30096"},
    {"en": "Myung Ga Won", "ko": "명가원", "city": "Duluth", "city_ko": "둘루스", "county": "Gwinnett", "addr": "2790 Lawrenceville-Suwanee Rd, Suwanee, GA 30024"},
    {"en": "Dae Bak Korean BBQ", "ko": "대박 코리안 BBQ", "city": "Duluth", "city_ko": "둘루스", "county": "Gwinnett", "addr": "2750 Buford Hwy, Duluth, GA 30096"},
    {"en": "Iron Age Korean Steak House", "ko": "아이언 에이지 (둘루스)", "city": "Duluth", "city_ko": "둘루스", "county": "Gwinnett", "addr": "2131 Pleasant Hill Rd, Duluth, GA 30096"},
    {"en": "Dan Moo Ji", "ko": "단무지 분식", "city": "Duluth", "city_ko": "둘루스", "county": "Gwinnett", "addr": "2550 Pleasant Hill Rd, Duluth, GA 30096"},
    {"en": "Dduk Bae Gi", "ko": "뚝배기", "city": "Duluth", "city_ko": "둘루스", "county": "Gwinnett", "addr": "2550 Pleasant Hill Rd, Duluth, GA 30096"},
    {"en": "Hanshin Pocha", "ko": "한신포차 (둘루스)", "city": "Duluth", "city_ko": "둘루스", "county": "Gwinnett", "addr": "2645 N Berkeley Lake Rd NW, Duluth, GA 30096"},
    {"en": "White Windmill Bakery & Cafe", "ko": "하얀풍차 베이커리 (둘루스)", "city": "Duluth", "city_ko": "둘루스", "county": "Gwinnett", "addr": "2550 Pleasant Hill Rd, Duluth, GA 30096"},
    {"en": "Cafe Blue", "ko": "카페 블루", "city": "Duluth", "city_ko": "둘루스", "county": "Gwinnett", "addr": "3585 Peachtree Industrial Blvd, Duluth, GA 30096"},
    {"en": "Tree Story Bakery & Cafe", "ko": "트리스토리 베이커리", "city": "Duluth", "city_ko": "둘루스", "county": "Gwinnett", "addr": "2550 Pleasant Hill Rd, Duluth, GA 30096"},
    {"en": "Bonchon Chicken Duluth", "ko": "본촌치킨 (둘루스)", "city": "Duluth", "city_ko": "둘루스", "county": "Gwinnett", "addr": "2180 Pleasant Hill Rd, Duluth, GA 30096"},
    {"en": "bb.q Chicken Duluth", "ko": "비비큐 치킨 (둘루스)", "city": "Duluth", "city_ko": "둘루스", "county": "Gwinnett", "addr": "2550 Pleasant Hill Rd, Duluth, GA 30096"},
    {"en": "Yup Dduk Duluth", "ko": "동대문 엽기떡볶이 (둘루스)", "city": "Duluth", "city_ko": "둘루스", "county": "Gwinnett", "addr": "3635 Satellite Blvd, Duluth, GA 30096"},
    {"en": "Haru Ichiban", "ko": "하루이치방", "city": "Duluth", "city_ko": "둘루스", "county": "Gwinnett", "addr": "3646 Satellite Blvd, Duluth, GA 30096"},
    {"en": "9292 Korean BBQ Suwanee", "ko": "9292 코리안 BBQ (스와니)", "city": "Suwanee", "city_ko": "스와니", "county": "Gwinnett", "addr": "2790 Lawrenceville-Suwanee Rd, Suwanee, GA 30024"},
    {"en": "Jang Su Jang Suwanee", "ko": "장수장 (스와니)", "city": "Suwanee", "city_ko": "스와니", "county": "Gwinnett", "addr": "2790 Lawrenceville-Suwanee Rd, Suwanee, GA 30024"},
    {"en": "Choong Man Chicken Suwanee", "ko": "충만치킨 (스와니)", "city": "Suwanee", "city_ko": "스와니", "county": "Gwinnett", "addr": "1291 Old Peachtree Rd NW, Suwanee, GA 30024"},
    {"en": "Tous Les Jours Suwanee", "ko": "뚜레쥬르 (스와니 H마트)", "city": "Suwanee", "city_ko": "스와니", "county": "Gwinnett", "addr": "2790 Lawrenceville-Suwanee Rd, Suwanee, GA 30024"},
    {"en": "Paris Baguette Suwanee", "ko": "파리바게뜨 (스와니)", "city": "Suwanee", "city_ko": "스와니", "county": "Gwinnett", "addr": "1291 Old Peachtree Rd NW, Suwanee, GA 30024"},
    {"en": "Pelicana Chicken Suwanee", "ko": "페리카나 치킨 (스와니)", "city": "Suwanee", "city_ko": "스와니", "county": "Gwinnett", "addr": "1291 Old Peachtree Rd NW, Suwanee, GA 30024"},
    {"en": "So Kong Dong Suwanee", "ko": "소공동 순두부 (스와니)", "city": "Suwanee", "city_ko": "스와니", "county": "Gwinnett", "addr": "2790 Lawrenceville-Suwanee Rd, Suwanee, GA 30024"},
    {"en": "White Windmill Suwanee", "ko": "하얀풍차 베이커리 (스와니)", "city": "Suwanee", "city_ko": "스와니", "county": "Gwinnett", "addr": "1291 Old Peachtree Rd NW, Suwanee, GA 30024"},
    {"en": "Noodle Story", "ko": "국수이야기", "city": "Suwanee", "city_ko": "스와니", "county": "Gwinnett", "addr": "2790 Lawrenceville-Suwanee Rd, Suwanee, GA 30024"},
    {"en": "Bonchon Chicken Suwanee", "ko": "본촌치킨 (스와니)", "city": "Suwanee", "city_ko": "스와니", "county": "Gwinnett", "addr": "3630 Peachtree Pkwy, Suwanee, GA 30024"},
    {"en": "bb.q Chicken Buford", "ko": "비비큐 치킨 (뷰포드)", "city": "Buford", "city_ko": "뷰포드", "county": "Gwinnett", "addr": "3350 Buford Dr, Buford, GA 30519"},
    {"en": "Iron Age Buford", "ko": "아이언 에이지 (몰오브조지아)", "city": "Buford", "city_ko": "뷰포드", "county": "Gwinnett", "addr": "3333 Buford Dr, Buford, GA 30519"},
    {"en": "Tous Les Jours Buford", "ko": "뚜레쥬르 (뷰포드)", "city": "Buford", "city_ko": "뷰포드", "county": "Gwinnett", "addr": "3350 Buford Dr, Buford, GA 30519"},
    {"en": "Hansel & Gretel Bakery Sugar Hill", "ko": "헨젤과 그레텔 (슈가힐)", "city": "Sugar Hill", "city_ko": "슈가힐", "county": "Gwinnett", "addr": "5019 W Broad St NE, Sugar Hill, GA 30518"},
    {"en": "H Mart Johns Creek Food Court", "ko": "H마트 존스크릭 푸드코트", "city": "Johns Creek", "city_ko": "존스크릭", "county": "Fulton", "addr": "10820 Abbotts Bridge Rd, Johns Creek, GA 30097"},
    {"en": "Paris Baguette Johns Creek", "ko": "파리바게뜨 (존스크릭)", "city": "Johns Creek", "city_ko": "존스크릭", "county": "Fulton", "addr": "10820 Abbotts Bridge Rd, Johns Creek, GA 30097"},
    {"en": "Choong Man Chicken Johns Creek", "ko": "충만치킨 (존스크릭)", "city": "Johns Creek", "city_ko": "존스크릭", "county": "Fulton", "addr": "5805 State Bridge Rd, Johns Creek, GA 30097"},
    {"en": "Bonchon Johns Creek", "ko": "본촌치킨 (존스크릭)", "city": "Johns Creek", "city_ko": "존스크릭", "county": "Fulton", "addr": "9700 Medlock Bridge Rd, Johns Creek, GA 30097"},
    {"en": "bb.q Chicken Johns Creek", "ko": "비비큐 치킨 (존스크릭)", "city": "Johns Creek", "city_ko": "존스크릭", "county": "Fulton", "addr": "10900 Medlock Bridge Rd, Johns Creek, GA 30097"},
    {"en": "White Windmill Johns Creek", "ko": "하얀풍차 베이커리 (존스크릭)", "city": "Johns Creek", "city_ko": "존스크릭", "county": "Fulton", "addr": "5805 State Bridge Rd, Johns Creek, GA 30097"},
    {"en": "Char Korean Bar & Grill", "ko": "차르 코리안 바 & 그릴", "city": "Alpharetta", "city_ko": "알파레타", "county": "Fulton", "addr": "299 N Main St, Alpharetta, GA 30009"},
    {"en": "bb.q Chicken Alpharetta", "ko": "비비큐 치킨 (알파레타)", "city": "Alpharetta", "city_ko": "알파레타", "county": "Fulton", "addr": "5230 Windward Pkwy, Alpharetta, GA 30004"},
    {"en": "Tous Les Jours Alpharetta", "ko": "뚜레쥬르 (알파레타)", "city": "Alpharetta", "city_ko": "알파레타", "county": "Fulton", "addr": "3645 Marketplace Blvd, Alpharetta, GA 30005"},
    {"en": "Cupbop Alpharetta", "ko": "컵밥 (알파레타)", "city": "Alpharetta", "city_ko": "알파레타", "county": "Fulton", "addr": "4180 Old Milton Pkwy, Alpharetta, GA 30005"},
    {"en": "Paris Baguette Cumming", "ko": "파리바게뜨 (커밍)", "city": "Cumming", "city_ko": "커밍", "county": "Forsyth", "addr": "410 Peachtree Pkwy, Cumming, GA 30041"},
    {"en": "Tous Les Jours Cumming", "ko": "뚜레쥬르 (커밍)", "city": "Cumming", "city_ko": "커밍", "county": "Forsyth", "addr": "410 Peachtree Pkwy, Cumming, GA 30041"},
    {"en": "Seoul Chikin Cumming", "ko": "서울치킨 (커밍)", "city": "Cumming", "city_ko": "커밍", "county": "Forsyth", "addr": "580 Atlanta Rd, Cumming, GA 30040"},
    {"en": "Bonchon Cumming", "ko": "본촌치킨 (커밍)", "city": "Cumming", "city_ko": "커밍", "county": "Forsyth", "addr": "410 Peachtree Pkwy, Cumming, GA 30041"},
    {"en": "K-Town BBQ Cumming", "ko": "K-타운 BBQ (커밍)", "city": "Cumming", "city_ko": "커밍", "county": "Forsyth", "addr": "2340 Atlanta Hwy, Cumming, GA 30040"},
    {"en": "Tofu House Cumming", "ko": "커밍 순두부", "city": "Cumming", "city_ko": "커밍", "county": "Forsyth", "addr": "3020 Old Atlanta Rd, Cumming, GA 30041"},
]
added_count = 0
for r in EXPANDED_KOREAN_RESTAURANTS:
    c_slug = re.sub(r"[^a-z0-9]", "", r["city"].lower())
    n_slug = re.sub(r"[^a-z0-9]", "", r["en"].lower())
    rid = f"rest-{c_slug}-{n_slug}"

    if rid in existing_ids:
        continue

    is_gwinnett = (r["county"] == "Gwinnett")
    entry = {
        "id": rid,
        "category": "restaurant",
        "category_label": "식당 위생",
        "city": r["city"],
        "city_ko": r["city_ko"],
        "county": r["county"],
        "en_name": r["en"],
        "ko_name": r["ko"],
        "address": r["addr"],
        "score_or_grade": "귀넷 보건국 조회" if is_gwinnett else "주정부 DPH 조회",
        "score_or_grade_en": "Gwinnett Health" if is_gwinnett else "GA DPH",
        "status_color": "green",
        "updated_date": "December 2026",
        "dining_metrics": {
            "history": "귀넷 카운티 보건국(GNR) 관할" if is_gwinnett else "조지아 보건부(DPH) 관할",
            "deduction": "상세 팝업 하단 공식 조회 링크 제공",
            "cos": "해당 없음",
            "repeat": "해당 없음"
        },
        "dining_metrics_en": {
            "history": "GNR Health Jurisdiction" if is_gwinnett else "GA DPH Jurisdiction",
            "deduction": "Official report link available below",
            "cos": "N/A",
            "repeat": "N/A"
        },
        "ai_summary": {
            "one_line": f"{r['city_ko']}({r['county']}) 소재 한인 주요 업소입니다. 하단 공식 조회 버튼으로 최신 위생점수를 확인하세요.",
            "detailed_report": f"• 업소명: {r['ko']} ({r['en']})\n• 위치: {r['addr']}\n• 관할 보건국: {'Gwinnett, Newton & Rockdale Health' if is_gwinnett else 'Georgia Department of Public Health'} ({r['county']} County)",
            "tip": "방문 전 하단 '보건국 공식 조회' 버튼을 누르면 최신 위생점수와 감점 내역을 바로 확인할 수 있습니다."
        },
        "ai_summary_en": {
            "one_line": f"Popular Korean dining in {r['city']} ({r['county']} County). Click Official Health Report below for the latest score.",
            "detailed_report": f"• Name: {r['en']} ({r['ko']})\n• Address: {r['addr']}\n• Jurisdiction: {'GNR Health' if is_gwinnett else 'Georgia DPH'} ({r['county']} County)",
            "tip": "Click 'Official Health Report' below to check the latest inspection score and details."
        }
    }
    current_dining.append(entry)
    existing_ids.add(rid)
    added_count += 1

with open(DINING_PATH, "w", encoding="utf-8") as f:
    json.dump(current_dining, f, ensure_ascii=False, indent=2)

with open(SAMPLE_PATH, "r", encoding="utf-8") as f:
    sample = json.load(f)

other_items = [x for x in sample if x.get("category") not in ("restaurant", "dining")]
merged = other_items + current_dining

with open(SAMPLE_PATH, "w", encoding="utf-8") as f:
    json.dump(merged, f, ensure_ascii=False, indent=2)

print(f"✅ 대폭 확충 완료! 백업 복구 {restored_count}곳 + 신규 추가 {added_count}곳 -> 총 한인 식당 {len(current_dining)}곳 (전체 {len(merged)}건)")
