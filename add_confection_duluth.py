import csv
import json
import os
import re
from playwright.sync_api import sync_playwright

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MASTER_CSV = os.path.join(BASE_DIR, "raw_data", "master_restaurants.csv")
REST_JSON = os.path.join(BASE_DIR, "data", "restaurants.json")

DULUTH_BRANCH = {
    "ko_name": "컨펙션 베이커리 & 카페 (둘루스점)",
    "en_name": "Confections Bakery & Cafe - Duluth",
    "search_keyword": "Confections",
    "city": "Duluth",
    "city_ko": "둘루스",
    "county": "Gwinnett",
    "address": "3330 Satellite Blvd NW #2, Duluth, GA 30096",
    "specialty": "제과점 · 카페",
    "phone": "",
}

def main():
    with open(REST_JSON, "r", encoding="utf-8") as f:
        items = json.load(f)
    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    # 1. 둘루스점 추가 (중복 방지)
    if not any(x["ko_name"].strip() == DULUTH_BRANCH["ko_name"] for x in items):
        items.append({
            "id": f"dph-rest-duluth-{len(items)+1:03d}",
            "category": "restaurant",
            "category_label": "식당 위생",
            "city": DULUTH_BRANCH["city"],
            "city_ko": DULUTH_BRANCH["city_ko"],
            "county": DULUTH_BRANCH["county"],
            "en_name": DULUTH_BRANCH["en_name"],
            "ko_name": DULUTH_BRANCH["ko_name"],
            "search_keyword": DULUTH_BRANCH["search_keyword"],
            "phone": "",
            "address": DULUTH_BRANCH["address"],
            "score_or_grade": "귀넷 보건국 조회",
            "score_or_grade_en": "Gwinnett Health",
            "status_color": "green",
            "updated_date": "2026-12-25",
            "dining_metrics": {
                "history": "제과점 · 카페 · 귀넷 보건국 관할",
                "deduction": "하단 보건국 공식 조회 링크 확인",
                "cos": "해당 없음",
                "repeat": "해당 없음",
            },
            "dining_metrics_en": {
                "history": "Bakery & Cafe · GNR Health",
                "deduction": "Check official health report below",
                "cos": "N/A",
                "repeat": "N/A",
            },
            "ai_summary": {
                "one_line": "둘루스(Gwinnett) 소재 한인 업소 · 제과점 · 카페",
                "detailed_report": f"• 업소명: {DULUTH_BRANCH['ko_name']}\n• 업종: 제과점 · 카페\n• 등록 주소: {DULUTH_BRANCH['address']}",
                "tip": "하단 보건국 공식 조회 버튼으로 최신 위생점수를 확인하세요.",
            },
            "ai_summary_en": {
                "one_line": "Korean bakery & cafe in Duluth (Gwinnett County) · Bakery & Cafe",
                "detailed_report": f"• Name: {DULUTH_BRANCH['en_name']}\n• Category: Bakery & Cafe\n• Address: {DULUTH_BRANCH['address']}",
                "tip": "Click Official Health Report below for the latest inspection score.",
            },
        })
        rows.append({
            "ko_name": DULUTH_BRANCH["ko_name"],
            "en_name": DULUTH_BRANCH["en_name"],
            "search_keyword": DULUTH_BRANCH["search_keyword"],
            "city": DULUTH_BRANCH["city"],
            "county": DULUTH_BRANCH["county"],
            "address": DULUTH_BRANCH["address"],
            "specialty": DULUTH_BRANCH["specialty"],
            "phone": "",
        })

        for idx, x in enumerate(items, 1):
            x["id"] = f"dph-rest-{x['city'].lower().replace(' ', '')}-{idx:03d}"

        with open(REST_JSON, "w", encoding="utf-8") as f:
            json.dump(items, f, ensure_ascii=False, indent=2)

        fieldnames = ["ko_name", "en_name", "search_keyword", "city", "county", "address", "specialty", "phone"]
        with open(MASTER_CSV, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fieldnames)
            w.writeheader()
            w.writerows(rows)

    print(f"✅ 둘루스점 추가 완료! (총 식당: {len(items)}곳 / CSV: {len(rows)}행)")

    # 2. 3개 지점 번지(8020, 80, 3330)로 귀넷 보건국 숨은 법인명 최종 확인
    url = "https://" + "inspections.myhealthdepartment" + ".com/gwinnett-ga"
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            ignore_https_errors=True,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        )
        page = context.new_page()
        page.goto(url, timeout=30000, wait_until="networkidle")
        page.wait_for_timeout(2000)

        for label, snum, city in [("존스크릭점", "8020", "Suwanee"), ("스와니점", "80", "Suwanee"), ("둘루스점", "3330", "Duluth")]:
            inp = page.get_by_placeholder("Search...").first
            inp.fill("")
            inp.fill(snum)
            page.get_by_role("button", name="Search").first.click()
            page.wait_for_timeout(4500)

            cards = page.inner_text("body").split("View Inspection")
            hits = []
            for c in cards[:-1]:
                lines = [ln.strip() for ln in c.strip().split("\n") if ln.strip()]
                tail = " | ".join(lines[-5:])
                if city.lower() in tail.lower() and re.search(rf"\b{snum}\b", tail):
                    hits.append(tail)
            print(f"\n🔍 [{label}] 번지({snum}) 역검색 결과 ({len(hits)}건):")
            for h in hits:
                print("  👉", h)

        browser.close()

if __name__ == "__main__":
    main()
