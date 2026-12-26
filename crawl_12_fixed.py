import json
import random
import re
from playwright.sync_api import sync_playwright
from sync_all_restaurants import (
    load_or_sync_restaurants,
    extract_num,
    is_verified_match,
    apply_score_update,
    OUT_REST_JSON,
)

TARGET_NAMES = {
    "이규 회전식 스시 & 바베큐(도라빌)", "아지카츠", "해피스모(아틀란타)",
    "코코스 스시", "스시 카시", "루비 차이나", "비비큐 치킨 쟌스크릭",
    "원미찬방", "토푸키친 순두부", "카페 리도", "진고개잔치집(도라빌)",
    "뚜레쥬르(도라빌 H-마트 내)"
}

def find_search_input(page):
    selectors = [
        'input[placeholder*="Name" i]',
        'input[placeholder*="Search" i]',
        'input[placeholder*="establishment" i]',
        'input[type="search"]',
        'input[type="text"]:visible',
    ]
    for sel in selectors:
        loc = page.locator(sel).first
        if loc.count() > 0:
            return loc
    return None

def main():
    restaurants = load_or_sync_restaurants()
    with open(OUT_REST_JSON, "w", encoding="utf-8") as f:
        json.dump(restaurants, f, ensure_ascii=False, indent=2)

    targets = [
        r for r in restaurants
        if r["ko_name"].strip() in TARGET_NAMES and "/" not in str(r.get("score_or_grade", ""))
    ]

    url = "https://" + "ga.healthinspections" + ".us/stateofgeorgia/"
    print(f"🎯 GA DPH 12건 복구 테스트 시작 (대상: {len(targets)}곳)")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            ignore_https_errors=True,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        )
        page = context.new_page()
        page.goto(url, timeout=30000, wait_until="domcontentloaded")
        page.wait_for_timeout(4000)

        inp = find_search_input(page)
        if not inp:
            print(f"❌ 검색창을 찾지 못했습니다. 현재 페이지 제목: {page.title()}")
            print(f"📄 페이지 본문 일부: {page.inner_text('body')[:300]!r}")
            browser.close()
            return

        count = 0
        for idx, item in enumerate(targets, 1):
            city, snum = item["city"], extract_num(item["address"])
            kw = re.sub(r"[^A-Za-z0-9\s&'-]", " ", str(item["search_keyword"])).strip()
            try:
                inp = find_search_input(page)
                inp.fill("")
                inp.fill(kw)
                inp.press("Enter")
                page.wait_for_timeout(random.randint(3500, 5000))

                blocks = page.inner_text("body").split("Last Inspection Score:")
                matched = False
                for b_idx in range(len(blocks) - 1):
                    header_part = blocks[b_idx][-350:]
                    score_part = blocks[b_idx + 1][:150]
                    if is_verified_match(header_part, city, snum, kw):
                        ms = re.search(r"^\s*(\d{2,3})", score_part)
                        if ms and 50 <= int(ms.group(1)) <= 100:
                            sc = int(ms.group(1))
                            gr = "A" if sc >= 90 else ("B" if sc >= 80 else "C")
                            md = re.search(r"Last Inspection Date:\s*([\d-]+)", score_part)
                            dt = md.group(1) if md else "2026"
                            apply_score_update(item, sc, gr, dt, header_part + " | " + score_part)
                            count += 1
                            matched = True
                            with open(OUT_REST_JSON, "w", encoding="utf-8") as f:
                                json.dump(restaurants, f, ensure_ascii=False, indent=2)
                            print(f"[GA {idx}/{len(targets)}] ✅ {item['ko_name']} ({city}) -> {sc} / {gr} [{dt}]")
                            break
                if not matched:
                    print(f"[GA {idx}/{len(targets)}] ⏭️ 미매칭: {item['ko_name']} ({kw})")
            except Exception as e:
                print(f"⚠️ [GA {idx}/{len(targets)}] 오류: {e}")

        browser.close()

    print(f"\n✅ 12건 복구 테스트 완료: 신규 점수 확보 {count}곳")

if __name__ == "__main__":
    main()
