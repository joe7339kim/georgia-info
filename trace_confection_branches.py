import csv
from datetime import datetime
import json
import os
import re
from playwright.sync_api import sync_playwright

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MASTER_CSV = os.path.join(BASE_DIR, "raw_data", "master_restaurants.csv")
REST_JSON = os.path.join(BASE_DIR, "data", "restaurants.json")

MANUAL_BRANCHES = [
    {
        "ko_name": "컨펙션 베이커리 & 카페 (존스크릭점)",
        "en_name": "Confections Bakery & Cafe - Johns Creek",
        "search_keyword": "Confections",
        "city": "Suwanee",
        "city_ko": "스와니",
        "county": "Gwinnett",
        "address": "8020 McGinnis Ferry Rd Ste 110, Suwanee, GA 30024",
        "snum": "8020",
    },
    {
        "ko_name": "컨펙션 베이커리 & 카페 (스와니점)",
        "en_name": "Confections Bakery & Cafe - Suwanee",
        "search_keyword": "Confections",
        "city": "Suwanee",
        "city_ko": "스와니",
        "county": "Gwinnett",
        "address": "80 Horizon Dr Ste 502, Suwanee, GA 30024",
        "snum": "80",
    },
]

def main():
    gnr_hits = []
    ga_hits = []

    print("🔍 'Confections' 키워드로 귀넷(GNR) + 주정부(GA) 전 지점 역검색 시작...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            ignore_https_errors=True,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        )
        page = context.new_page()

        # 1. 귀넷 보건국(GNR) 검색
        gnr_url = "https://" + "inspections.myhealthdepartment" + ".com/gwinnett-ga"
        page.goto(gnr_url, timeout=30000, wait_until="networkidle")
        page.wait_for_timeout(2000)

        inp = page.get_by_placeholder("Search...").first
        inp.fill("Confections")
        page.get_by_role("button", name="Search").first.click()
        page.wait_for_timeout(4500)

        cards = page.inner_text("body").split("View Inspection")
        print(f"\n📌 [귀넷 보건국 GNR] 'Confections' 검색 결과 ({max(0, len(cards)-1)}건):")
        for c in cards[:-1]:
            chunk = c[-500:]
            lines = [ln.strip() for ln in chunk.strip().split("\n") if ln.strip()]
            tail = " | ".join(lines[-5:])
            print("  👉", tail)
            m = re.search(r"([A-Za-z]+\s+\d{1,2},\s+\d{4})\s*\|\s*(\d{2,3})\s*([ABCU])", tail)
            if m:
                dt_iso = datetime.strptime(m.group(1), "%B %d, %Y").strftime("%Y-%m-%d")
                gnr_hits.append({
                    "raw": tail,
                    "score": int(m.group(2)),
                    "grade": m.group(3),
                    "date": dt_iso,
                })

        # 2. 조지아 주정부(GA DPH) 검색 (타 카운티 지점 확인)
        ga_url = "https://" + "ga.healthinspections" + ".us/stateofgeorgia/"
        page.goto(ga_url, timeout=30000, wait_until="networkidle")
        page.wait_for_timeout(2000)

        ga_inp = page.get_by_placeholder("Name or zip code of establishment")
        ga_inp.fill("Confections")
        ga_inp.press("Enter")
        page.wait_for_timeout(4000)

        blocks = page.inner_text("body").split("Last Inspection Score:")
        print(f"\n📌 [조지아 주정부 GA DPH] 'Confections' 검색 결과 ({max(0, len(blocks)-1)}건):")
        for b_idx in range(len(blocks) - 1):
            head = " | ".join([ln.strip() for ln in blocks[b_idx][-300:].split("\n") if ln.strip()][-3:])
            tail = " | ".join([ln.strip() for ln in blocks[b_idx + 1][:120].split("\n") if ln.strip()][:2])
            print(f"  👉 {head} | Score: {tail}")
            ga_hits.append(f"{head} | {tail}")

        browser.close()

    # 3. data/restaurants.json 및 master_restaurants.csv 표준 포맷 병합
    with open(REST_JSON, "r", encoding="utf-8") as f:
        items = json.load(f)
    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    # 기존 '컨펙션' 항목이 있다면 중복 방지를 위해 제거 후 최신 표준 포맷으로 추가
    items = [x for x in items if "컨펙션" not in x.get("ko_name", "")]
    rows = [r for r in rows if "컨펙션" not in r.get("ko_name", "")]

    for br in MANUAL_BRANCHES:
        hit = next((h for h in gnr_hits if re.search(rf"\b{br['snum']}\b", h["raw"])), None)
        if hit:
            sc, gr, dt, raw = hit["score"], hit["grade"], hit["date"], hit["raw"]
            score_str = f"{sc} / {gr}"
            status_color = "green" if sc >= 90 else ("yellow" if sc >= 80 else "red")
            hist_ko = f"정기점검 · 최신 {sc}점 ({gr}등급)"
            ded_ko = "Gwinnett 보건국 공식 검증"
            hist_en = f"Latest Inspection: {sc} ({gr})"
            ded_en = "Verified by Gwinnett Health Dept"
            rep_ko = f"• 최신 검사 점수: {sc} / {gr}\n• 검사 일자: {dt}\n• 업종: 제과점 · 카페\n• 등록 주소: {br['address']}"
            rep_en = f"• Latest Score: {sc} / {gr}\n• Inspection Date: {dt}\n• Category: Bakery & Cafe\n• Address: {br['address']}"
        else:
            dt = "2026-12-24"
            raw = ""
            score_str = "귀넷 보건국 조회"
            status_color = "green"
            hist_ko = "제과점 · 카페 · 귀넷 보건국 관할"
            ded_ko = "하단 보건국 공식 조회 링크 확인"
            hist_en = "Bakery & Cafe · GNR Health"
            ded_en = "Check official health report below"
            rep_ko = f"• 업소명: {br['ko_name']}\n• 업종: 제과점 · 카페\n• 등록 주소: {br['address']}"
            rep_en = f"• Name: {br['en_name']}\n• Category: Bakery & Cafe\n• Address: {br['address']}"

        obj = {
            "id": f"dph-rest-suwanee-{len(items)+1:03d}",
            "category": "restaurant",
            "category_label": "식당 위생",
            "city": br["city"],
            "city_ko": br["city_ko"],
            "county": br["county"],
            "en_name": br["en_name"],
            "ko_name": br["ko_name"],
            "search_keyword": br["search_keyword"],
            "phone": "",
            "address": br["address"],
            "score_or_grade": score_str,
            "score_or_grade_en": score_str if hit else "Gwinnett Health",
            "status_color": status_color,
            "updated_date": dt,
            "dining_metrics": {
                "history": hist_ko,
                "deduction": ded_ko,
                "cos": "해당 없음",
                "repeat": "해당 없음",
            },
            "dining_metrics_en": {
                "history": hist_en,
                "deduction": ded_en,
                "cos": "N/A",
                "repeat": "N/A",
            },
            "ai_summary": {
                "one_line": f"스와니(Gwinnett) 소재 한인 업소 · 제과점 · 카페",
                "detailed_report": rep_ko,
                "tip": "하단 보건국 공식 조회 버튼으로 최신 위생점수를 확인하세요.",
            },
            "ai_summary_en": {
                "one_line": "Korean bakery & cafe in Suwanee (Gwinnett County) · Bakery & Cafe",
                "detailed_report": rep_en,
                "tip": "Click Official Health Report below for the latest inspection score.",
            },
        }
        if raw:
            obj["raw_details"] = raw
        items.append(obj)

        rows.append({
            "ko_name": br["ko_name"],
            "en_name": br["en_name"],
            "search_keyword": br["search_keyword"],
            "city": br["city"],
            "county": br["county"],
            "address": br["address"],
            "specialty": "제과점 · 카페",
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

    scored = sum(1 for x in items if "/" in str(x.get("score_or_grade", "")))
    print(f"\n✅ 컨펙션 베이커리 & 카페 2개 지점 복원 및 표준 포맷 병합 완료!")
    print(f"📊 최종 총 식당: {len(items)}곳 (공식 위생점수 확보: {scored}곳)")

if __name__ == "__main__":
    main()
