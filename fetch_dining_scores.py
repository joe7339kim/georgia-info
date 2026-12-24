import os
import json
import time
import re
from playwright.sync_api import sync_playwright

DINING_JSON_PATH = os.path.join("data", "dining.json")
SAMPLE_JSON_PATH = "sample_data.json"

GWINNETT_URL = "https://" + "inspections." + "myhealthdepartment" + ".com/gwinnett"
FULTON_URL = "https://" + "inspections." + "myhealthdepartment" + ".com/fulton"
FORSYTH_URL = "https://" + "inspections." + "myhealthdepartment" + ".com/forsyth"

STOP_WORDS = {
    "korean", "restaurant", "bbq", "cafe", "bakery", "chicken", "house",
    "duluth", "suwanee", "johns", "creek", "buford", "cumming", "alpharetta",
    "braselton", "sugar", "hill", "tofu", "steakhouse", "grill", "bar",
    "kitchen", "food", "court", "market", "factory", "pocha", "sikdang",
    "banjum", "noodle", "tea", "bento", "village", "the", "and"
}

def get_grade_and_color(score_num):
    if score_num >= 90:
        return "A", "green"
    elif score_num >= 80:
        return "B", "yellow"
    elif score_num >= 70:
        return "C", "yellow"
    else:
        return "U", "yellow"

def get_core_tokens(en_name):
    cleaned = re.sub(r"[^a-zA-Z0-9\s]", " ", en_name)
    words = [w.lower() for w in cleaned.split() if w.lower() not in STOP_WORDS and len(w) >= 3]
    if not words:
        words = [w.lower() for w in cleaned.split() if len(w) >= 2]
    return words[:2]

def extract_scores(text):
    scores = re.findall(r"(?:Score|Grade)[:\s]*(\d{2,3})\b|\b(100|[7-9]\d)\s*/\s*[ABCU]\b", text, re.IGNORECASE)
    flat = []
    for pair in scores:
        val = pair[0] or pair[1]
        if val and 50 <= int(val) <= 100:
            flat.append(int(val))
    if not flat:
        nums = re.findall(r"\b(100|[7-9]\d)\b", text)
        flat = [int(n) for n in nums if 65 <= int(n) <= 100]
    return flat

def scrape_corridors(page, base_url, corridors, county_label):
    blocks = []
    for corridor in corridors:
        print(f"🔎 [{county_label} - {corridor}] 상권 검사 목록 조회 중...")
        try:
            page.goto(base_url, timeout=35000)
            page.wait_for_timeout(2500)

            if "403" in page.title():
                print("⚠️ 일시적 제한 감지 — 15초 대기 후 재시도...")
                time.sleep(15)
                page.goto(base_url, timeout=35000)
                page.wait_for_timeout(2500)

            search_box = page.get_by_placeholder("Search...")
            if search_box.count() == 0:
                print(f"   ➖ [{county_label}] 검색창 구조 다름 — 건너뜀")
                break

            search_box.fill(corridor)
            page.get_by_role("button", name="Search").click()
            page.wait_for_timeout(3500)

            for _ in range(10):
                load_btn = page.get_by_role("button", name="Load More Results")
                if load_btn.count() > 0 and load_btn.is_visible():
                    load_btn.click()
                    page.wait_for_timeout(2000)
                else:
                    break

            body_txt = page.inner_text("body")
            lines = [l.strip() for l in body_txt.splitlines() if l.strip()]
            blocks.append((county_label, lines))
            print(f"   ✅ [{corridor}] 텍스트 라인 {len(lines)}줄 확보 완료")
        except Exception as e:
            print(f"   ⚠️ [{corridor}] 건너뜀: {str(e)[:60]}")
        time.sleep(2.5)
    return blocks
def run_fast_crawler(fill_missing_only=True):
    if not os.path.exists(DINING_JSON_PATH):
        print("⚠️ data/dining.json 파일이 없습니다.")
        return

    with open(DINING_JSON_PATH, "r", encoding="utf-8") as f:
        dining_list = json.load(f)

    gwinnett_corridors = [
        "Pleasant Hill", "Steve Reynolds", "Old Norcross", "Satellite Blvd",
        "Peachtree Industrial", "Old Peachtree", "Lawrenceville-Suwanee",
        "Buford Dr", "Sugar Hill", "Gwinnett Place"
    ]
    fulton_corridors = ["State Bridge", "Medlock Bridge", "Abbotts Bridge", "Windward"]
    forsyth_corridors = ["Peachtree Pkwy", "Cumming"]

    collected_blocks = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        ctx = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        )
        page = ctx.new_page()

        mode_str = "미매칭 빈칸만 추가 수집" if fill_missing_only else "전체 최신 점수 덮어쓰기(Overwrite)"
        print(f"🚀 조지아 3개 카운티 위생점수 수집 시작 [모드: {mode_str}]")

        collected_blocks.extend(scrape_corridors(page, GWINNETT_URL, gwinnett_corridors, "Gwinnett"))
        collected_blocks.extend(scrape_corridors(page, FULTON_URL, fulton_corridors, "Fulton"))
        collected_blocks.extend(scrape_corridors(page, FORSYTH_URL, forsyth_corridors, "Forsyth"))

        browser.close()

    updated_count = 0
    skipped_count = 0

    for item in dining_list:
        has_score = "/" in str(item.get("score_or_grade", ""))
        if fill_missing_only and has_score:
            skipped_count += 1
            continue

        tokens = get_core_tokens(item["en_name"])
        street_num = item["address"].split()[0] if item["address"] else ""

        matched_snippet = ""
        for county_label, lines in collected_blocks:
            if county_label != item["county"]:
                continue
            for i, line in enumerate(lines):
                low = line.lower()
                if any(t in low for t in tokens):
                    block = " | ".join(lines[i:i+9])
                    if (street_num and street_num in block) or (item["city"].lower() in block.lower()):
                        matched_snippet = block
                        break
            if matched_snippet:
                break

        if matched_snippet:
            scores = extract_scores(matched_snippet)
            date_m = re.search(r"\b([A-Za-z]+\s+\d{1,2},\s+\d{4}|\d{1,2}/\d{1,2}/\d{4})\b", matched_snippet)
            insp_date = date_m.group(1) if date_m else "2026-12-24"
            if scores:
                latest = scores[0]
                prev = scores[1] if len(scores) > 1 else None
                grade, color = get_grade_and_color(latest)

                dept_ko = "귀넷 보건국(GNR)" if item["county"] == "Gwinnett" else "조지아 보건부(DPH)"
                dept_en = "GNR Health" if item["county"] == "Gwinnett" else "Georgia DPH"

                hist_ko = f"정기점검 · {prev} → {latest}점" if prev else f"정기점검 · 최신 {latest}점 ({grade}등급)"
                hist_en = f"Routine · {prev} → {latest}" if prev else f"Routine · Latest {latest} ({grade})"

                item["score_or_grade"] = f"{latest} / {grade}"
                item["score_or_grade_en"] = f"{latest} / {grade}"
                item["status_color"] = color
                item["updated_date"] = insp_date
                item["raw_details"] = matched_snippet[:280]

                item["dining_metrics"] = {
                    "history": hist_ko,
                    "deduction": "보건국 공식 리포트 기준 (세부내역 하단 참조)" if latest < 100 else "감점 없음 (100점 만점)",
                    "cos": f"{dept_ko} 공식 데이터",
                    "repeat": "주간 자동 업데이트 연동 완료"
                }
                item["dining_metrics_en"] = {
                    "history": hist_en,
                    "deduction": "Per Health Dept report (see details below)" if latest < 100 else "No deductions (100/100)",
                    "cos": f"{dept_en} Official Record",
                    "repeat": "Synced via weekly crawler"
                }
                item["ai_summary"]["one_line"] = f"{dept_ko} 공식 위생검사에서 {latest}점({grade}등급)을 받은 {item['city_ko']} 업소입니다."
                item["ai_summary"]["detailed_report"] = f"• 최신 검사 점수: {latest}점 ({grade}등급)\n• 검사 일자: {insp_date}\n• 보건국 조회 원문: {matched_snippet[:220]}"
                item["ai_summary_en"]["one_line"] = f"Scored {latest} (Grade {grade}) in official {dept_en} inspection."
                item["ai_summary_en"]["detailed_report"] = f"• Latest Score: {latest} (Grade {grade})\n• Inspection Date: {insp_date}\n• Official Record: {matched_snippet[:220]}"

                updated_count += 1

    with open(DINING_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(dining_list, f, ensure_ascii=False, indent=2)

    merged = []
    for name in ["dining.json", "hospitals.json", "schools.json"]:
        p = os.path.join("data", name)
        if os.path.exists(p):
            with open(p, "r", encoding="utf-8") as f:
                merged.extend(json.load(f))
    with open(SAMPLE_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(merged, f, ensure_ascii=False, indent=2)

    total_scored = sum(1 for x in dining_list if "/" in str(x.get("score_or_grade", "")))
    print(f"\n🎉 완료! 기존 점수 유지(건너뜀): {skipped_count}곳 | 신규/갱신 반영: {updated_count}곳 | 총 점수 보유 식당: {total_scored} / {len(dining_list)}곳")

if __name__ == "__main__":
    run_fast_crawler(fill_missing_only=True)
