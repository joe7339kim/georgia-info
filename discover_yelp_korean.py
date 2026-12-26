import csv
import os
import random
import re
from playwright.sync_api import sync_playwright

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MASTER_CSV = os.path.join(BASE_DIR, "raw_data", "master_restaurants.csv")
OUT_YELP_CSV = os.path.join(BASE_DIR, "raw_data", "new_candidates_yelp.csv")

# 귀넷 카운티 10개 도시 + 풀턴/포사이스 4개 도시 = 총 14개 핵심 도시
TARGET_LOCATIONS = [
    # Gwinnett County (10 cities)
    ("Duluth, GA", "Duluth", "Gwinnett"),
    ("Suwanee, GA", "Suwanee", "Gwinnett"),
    ("Buford, GA", "Buford", "Gwinnett"),
    ("Lawrenceville, GA", "Lawrenceville", "Gwinnett"),
    ("Norcross, GA", "Norcross", "Gwinnett"),
    ("Peachtree Corners, GA", "Peachtree Corners", "Gwinnett"),
    ("Sugar Hill, GA", "Sugar Hill", "Gwinnett"),
    ("Dacula, GA", "Dacula", "Gwinnett"),
    ("Lilburn, GA", "Lilburn", "Gwinnett"),
    ("Snellville, GA", "Snellville", "Gwinnett"),
    # Fulton & Forsyth County (4 cities)
    ("Johns Creek, GA", "Johns Creek", "Fulton"),
    ("Alpharetta, GA", "Alpharetta", "Fulton"),
    ("Roswell, GA", "Roswell", "Fulton"),
    ("Cumming, GA", "Cumming", "Forsyth"),
]

def norm_en(s):
    s = re.sub(r"\(.*?\)", "", str(s).lower())
    return re.sub(r"[^a-z0-9]", "", s)

def load_existing_names():
    en_set = set()
    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            n = norm_en(r.get("en_name", ""))
            if len(n) >= 4:
                en_set.add(n[:6])
    return en_set

def main():
    existing_en6 = load_existing_names()
    print(f"📚 기존 마스터 DB 382곳 인덱스 로드 완료 ({len(existing_en6)}개 패턴)")

    candidates = []
    seen = set()

    yelp_base = "/".join(["https://www" + ".yelp.com", "search"])

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 900},
        )
        page = context.new_page()

        for loc_query, city, county in TARGET_LOCATIONS:
            # 귀넷 핵심 도시(둘루스·스와니·로렌스빌·노크로스·뷰포드)는 최대 5페이지(start=40)까지 깊게 스캔
            max_start = 40 if city in ("Duluth", "Suwanee", "Lawrenceville", "Norcross", "Buford", "Johns Creek") else 20
            for start in range(0, max_start + 1, 10):
                url = f"{yelp_base}?find_desc=Korean&find_loc={loc_query.replace(' ', '+')}&start={start}"
                print(f"📡 [Yelp | {county}] {loc_query} (start={start}) 조회 중...")
                try:
                    page.goto(url, timeout=30000, wait_until="domcontentloaded")
                    page.wait_for_timeout(random.randint(3000, 5000))

                    biz_links = page.locator('a[href^="/biz/"]').all()
                    page_added = 0

                    for link in biz_links:
                        href = link.get_attribute("href") or ""
                        if "hrid=" in href or "osq=" not in href:
                            continue
                        raw_name = link.inner_text().strip()
                        clean_name = re.sub(r"^\d+\.\s*", "", raw_name).strip()
                        if not clean_name or len(clean_name) < 3 or len(clean_name) > 55:
                            continue

                        key6 = norm_en(clean_name)[:6]
                        if not key6 or key6 in existing_en6 or key6 in seen:
                            continue

                        seen.add(key6)
                        page_added += 1
                        biz_slug = href.split("?")[0]
                        candidates.append({
                            "city": city,
                            "county": county,
                            "en_name": clean_name,
                            "yelp_path": biz_slug,
                        })

                    print(f"   -> 신규 후보 {page_added}건 추출")
                    if page_added == 0 and start >= 10:
                        break
                except Exception as e:
                    print(f"⚠️ [Yelp] {loc_query} 참고: {e}")
                    break

        browser.close()

    with open(OUT_YELP_CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["city", "county", "en_name", "yelp_path"])
        writer.writeheader()
        writer.writerows(candidates)

    print(f"\n✅ 귀넷 10개 도시 포함 총 14개 핵심 도시 스캔 완료! 신규 후보 {len(candidates)}건 -> {OUT_YELP_CSV}")

if __name__ == "__main__":
    main()
