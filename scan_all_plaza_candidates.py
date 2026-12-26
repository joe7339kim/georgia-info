from datetime import datetime
import json
import os
import random
import re
from playwright.sync_api import sync_playwright

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REST_JSON = os.path.join(BASE_DIR, "data", "restaurants.json")
CANDIDATES_TXT = os.path.join(BASE_DIR, "plaza_new_candidates.txt")

GNR_PLAZAS = [
    ("2645", "Duluth"),   # 버클리 레이크 몰
    ("2550", "Duluth"),   # 슈퍼 H마트 플라자
    ("1291", "Suwanee"),  # 스와니 아씨 플라자
    ("3230", "Duluth"),   # 뉴코아 플라자
    ("2790", "Suwanee"),  # 스와니 타운센터 인근 몰
    ("3131", "Suwanee"),  # 로렌스빌-스와니 몰
    ("3585", "Duluth"),   # 피치트리 인더스트리얼 몰
    ("2180", "Duluth"),   # 둘루스 플레전트힐 몰
    ("3473", "Duluth"),   # 올드 노크로스·새틀라이트 몰
    ("3350", "Buford"),   # 몰 오브 조지아 한인 몰
]

GA_PLAZAS = [
    ("10305", "Johns Creek"), # 존스크릭 메드록 브릿지 몰
    ("10820", "Johns Creek"), # 존스크릭 H마트 인근 몰
]

EXCLUDE_WORDS = ("pool", "swimming", "spa mens", "spa womens", "tattoo", "body art", "tourist")

def norm_letters(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())

def extract_num(addr):
    m = re.match(r"^\s*(\d+)", str(addr))
    return m.group(1) if m else ""

def main():
    with open(REST_JSON, "r", encoding="utf-8") as f:
        existing = json.load(f)

    existing_names = {norm_letters(x["en_name"]) for x in existing} | {norm_letters(x["search_keyword"]) for x in existing}
    found_all = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            ignore_https_errors=True,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        )
        page = context.new_page()

        # 1. 귀넷(GNR) 핵심 플라자 스캔
        gnr_url = "https://" + "inspections.myhealthdepartment" + ".com/gwinnett-ga"
        page.goto(gnr_url, timeout=30000, wait_until="networkidle")
        page.wait_for_timeout(2500)

        for idx, (snum, city) in enumerate(GNR_PLAZAS, 1):
            inp = page.get_by_placeholder("Search...").first
            inp.fill("")
            inp.fill(snum)
            page.get_by_role("button", name="Search").first.click()
            page.wait_for_timeout(random.randint(4500, 6000))

            cards = page.inner_text("body").split("View Inspection")
            cnt = 0
            for c in cards[:-1]:
                chunk = c[-500:]
                c_low = chunk.lower()
                if city.lower() not in c_low or not re.search(rf"\b{snum}\b", c_low):
                    continue
                if any(ex in c_low for ex in EXCLUDE_WORDS):
                    continue
                m = re.search(r"([A-Za-z]+\s+\d{1,2},\s+\d{4})\s*\|\s*(\d{2,3})\s*([ABCU])", chunk)
                if m and 50 <= int(m.group(2)) <= 100:
                    lines = [ln.strip() for ln in chunk.strip().split("\n") if ln.strip()]
                    name = lines[0] if lines else "UNKNOWN"
                    addr = next((ln for ln in lines if snum in ln and city.lower() in ln.lower()), f"{snum} ({city})")
                    dt = datetime.strptime(m.group(1), "%B %d, %Y").strftime("%Y-%m-%d")
                    found_all.append((name, addr, city, f"{m.group(2)} / {m.group(3)}", dt))
                    cnt += 1
            print(f"[GNR {idx}/{len(GNR_PLAZAS)}] {city} {snum}번지 몰 -> 음식점 {cnt}곳 확인")

        # 2. 존스크릭(GA DPH) 핵심 플라자 스캔
        ga_url = "https://" + "ga.healthinspections" + ".us/stateofgeorgia/"
        page.goto(ga_url, timeout=30000, wait_until="networkidle")
        page.wait_for_timeout(2500)

        for idx, (snum, city) in enumerate(GA_PLAZAS, 1):
            inp = page.get_by_placeholder("Name or zip code of establishment")
            inp.fill("")
            inp.fill(snum)
            inp.press("Enter")
            page.wait_for_timeout(random.randint(4000, 5500))

            blocks = page.inner_text("body").split("Last Inspection Score:")
            cnt = 0
            for b_idx in range(len(blocks) - 1):
                head = blocks[b_idx][-350:]
                tail = blocks[b_idx + 1][:150]
                if city.lower() not in head.lower() or not re.search(rf"\b{snum}\b", head.lower()):
                    continue
                ms = re.search(r"^\s*(\d{2,3})", tail)
                if ms and 50 <= int(ms.group(1)) <= 100:
                    sc = int(ms.group(1))
                    gr = "A" if sc >= 90 else ("B" if sc >= 80 else "C")
                    lines = [ln.strip() for ln in head.strip().split("\n") if ln.strip()]
                    name = lines[0] if lines else "UNKNOWN"
                    addr = next((ln for ln in lines if snum in ln), f"{snum} ({city})")
                    md = re.search(r"Last Inspection Date:\s*([\d-]+)", tail)
                    dt = md.group(1) if md else "2026"
                    found_all.append((name, addr, city, f"{sc} / {gr}", dt))
                    cnt += 1
            print(f"[GA {idx}/{len(GA_PLAZAS)}] {city} {snum}번지 몰 -> 음식점 {cnt}곳 확인")

        browser.close()

    # 기존 300곳과 비교해 우리 DB에 없는 미등록 후보만 추출
    new_candidates = []
    seen = set()
    for name, addr, city, score_gr, dt in found_all:
        n_norm = norm_letters(name)
        key = (n_norm, extract_num(addr))
        if key in seen or len(n_norm) < 3:
            continue
        seen.add(key)
        if any(n_norm in en or en in n_norm for en in existing_names if len(en) >= 4):
            continue
        new_candidates.append(f"{name} | {addr} | {score_gr} [{dt}]")

    with open(CANDIDATES_TXT, "w", encoding="utf-8-sig") as f:
        f.write(f"=== 핵심 상권 플라자 내 신규/미등록 업소 후보 ({len(new_candidates)}건) ===\n\n")
        f.write("\n".join(new_candidates))

    print(f"\n🎉 플라자 전수 스캔 완료! 전체 음식점 {len(found_all)}곳 중 미등록 후보 {len(new_candidates)}건 추출 -> {CANDIDATES_TXT}")

if __name__ == "__main__":
    main()
