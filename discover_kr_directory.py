import csv
import os
import re
import time
from playwright.sync_api import sync_playwright

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MASTER_CSV = os.path.join(BASE_DIR, "raw_data", "master_restaurants.csv")
OUT_KR_CSV = os.path.join(BASE_DIR, "raw_data", "new_candidates_kr_dir.csv")

TARGET_CITIES = {
    "duluth": ("Duluth", "Gwinnett"),
    "suwanee": ("Suwanee", "Gwinnett"),
    "buford": ("Buford", "Gwinnett"),
    "sugar hill": ("Sugar Hill", "Gwinnett"),
    "lawrenceville": ("Lawrenceville", "Gwinnett"),
    "norcross": ("Norcross", "Gwinnett"),
    "peachtree corners": ("Peachtree Corners", "Gwinnett"),
    "dacula": ("Dacula", "Gwinnett"),
    "lilburn": ("Lilburn", "Gwinnett"),
    "snellville": ("Snellville", "Gwinnett"),
    "johns creek": ("Johns Creek", "Fulton"),
    "alpharetta": ("Alpharetta", "Fulton"),
    "roswell": ("Roswell", "Fulton"),
    "sandy springs": ("Sandy Springs", "Fulton"),
    "atlanta": ("Atlanta", "Fulton"),
    "cumming": ("Cumming", "Forsyth"),
}

def norm_str(s):
    return re.sub(r"[^가-힣a-z0-9]", "", str(s).lower())

def extract_num(addr):
    m = re.match(r"^\s*(\d+)", str(addr))
    return m.group(1) if m else ""

def extract_phone_last4(phone):
    digits = re.sub(r"\D", "", str(phone))
    return digits[-4:] if len(digits) >= 7 else ""

def detect_city_county(addr):
    a_low = addr.lower()
    if "medlock bridge" in a_low or "state bridge" in a_low or "mcginnis ferry" in a_low:
        return "Johns Creek", "Fulton"
    for c_key, pair in TARGET_CITIES.items():
        if re.search(rf"\b{re.escape(c_key)}\b", a_low):
            return pair
    return None, None

def load_existing_index():
    ko_set, en_set, num_phone_set = set(), set(), set()
    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            ko = norm_str(r.get("ko_name", ""))
            en = norm_str(r.get("en_name", ""))
            if ko:
                ko_set.add(ko)
            if en:
                en_set.add(en)
            num = extract_num(r.get("address", ""))
            p4 = extract_phone_last4(r.get("phone", ""))
            if num and p4:
                num_phone_set.add((num, p4))
    return ko_set, en_set, num_phone_set

def parse_cards_from_page(page, source_name, ko_set, en_set, num_phone_set, seen):
    lines = [ln.strip() for ln in page.inner_text("body").splitlines() if ln.strip()]
    found = []

    for i, line in enumerate(lines):
        # 주소 앞에 "Mart Food Court, " 같은 접두사가 붙은 경우도 처리
        clean_addr = re.sub(r"^[A-Za-z\s]+,\s*(?=\d{2,5}\s+)", "", line).strip()
        if not (re.search(r"^\d{2,5}\s+[A-Za-z]", clean_addr) and re.search(r"\bGA\b|\b30\d{3}\b", clean_addr, re.I)):
            continue

        addr_line = re.sub(r",\s*USA$", "", clean_addr).strip()
        city, county = detect_city_county(addr_line)
        if not county:
            continue

        window = lines[max(0, i - 4):min(len(lines), i + 4)]
        phone_str, ko_cand, en_cand = "", "", ""

        for w in window:
            pm = re.search(r"(\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4})", w)
            if pm and not phone_str:
                phone_str = pm.group(1).strip()

        for prev in reversed(lines[max(0, i - 4):i]):
            if prev == line or "리뷰" in prev or "길찾기" in prev or prev.lower() == "more":
                continue
            if re.search(r"[가-힣]", prev) and not ko_cand and len(prev) <= 45:
                ko_cand = re.sub(r"^(둘루스|스와니|존스크릭|알파레타|뷰포드|노크로스|도라빌|애틀랜타|커밍|로렌스빌)\s+", "", prev).strip()
            elif re.search(r"[A-Za-z]{2,}", prev) and not en_cand and len(prev) <= 55:
                if not re.match(r"^(Restaurant|Korean Cuisine|Korean BBQ|Korean Fried Chicken|Korean-Chinese|Seafood|Bakery|Cafe|추천업소)$", prev, re.I):
                    en_cand = prev.strip()

        if not ko_cand and not en_cand:
            continue
        if not ko_cand:
            ko_cand = en_cand
        if not en_cand:
            en_cand = ko_cand

        snum = extract_num(addr_line)
        p4 = extract_phone_last4(phone_str)
        if (
            norm_str(ko_cand) in ko_set
            or norm_str(en_cand) in en_set
            or (snum and p4 and (snum, p4) in num_phone_set)
            or (snum, norm_str(ko_cand)) in seen
        ):
            continue

        seen.add((snum, norm_str(ko_cand)))
        found.append({
            "source": source_name,
            "ko_name": ko_cand,
            "en_name": en_cand,
            "city": city,
            "county": county,
            "address": addr_line,
            "phone": phone_str,
        })
    return found

def main():
    ko_set, en_set, num_phone_set = load_existing_index()
    print(f"📚 기존 마스터 DB 인덱스 로드 완료 (한글명 {len(ko_set)}개 / 영문명 {len(en_set)}개)")

    all_new = []
    seen = set()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            ignore_https_errors=True,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        )
        page = context.new_page()

        # 1) 애틀랜타 코리아타운 업소록 (1~7페이지 168곳 완주 - domcontentloaded로 타임아웃 방지)
        kt_base = "/".join(["https://atlantakoreatown" + ".com", "ko", "eat"])
        for pg in range(1, 8):
            url = f"{kt_base}?page={pg}"
            print(f"📡 [코리아타운 업소록] {pg}/7 페이지 수집 중...")
            try:
                page.goto(url, timeout=30000, wait_until="domcontentloaded")
                page.wait_for_selector("h3", timeout=10000)
                page.wait_for_timeout(1200)
                items = parse_cards_from_page(page, "atlantakoreatown", ko_set, en_set, num_phone_set, seen)
                all_new.extend(items)
                print(f"   -> 신규 후보 {len(items)}건 추출")
            except Exception as e:
                print(f"⚠️ 코리아타운 {pg}p 참고: {e}")
            time.sleep(1.0)

        # 2) 하이굿데이 애틀랜타 업소록 (한식 730, 중식/일식/분식 731, 제과/카페 732)
        hg_base = "/".join(["https://114.higoodday" + ".com", "yp", "documentList.html"])
        for cate in (730, 731, 732):
            for pg in range(1, 10):
                url = f"{hg_base}?cate_srl={cate}&page={pg}"
                print(f"📡 [하이굿데이 업소록 cate={cate}] {pg}페이지 수집 중...")
                try:
                    page.goto(url, timeout=25000, wait_until="domcontentloaded")
                    page.wait_for_timeout(1500)
                    items = parse_cards_from_page(page, f"higoodday_{cate}", ko_set, en_set, num_phone_set, seen)
                    all_new.extend(items)
                    print(f"   -> 신규 후보 {len(items)}건 추출")
                    if not items and pg >= 2:
                        break
                except Exception as e:
                    print(f"⚠️ 하이굿데이 {pg}p 참고: {e}")
                    break
                time.sleep(1.0)

        browser.close()

    fieldnames = ["source", "ko_name", "en_name", "city", "county", "address", "phone"]
    with open(OUT_KR_CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_new)

    print(f"\n✅ 한인 업소록 통합 수집 완료! 기존 351곳에 없는 신규 후보 {len(all_new)}건 -> {OUT_KR_CSV}")

if __name__ == "__main__":
    main()
