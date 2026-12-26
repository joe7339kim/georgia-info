import json
import os
import random
import re
import sys
from playwright.sync_api import sync_playwright

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_REST_JSON = os.path.join(BASE_DIR, "data", "restaurants.json")
UNMATCHED_GNR = os.path.join(BASE_DIR, "unmatched_gnr.txt")

GENERIC_WORDS = {
    "korean", "restaurant", "bbq", "bar", "grill", "house", "cafe", "bakery",
    "chicken", "tofu", "the", "and", "inc", "llc", "of", "in", "at",
    "hibachi", "chinese", "sushi", "buffet", "food", "kitchen",
    "suwanee", "duluth", "buford", "johns", "creek", "alpharetta", "doraville", "atlanta"
}

def extract_num(addr):
    m = re.match(r"^\s*(\d+)", str(addr))
    return m.group(1) if m else ""

def get_core_tokens(name):
    words = re.findall(r"[a-z0-9]+", str(name).lower())
    return [w for w in words if len(w) >= 2 and w not in GENERIC_WORDS]

def is_gnr_match(block_text, city, street_num, search_kw):
    b_low = block_text.lower()
    if city.lower() not in b_low:
        return False
    if not street_num or not re.search(rf"\b{re.escape(street_num)}\b", b_low):
        return False
    tokens = get_core_tokens(search_kw)
    if not tokens:
        return False
    b_compact = re.sub(r"[^a-z0-9]", "", b_low)
    kw_compact = "".join(tokens)
    word_match = all(re.search(rf"\b{re.escape(t)}", b_low) for t in tokens)
    compact_match = len(kw_compact) >= 4 and (kw_compact in b_compact)
    return word_match or compact_match
def main():
    limit = 30  # 기본값을 안전한 30건 단위로 설정
    for arg in sys.argv:
        if arg.startswith("--limit="):
            limit = int(arg.split("=")[1])

    with open(OUT_REST_JSON, "r", encoding="utf-8") as f:
        restaurants = json.load(f)

    targets = [
        r for r in restaurants
        if r.get("county", "").lower() == "gwinnett"
        and "조회" in str(r.get("score_or_grade", ""))
        and r.get("search_keyword")
        and get_core_tokens(r["search_keyword"])
    ]
    if limit > 0:
        targets = targets[:limit]

    print(f"🛡️ 귀넷 보건국(GNR) 안전 모드 크롤링 시작 (대상: {len(targets)}곳, 4.5~7.5초 랜덤 간격)...")

    added = 0
    unmatched = []
    portal_url = "https://" + "inspections.myhealthdepartment" + ".com/gwinnett-ga"

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(
            ignore_https_errors=True,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        )
        page = context.new_page()
        page.goto(portal_url, timeout=30000, wait_until="networkidle")
        page.wait_for_timeout(3000)

        for idx, item in enumerate(targets, 1):
            city = item["city"]
            snum = extract_num(item["address"])
            kw = re.sub(r"[^A-Za-z0-9\s&'-]", " ", str(item["search_keyword"])).strip()
            matched = False

            for attempt in range(2):
                try:
                    if "403 Forbidden" in page.inner_text("body"):
                        print(f"⏸️ [{idx}/{len(targets)}] 403 일시 제한 감지 -> 60초 대기 후 자동 복구합니다...")
                        page.wait_for_timeout(60000)
                        page.goto(portal_url, timeout=30000, wait_until="networkidle")
                        page.wait_for_timeout(3000)

                    search_input = page.get_by_placeholder("Search...").first
                    search_input.fill("")
                    search_input.fill(kw)
                    page.get_by_role("button", name="Search").first.click()
                    page.wait_for_timeout(random.randint(4500, 7500))

                    body_text = page.inner_text("body")
                    if "403 Forbidden" in body_text:
                        continue

                    cards = body_text.split("View Inspection")
                    for card in cards[:-1]:
                        chunk = card[-450:]
                        if is_gnr_match(chunk, city, snum, kw):
                            m_res = re.search(r"([A-Za-z]+\s+\d{1,2},\s+\d{4})\s*\|\s*(\d{2,3})\s*([ABCU])", chunk)
                            if m_res:
                                insp_date = m_res.group(1).strip()
                                score = int(m_res.group(2))
                                grade = m_res.group(3).strip()

                                if 50 <= score <= 100:
                                    item["score_or_grade"] = f"{score} / {grade}"
                                    item["score_or_grade_en"] = f"{score} / {grade}"
                                    item["status_color"] = "green" if score >= 90 else ("yellow" if score >= 80 else "red")
                                    item["updated_date"] = insp_date
                                    item["raw_details"] = chunk.strip()

                                    spec = item["dining_metrics"]["history"].split("·")[0].strip()
                                    item["dining_metrics"]["history"] = f"정기점검 · 최신 {score}점 ({grade}등급)"
                                    item["dining_metrics"]["deduction"] = "Gwinnett 보건국 공식 검증"
                                    item["dining_metrics_en"]["history"] = f"Latest Inspection: {score} ({grade})"
                                    item["dining_metrics_en"]["deduction"] = "Verified by Gwinnett Health Dept"

                                    phone_line = f"• 전화번호: {item['phone']}\n" if item.get("phone") else ""
                                    item["ai_summary"]["detailed_report"] = (
                                        f"• 최신 검사 점수: {score} / {grade}\n"
                                        f"• 검사 일자: {insp_date}\n"
                                        f"• 업종: {spec}\n"
                                        f"{phone_line}"
                                        f"• 등록 주소: {item['address']}"
                                    )
                                    item["ai_summary_en"]["detailed_report"] = (
                                        f"• Latest Score: {score} / {grade}\n"
                                        f"• Inspection Date: {insp_date}\n"
                                        f"• Category: {spec}\n"
                                        f"• Address: {item['address']}"
                                    )

                                    added += 1
                                    matched = True
                                    with open(OUT_REST_JSON, "w", encoding="utf-8") as f:
                                        json.dump(restaurants, f, ensure_ascii=False, indent=2)

                                    print(f"[{idx}/{len(targets)}] ✅ {item['ko_name']} ({city}) -> {score} / {grade} [{insp_date}]")
                                    break
                    break
                except Exception as e:
                    print(f"⚠️ [{idx}/{len(targets)}] 일시 지연 재시도: {e}")
                    page.wait_for_timeout(5000)

            if not matched:
                print(f"[{idx}/{len(targets)}] ⏭️ 미매칭 건너뜀: {item['ko_name']} ({kw})")
                unmatched.append(f"{item['ko_name']} | 검색어: {kw} | {city} | {item['address']}")

        browser.close()

    with open(UNMATCHED_GNR, "w", encoding="utf-8-sig") as uf:
        uf.write(f"=== 귀넷 미매칭 식당 목록 (총 {len(unmatched)}건) ===\n\n")
        uf.write("\n".join(unmatched))

    total_scored = sum(1 for r in restaurants if "/" in str(r.get("score_or_grade", "")))
    print(f"\n🎉 이번 회차 귀넷 {added}곳 추가 수집 완료! (전체 점수 공개 식당: {total_scored}곳)")

if __name__ == "__main__":
    main()
