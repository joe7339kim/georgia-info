import csv
import json
import os
import re
import urllib.parse
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MASTER_CSV = os.path.join(BASE_DIR, "raw_data", "master_restaurants.csv")
OUT_YELP_CSV = os.path.join(BASE_DIR, "raw_data", "new_candidates_yelp_api.csv")

# 발급받으신 Yelp API Key를 아래 따옴표 안에 붙여넣으세요
YELP_API_KEY = "qXe2eMsTvq4OjlQ5VZLIefJzy9SqusUbWdptePPuA9X1HCC48EdOSFrDufv4bKs7td38pUNvfYx4vA4hHY6YptL6-MUHVmLLjzN0ZYEOFhVsqbm1bZkko6LltnQva3Yx"

SEARCH_TARGETS = [
    ("Duluth, GA", "Gwinnett"),
    ("Suwanee, GA", "Gwinnett"),
    ("Lawrenceville, GA", "Gwinnett"),
    ("Norcross, GA", "Gwinnett"),
    ("Buford, GA", "Gwinnett"),
    ("Peachtree Corners, GA", "Gwinnett"),
    ("Sugar Hill, GA", "Gwinnett"),
    ("Dacula, GA", "Gwinnett"),
    ("Lilburn, GA", "Gwinnett"),
    ("Snellville, GA", "Gwinnett"),
    ("Johns Creek, GA", "Fulton"),
    ("Alpharetta, GA", "Fulton"),
    ("Roswell, GA", "Fulton"),
    ("Cumming, GA", "Forsyth"),
]

# 1차: 정통 한식 카테고리 / 2차: 한인 베이커리·카페·치킨 키워드 확장
SEARCH_MODES = [
    {"mode": "cat_korean", "params": {"categories": "korean"}},
    {"mode": "term_korean_cafe", "params": {"term": "Korean", "categories": "cafes,bakeries,bubbletea,desserts,chicken_wings"}},
]

def extract_num(addr):
    m = re.match(r"^\s*(\d+)", str(addr))
    return m.group(1) if m else ""

def norm(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())

def main():
    if YELP_API_KEY == "YOUR_YELP_API_KEY_HERE" or not YELP_API_KEY.strip():
        print("⚠️ YELP_API_KEY 변수에 발급받은 API Key를 입력해 주세요.")
        return

    existing_keys = set()
    existing_phones = set()
    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            num = extract_num(r.get("address", ""))
            en5 = norm(r.get("en_name", ""))[:5]
            if num and en5:
                existing_keys.add((num, en5))
            digits = re.sub(r"\D", "", str(r.get("phone", "")))
            if len(digits) >= 7:
                existing_phones.add(digits[-7:])

    base_url = "/".join(["https://api" + ".yelp.com", "v3", "businesses", "search"])
    headers = {"Authorization": f"Bearer {YELP_API_KEY.strip()}", "User-Agent": "georgia-info/1.0"}

    new_items = []
    seen_ids = set()

    for sm in SEARCH_MODES:
        print(f"\n🔎 [{sm['mode']}] 14개 핵심 도시 스캔 시작...")
        for loc, county in SEARCH_TARGETS:
            max_offset = 100 if loc in ("Duluth, GA", "Suwanee, GA", "Johns Creek, GA", "Lawrenceville, GA", "Norcross, GA") else 50
            for offset in range(0, max_offset + 1, 50):
                q_dict = {"location": loc, "limit": 50, "offset": offset}
                q_dict.update(sm["params"])
                params = urllib.parse.urlencode(q_dict)
                req = urllib.request.Request(f"{base_url}?{params}", headers=headers)
                try:
                    with urllib.request.urlopen(req, timeout=20) as resp:
                        data = json.loads(resp.read().decode("utf-8"))
                except Exception as e:
                    print(f"⚠️ {loc} 조회 오류: {e}")
                    break

                businesses = data.get("businesses", [])
                if not businesses:
                    break

                for b in businesses:
                    if b.get("is_closed") or b["id"] in seen_ids:
                        continue
                    seen_ids.add(b["id"])

                    name = b.get("name", "").strip()
                    loc_obj = b.get("location", {})
                    addr1 = loc_obj.get("address1", "").strip()
                    city = loc_obj.get("city", "").strip()
                    zipcode = loc_obj.get("zip_code", "").strip()
                    phone = b.get("display_phone", "").strip()
                    cats = ", ".join(c.get("title", "") for c in b.get("categories", []))

                    if not addr1:
                        continue

                    num = extract_num(addr1)
                    en5 = norm(name)[:5]
                    p7 = re.sub(r"\D", "", phone)[-7:]

                    if (num and en5 and (num, en5) in existing_keys) or (p7 and p7 in existing_phones):
                        continue

                    full_addr = f"{addr1}, {city}, GA {zipcode}".strip()
                    new_items.append({
                        "source_mode": sm["mode"],
                        "county": county,
                        "city": city,
                        "en_name": name,
                        "address": full_addr,
                        "phone": phone,
                        "categories": cats,
                        "rating": b.get("rating", ""),
                        "review_count": b.get("review_count", 0),
                    })

                if len(businesses) < 50:
                    break

    fieldnames = ["source_mode", "county", "city", "en_name", "address", "phone", "categories", "rating", "review_count"]
    with open(OUT_YELP_CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(new_items)

    print(f"\n🎉 Yelp API 수집 완료! 기존 401곳에 없는 영업 중인 신규 후보 {len(new_items)}곳 추출 -> {OUT_YELP_CSV}")

if __name__ == "__main__":
    main()
