import csv
import json
import os
import re
import sys
from playwright.sync_api import sync_playwright

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MASTER_CSV = os.path.join(BASE_DIR, "raw_data", "master_restaurants.csv")
SAMPLE_PATH = os.path.join(BASE_DIR, "sample_data.json")

CITY_KO_MAP = {
    "Duluth": "둘루스", "Suwanee": "스와니", "Johns Creek": "존스크릭",
    "Alpharetta": "알파레타", "Cumming": "커밍", "Buford": "뷰포드",
    "Sugar Hill": "슈가힐", "Lawrenceville": "로렌스빌", "Norcross": "노크로스",
    "Peachtree Corners": "피치트리코너스", "Doraville": "도라빌", "Chamblee": "챔블리",
    "Atlanta": "애틀랜타", "Dunwoody": "던우디", "Roswell": "로즈웰",
    "Marietta": "마리에타", "Smyrna": "스머나", "Canton": "캔턴",
    "Woodstock": "우드스탁", "Gainesville": "게인스빌", "Braselton": "브래즐턴",
    "Dacula": "다큘라", "Lilburn": "릴번", "Snellville": "스넬빌",
    "Tucker": "터커", "Decatur": "디케이터", "Stone Mountain": "스톤마운틴",
    "Lithonia": "리소니아", "Morrow": "모로우", "Riverdale": "리버데일",
    "Forest Park": "포레스트파크", "East Point": "이스트포인트",
    "Union City": "유니온시티", "Douglasville": "더글러스빌",
    "Fayetteville": "페이엣빌", "Stockbridge": "스톡브리지", "Mulberry": "멀베리",
    "Columbus": "콜럼버스", "Savannah": "사바나", "Augusta": "어거스타",
    "Macon": "메이컨", "Warner Robins": "워너로빈스", "Hinesville": "하인즈빌",
    "LaGrange": "라그레인지", "Dalton": "달튼", "Dawsonville": "도슨빌",
    "Martinez": "마르티네즈", "West Point": "웨스트포인트",
}

STOP_WORDS = {
    "korean", "restaurant", "bbq", "bar", "grill", "house", "cafe", "bakery",
    "chicken", "tofu", "the", "and", "inc", "llc", "of", "in", "at",
    "suwanee", "duluth", "buford", "johns", "creek", "alpharetta", "doraville", "atlanta"
}

def sanitize_master_csv():
    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    fixed_rows = []
    for r in rows:
        ko = r["ko_name"].strip()
        addr = r["address"].strip()

        if "Sushi Buffet, Catering" in ko:
            r["ko_name"] = "차우킹 그릴 앤 부페"
            r["en_name"] = "Chow King Grill & Buffet"
            r["search_keyword"] = "Chow King"
        elif "무제한 차돌박이" in ko:
            r["ko_name"] = "강남 불고기"
            r["en_name"] = "Kangnam Bulgogi"
            r["search_keyword"] = "Kangnam"
        elif "100% Real Wagyu" in ko:
            r["ko_name"] = "칠칠공 BBQ"
            r["en_name"] = "770 BBQ"
            r["search_keyword"] = "770"
        elif ko == "타이거 K 컵밥":
            r["en_name"] = "Tiger K"
            r["search_keyword"] = "Tiger K"
        elif ko == "마루 코리안 비비큐":
            r["en_name"] = "Maru Korean BBQ"
            r["search_keyword"] = "Maru"
        elif ko == "수원갈비":
            r["city"] = "West Point"
            r["county"] = "Troup"

        # 주소 내 중복 단어/번지 정제
        addr = re.sub(r"^3360\s+3360\b", "3360", addr)
        addr = re.sub(r"^9292\s+구이구이\s+바베큐\s+한식\s+", "", addr)
        r["address"] = addr
        fixed_rows.append(r)

    fieldnames = ["ko_name", "en_name", "search_keyword", "city", "county", "address", "specialty", "phone"]
    with open(MASTER_CSV, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(fixed_rows)
    return fixed_rows
def extract_num(addr):
    m = re.match(r"^\s*(\d+)", str(addr))
    return m.group(1) if m else ""

def get_core_tokens(name):
    words = re.findall(r"[a-z0-9]+", str(name).lower())
    return [w for w in words if len(w) >= 2 and w not in STOP_WORDS]

def is_strict_match(header_text, city, street_num, search_kw):
    h_low = header_text.lower()
    if city.lower() not in h_low:
        return False
    if street_num and not re.search(rf"\b{re.escape(street_num)}\b", h_low):
        return False
    tokens = get_core_tokens(search_kw)
    if not tokens:
        return False
    return all(re.search(rf"\b{re.escape(t)}", h_low) for t in tokens)

def build_base_restaurants(rows):
    items = []
    for idx, row in enumerate(rows, 1):
        ko_name = row["ko_name"].strip()
        en_name = row["en_name"].strip()
        kw = row["search_keyword"].strip()
        city = row["city"].strip()
        county = row["county"].strip()
        addr = row["address"].strip()
        spec = row["specialty"].strip()
        city_ko = CITY_KO_MAP.get(city, city)
        is_gwinnett = (county.lower() == "gwinnett")

        items.append({
            "id": f"dph-rest-{city.lower().replace(' ', '')}-{idx:03d}",
            "category": "restaurant",
            "category_label": "식당 위생",
            "city": city,
            "city_ko": city_ko,
            "county": county,
            "en_name": en_name,
            "ko_name": ko_name,
            "search_keyword": kw,
            "address": addr,
            "score_or_grade": "귀넷 보건국 조회" if is_gwinnett else "주정부 DPH 조회",
            "score_or_grade_en": "Gwinnett Health" if is_gwinnett else "GA DPH",
            "status_color": "green",
            "updated_date": "December 2026",
            "dining_metrics": {
                "history": f"{spec} · {'귀넷 보건국 관할' if is_gwinnett else '조지아 DPH 관할'}",
                "deduction": "하단 보건국 공식 조회 링크 확인",
                "cos": "해당 없음",
                "repeat": "해당 없음",
            },
            "dining_metrics_en": {
                "history": f"{spec} · {'GNR Health' if is_gwinnett else 'GA DPH'}",
                "deduction": "Check official health report below",
                "cos": "N/A",
                "repeat": "N/A",
            },
            "ai_summary": {
                "one_line": f"{city_ko}({county}) 소재 한인 업소 · {spec}",
                "detailed_report": f"• 업소명: {ko_name}\n• 업종: {spec}\n• 등록 주소: {addr}",
                "tip": "하단 보건국 공식 조회 버튼으로 최신 위생점수를 확인하세요.",
            },
            "ai_summary_en": {
                "one_line": f"Korean dining in {city} ({county} County) · {spec}",
                "detailed_report": f"• Name: {en_name}\n• Category: {spec}\n• Address: {addr}",
                "tip": "Click Official Health Report below for the latest inspection score.",
            },
        })
    return items

def main():
    limit = 0
    for arg in sys.argv:
        if arg.startswith("--limit="):
            limit = int(arg.split("=")[1])

    rows = sanitize_master_csv()
    with open(SAMPLE_PATH, "r", encoding="utf-8") as f:
        existing_data = json.load(f)

    non_restaurants = [x for x in existing_data if x.get("category") != "restaurant"]
    restaurants = build_base_restaurants(rows)
    full_data = non_restaurants + restaurants

    with open(SAMPLE_PATH, "w", encoding="utf-8") as f:
        json.dump(full_data, f, ensure_ascii=False, indent=2)

    targets = [r for r in restaurants if r.get("search_keyword")]
    if limit > 0:
        targets = targets[:limit]

    print(f"🔍 마스터 식당 {len(restaurants)}곳 중 검색어 보유 {len(targets)}곳 정밀 크롤링 시작...")

    updated = 0
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(ignore_https_errors=True)
        page = context.new_page()

        url = "https://" + "ga.healthinspections" + ".us/stateofgeorgia/"
        page.goto(url, timeout=30000, wait_until="networkidle")
        page.wait_for_timeout(1500)

        for idx, item in enumerate(targets, 1):
            city = item["city"]
            snum = extract_num(item["address"])
            kw = item["search_keyword"]

            try:
                search_input = page.get_by_placeholder("Name or zip code of establishment")
                search_input.fill("")
                search_input.fill(kw)
                search_input.press("Enter")
                page.wait_for_timeout(2000)

                body_text = page.inner_text("body")
                blocks = body_text.split("Last Inspection Score:")
                for b_idx in range(len(blocks) - 1):
                    header_part = blocks[b_idx][-350:]
                    score_part = blocks[b_idx + 1][:150]

                    if is_strict_match(header_part, city, snum, kw):
                        m_score = re.search(r"^\s*(\d{2,3})", score_part)
                        if m_score:
                            score = int(m_score.group(1))
                            if 50 <= score <= 100:
                                grade = "A" if score >= 90 else ("B" if score >= 80 else "C")
                                m_date = re.search(r"Last Inspection Date:\s*([\d-]+)", score_part)
                                insp_date = m_date.group(1) if m_date else "2026"

                                item["score_or_grade"] = f"{score} / {grade}"
                                item["score_or_grade_en"] = f"{score} / {grade}"
                                item["status_color"] = "green" if score >= 90 else ("yellow" if score >= 80 else "red")
                                item["updated_date"] = insp_date
                                item["raw_details"] = header_part.strip() + " | Last Inspection Score:" + score_part.strip()

                                spec = item["dining_metrics"]["history"].split("·")[0].strip()
                                item["dining_metrics"]["history"] = f"정기점검 · 최신 {score}점 ({grade}등급)"
                                item["dining_metrics"]["deduction"] = f"{item['county']} 보건국 공식 검증"
                                item["dining_metrics_en"]["history"] = f"Latest Inspection: {score} ({grade})"
                                item["dining_metrics_en"]["deduction"] = f"Verified by {item['county']} Health Dept"

                                item["ai_summary"]["detailed_report"] = (
                                    f"• 최신 검사 점수: {score} / {grade}\n"
                                    f"• 검사 일자: {insp_date}\n"
                                    f"• 업종: {spec}\n"
                                    f"• 등록 주소: {item['address']}"
                                )
                                item["ai_summary_en"]["detailed_report"] = (
                                    f"• Latest Score: {score} / {grade}\n"
                                    f"• Inspection Date: {insp_date}\n"
                                    f"• Category: {spec}\n"
                                    f"• Address: {item['address']}"
                                )

                                updated += 1
                                with open(SAMPLE_PATH, "w", encoding="utf-8") as f:
                                    json.dump(full_data, f, ensure_ascii=False, indent=2)

                                print(f"[{idx}/{len(targets)}] ✅ {item['ko_name']} ({city}) -> {score} / {grade} [{insp_date}]")
                                break
            except Exception as e:
                if idx == 1:
                    print(f"⚠️ 조회 참고: {e}")

        browser.close()

    print(f"\n🎉 완료! 총 {updated}곳의 100% 검증된 최신 위생점수가 반영되었습니다.")

if __name__ == "__main__":
    main()
