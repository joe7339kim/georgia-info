import json
import os
import random
import re
from playwright.sync_api import sync_playwright

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REST_JSON = os.path.join(BASE_DIR, "data", "restaurants.json")

# 역검색으로 실제 법인명을 추적할 주요 미수집 브랜드 키워드
TARGET_KEYWORDS = [
    "파리바게트", "파리 바게뜨", "하얀풍차", "뚜레쥬르", "모짜르트",
    "소공동", "카페베네", "본본치킨", "장원정", "새벽집", "소들녘", "한국관"
]

def extract_num(addr):
    m = re.match(r"^\s*(\d+)", str(addr))
    return m.group(1) if m else ""

def main():
    with open(REST_JSON, "r", encoding="utf-8") as f:
        items = json.load(f)

    # 귀넷 카운티 미수집 항목 중 주요 브랜드 선별
    targets = []
    for r in items:
        if r.get("county", "").lower() != "gwinnett":
            continue
        if "/" in str(r.get("score_or_grade", "")):
            continue
        if any(k in r.get("ko_name", "") for k in TARGET_KEYWORDS):
            snum = extract_num(r.get("address", ""))
            if snum:
                targets.append((r["ko_name"], r["city"], snum, r["address"]))

    print(f"🔍 주요 미수집 브랜드 {len(targets)}곳의 도로명 번지 역검색 시작...")

    url = "https://" + "inspections.myhealthdepartment" + ".com/gwinnett-ga"
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            ignore_https_errors=True,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        )
        page = context.new_page()
        page.goto(url, timeout=30000, wait_until="networkidle")
        page.wait_for_timeout(2500)

        for idx, (ko_name, city, snum, full_addr) in enumerate(targets, 1):
            try:
                inp = page.get_by_placeholder("Search...").first
                inp.fill("")
                inp.fill(snum)
                page.get_by_role("button", name="Search").first.click()
                page.wait_for_timeout(random.randint(4500, 6500))

                body = page.inner_text("body")
                if "403 Forbidden" in body:
                    print("🛑 403 일시 제한 감지 -> 60초 대기 후 복구...")
                    page.wait_for_timeout(60000)
                    page.goto(url, timeout=30000, wait_until="networkidle")
                    page.wait_for_timeout(2500)
                    continue

                cards = body.split("View Inspection")
                # 해당 도시(city)에 속한 결과만 필터링 출력
                city_matches = []
                for c in cards[:-1]:
                    lines = [ln.strip() for ln in c.strip().split("\n") if ln.strip()]
                    tail = " | ".join(lines[-5:])
                    if city.lower() in tail.lower():
                        city_matches.append(tail)

                print(f"\n[{idx}/{len(targets)}] {ko_name} | 등록주소: {full_addr} (검색 번지: {snum})")
                if city_matches:
                    for m_line in city_matches:
                        print(f"   👉 후보: {m_line}")
                else:
                    print("   ❌ 동일 도시 내 번지 일치 퍼밋 없음 (농무부 GDA 관할 또는 번지 상이)")
            except Exception as e:
                print(f"⚠️ [{idx}] 조회 오류: {e}")

        browser.close()

if __name__ == "__main__":
    main()
