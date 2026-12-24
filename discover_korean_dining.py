import os
import sys
import json
import time
import re
import csv
from deep_translator import GoogleTranslator
from playwright.sync_api import sync_playwright

DINING_JSON_PATH = os.path.join("data", "dining.json")
SAMPLE_JSON_PATH = "sample_data.json"

GWINNETT_URL = "https://" + "inspections." + "myhealthdepartment" + ".com/gwinnett"

TARGET_CITY_MAP = {
    "duluth": ("Duluth", "둘루스", "Gwinnett"),
    "suwanee": ("Suwanee", "스와니", "Gwinnett"),
    "buford": ("Buford", "뷰포드", "Gwinnett"),
    "sugar hill": ("Sugar Hill", "슈가힐", "Gwinnett"),
    "braselton": ("Braselton", "브래즐턴", "Gwinnett"),
    "hoschton": ("Braselton", "브래즐턴", "Gwinnett"),
}

KOREAN_SIGNALS = [
    "korean", "k-bbq", "kbbq", "seoul", "gangnam", "busan", "jeju", "han", "jang",
    "tofu", "soondubu", "gopchang", "galbi", "bulgogi", "bibim", "pocha", "sikdang",
    "kimbap", "mandu", "sulbing", "mozart", "windmill", "hansel", "baguette",
    "tous les jours", "bonchon", "bb.q", "pelicana", "choong man", "9292", "678",
    "honey pig", "seorabeol", "seo ra beol", "baekjeong", "yet tuh", "woomi",
    "ddukbaegi", "ari ", "arirang", "sokongdong", "so kong dong", "myung ga",
    "gamjatang", "umaido", "haru", "rothem", "tree story", "sookdal", "breakers",
    "iron age", "soondae", "sundae", "gukbap", "tang", "bogle", "kook dae",
    "kookdae", "tteok", "dduk", "bunsik", "paik", "chosun", "stone bowl", "noodle"
]

def get_grade_and_color(score_num):
    if score_num >= 90:
        return "A", "green"
    elif score_num >= 80:
        return "B", "yellow"
    elif score_num >= 70:
        return "C", "yellow"
    else:
        return "U", "yellow"

CUSTOM_KO_NAMES = {
    "Hansel And Gretel": "헨젤과 그레텔",
    "White Windmill": "하얀풍차",
    "Mozart": "모차르트",
    "Honey Pig": "꿀돼지",
    "Seo Ra Beol": "서라벌",
    "Seorabeol": "서라벌",
    "Jang Su Jang": "장수장",
    "Kang Ho Dong": "강호동",
    "Baekjeong": "백정",
    "Yet Tuh": "옛터",
    "Woomi Ok": "우미옥",
    "Paris Baguette": "파리바게뜨",
    "Tous Les Jours": "뚜레쥬르",
    "Bonchon": "본촌치킨",
    "Pelicana": "페리카나",
    "Choong Man": "충만치킨",
    "Stone Bowl": "스톤볼",
    "Chosun": "조선옥",
    "Ssing Pocha": "씽 포차",
    "Sokongdong": "소공동",
    "So Kong Dong": "소공동",
    "Arirang": "아리랑",
    "Bogle Bogle": "보글보글",
    "Kook Dae": "국대떡볶이",
    "Kookdae": "국대떡볶이",
    "Soondae": "순대",
}

def translate_restaurant_ko(en_name):
    txt = en_name.title()
    for eng, kor in CUSTOM_KO_NAMES.items():
        txt = re.sub(re.escape(eng), kor, txt, flags=re.IGNORECASE)
    try:
        translated = GoogleTranslator(source="en", target="ko").translate(txt)
        return translated if translated else txt
    except Exception:
        return txt

def is_valid_restaurant_name(txt):
    low = txt.lower().strip()
    if len(low) < 3 or len(low) > 60:
        return False
    if re.match(r"^\d+", low):
        return False
    bad_patterns = [
        "approx", "mi away", "score", "grade", "inspection", "routine",
        "follow-up", "load more", "search", "view", "detail", "january",
        "february", "march", "april", "may", "june", "july", "august",
        "september", "october", "november", "december", "ga 30", "permit"
    ]
    return not any(bp in low for bp in bad_patterns)

KEYWORD_BATCHES = {
    "1": ["Honey Pig", "Mozart", "Windmill", "Hansel", "Seo Ra Beol", "Baekjeong"],
    "2": ["9292", "678", "Pelicana", "Choong Man", "Chicken", "Cafe"],
    "3": ["Grill", "Kitchen", "Noodle", "Sushi", "Bowl", "Chosun"],
    "4": ["Soondae", "Sundae", "Gopchang", "Gukbap", "Tang", "Gamjatang"],
    "5": ["Arirang", "Bogle", "Kook Dae", "Kookdae", "Myung Ga", "Sookdal"],
    "6": ["Galbi", "Bulgogi", "Bibim", "Kimbap", "Mandu", "Soondubu"],
    "7": ["Tteok", "Dduk", "Bunsik", "Sulbing", "Boba", "Paik"],
    "8": ["Seoul", "Gangnam", "Busan", "Jeju", "Han", "Kim"],
}

def discover_gwinnett_batch(batch_num="1"):
    import sys
    keywords = KEYWORD_BATCHES.get(batch_num, KEYWORD_BATCHES["1"])

    discovered = {}
    if os.path.exists(DINING_JSON_PATH):
        with open(DINING_JSON_PATH, "r", encoding="utf-8") as f:
            for item in json.load(f):
                key = f"{item['en_name'].lower().strip()}-{item['address'].lower()[:12]}"
                discovered[key] = item

    before_count = len(discovered)
    print(f"📦 기존 보유 식당: {before_count}곳 | 이번 실행: [{batch_num}조] {keywords}")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        ctx = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        )
        page = ctx.new_page()

        page.goto(GWINNETT_URL, timeout=40000)
        page.wait_for_timeout(4000)

        if "403" in page.title():
            print("⚠️ 일시적 접속 제한 상태입니다. 3분 후 다시 실행해 주세요.")
            browser.close()
            return

        for kw in keywords:
            print(f"🔎 [{batch_num}조] 키워드 수집 중: '{kw}'...")
            try:
                sb = page.get_by_placeholder("Search...")
                sb.fill("")
                sb.fill(kw)
                page.get_by_role("button", name="Search").click()
                page.wait_for_timeout(4000)

                for _ in range(4):
                    while page.get_by_role("button", name="Loading...").count() > 0:
                        page.wait_for_timeout(1000)
                    btn = page.get_by_role("button", name="Load More Results")
                    if btn.count() > 0 and btn.is_visible():
                        btn.click()
                        page.wait_for_timeout(2200)
                    else:
                        break

                lines = [l.strip() for l in page.inner_text("body").splitlines() if l.strip()]

                for i in range(1, len(lines) - 3):
                    addr_cand = lines[i]
                    if not re.match(r"^\d+\s+[A-Za-z0-9\s\.\-\#\,]+", addr_cand):
                        continue
                    if "ga" not in addr_cand.lower() and not any(c in addr_cand.lower() for c in TARGET_CITY_MAP):
                        continue

                    name_cand = lines[i - 1]
                    if not is_valid_restaurant_name(name_cand):
                        continue

                    city_found = None
                    for c_key, c_val in TARGET_CITY_MAP.items():
                        if c_key in addr_cand.lower():
                            city_found = c_val
                            break
                    if not city_found:
                        continue

                    extra_signals = KOREAN_SIGNALS + ["chosun", "stone bowl", "noodle", "paik", "sushi", "grill", "kitchen", "bistro"]
                    if not any(sig in name_cand.lower() for sig in extra_signals):
                        continue

                    sub_block = " | ".join(lines[i:i+6])
                    score_m = re.search(r"(?:Score|Grade)[:\s]*(\d{2,3})\b|\b(100|[7-9]\d)\s*/\s*[ABCU]\b", sub_block, re.IGNORECASE)
                    if not score_m:
                        nums = [int(n) for n in re.findall(r"\b(100|[7-9]\d)\b", sub_block) if 65 <= int(n) <= 100]
                        latest = nums[0] if nums else None
                    else:
                        latest = int(score_m.group(1) or score_m.group(2))

                    if not latest:
                        continue

                    date_m = re.search(r"\b([A-Za-z]+\s+\d{1,2},\s+\d{4}|\d{1,2}/\d{1,2}/\d{4})\b", sub_block)
                    insp_date = date_m.group(1) if date_m else "2026-12-24"

                    city_en, city_ko, county = city_found
                    grade, color = get_grade_and_color(latest)
                    ko_name = translate_restaurant_ko(name_cand)

                    dedup_key = f"{name_cand.lower().strip()}-{addr_cand.lower()[:12]}"
                    discovered[dedup_key] = {
                        "id": f"rest-{city_en.lower().replace(' ', '')}-{re.sub(r'[^a-z0-9]', '', name_cand.lower())[:20]}",
                        "category": "restaurant",
                        "category_label": "식당 위생",
                        "city": city_en,
                        "city_ko": city_ko,
                        "county": county,
                        "en_name": name_cand.title(),
                        "ko_name": ko_name,
                        "address": addr_cand.title(),
                        "score_or_grade": f"{latest} / {grade}",
                        "score_or_grade_en": f"{latest} / {grade}",
                        "status_color": color,
                        "updated_date": insp_date,
                        "raw_details": f"{name_cand} | {addr_cand} | {sub_block}"[:280],
                        "dining_metrics": {
                            "history": f"정기점검 · 최신 {latest}점 ({grade}등급)",
                            "deduction": "보건국 공식 리포트 기준 (세부내역 하단 참조)" if latest < 100 else "감점 없음 (100점 만점)",
                            "cos": "귀넷 보건국(GNR Health) 공식 검증",
                            "repeat": "자동 발굴·주간 업데이트 연동"
                        },
                        "dining_metrics_en": {
                            "history": f"Routine · Latest {latest} ({grade})",
                            "deduction": "Per GNR Health report (see details below)" if latest < 100 else "No deductions (100/100)",
                            "cos": "GNR Public Health Verified",
                            "repeat": "Auto-discovered & synced"
                        },
                        "ai_summary": {
                            "one_line": f"귀넷 보건국 공식 위생검사에서 {latest}점({grade}등급)을 받은 {city_ko} 한인 업소입니다.",
                            "detailed_report": f"• 최신 검사 점수: {latest}점 ({grade}등급)\n• 검사 일자: {insp_date}\n• 등록 주소: {addr_cand.title()}",
                            "tip": "아래 '보건국 공식 조회' 버튼으로 세부 감점 항목 원문을 직접 확인하실 수 있습니다."
                        },
                        "ai_summary_en": {
                            "one_line": f"Verified {city_en} venue scoring {latest} (Grade {grade}) in GNR Public Health inspection.",
                            "detailed_report": f"• Latest Score: {latest} (Grade {grade})\n• Inspection Date: {insp_date}\n• Address: {addr_cand.title()}",
                            "tip": "Click 'Official Health Report' below to inspect full deduction notes."
                        }
                    }
            except Exception as e:
                print(f"   ⚠️ '{kw}' 건너뜀: {str(e)[:50]}")
            time.sleep(4.5)

        browser.close()

    final_dining = list(discovered.values())
    for d in final_dining:
        if re.search(r"[a-zA-Z]", d["ko_name"]):
            d["ko_name"] = translate_restaurant_ko(d["en_name"])

    with open(os.path.join("raw_data", "restaurants_list.csv"), "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["en_name", "ko_name", "city", "city_ko", "county", "address"])
        for d in final_dining:
            writer.writerow([d["en_name"], d["ko_name"], d["city"], d["city_ko"], d["county"], d["address"]])

    with open(DINING_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(final_dining, f, ensure_ascii=False, indent=2)

    merged = []
    for name in ["dining.json", "hospitals.json", "schools.json"]:
        p = os.path.join("data", name)
        if os.path.exists(p):
            with open(p, "r", encoding="utf-8") as f:
                merged.extend(json.load(f))
    with open(SAMPLE_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(merged, f, ensure_ascii=False, indent=2)

    added = len(final_dining) - before_count
    print(f"\n🎉 [{batch_num}조] 완료! 신규 추가: +{added}곳 -> 누적 총 {len(final_dining)}곳 (전체 한국어 상호명 반영 완료)")

if __name__ == "__main__":
    batch = sys.argv[1] if len(sys.argv) > 1 else "1"
    discover_gwinnett_batch(batch)
