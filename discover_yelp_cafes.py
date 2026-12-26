import csv
import json
import os
import re
import urllib.parse
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MASTER_CSV = os.path.join(BASE_DIR, "raw_data", "master_restaurants.csv")
OUT_CAFE_CSV = os.path.join(BASE_DIR, "raw_data", "new_candidates_yelp_cafes.csv")

# 발급받으신 Yelp API Key를 입력하세요
YELP_API_KEY = "qXe2eMsTvq4OjlQ5VZLIefJzy9SqusUbWdptePPuA9X1HCC48EdOSFrDufv4bKs7td38pUNvfYx4vA4hHY6YptL6-MUHVmLLjzN0ZYEOFhVsqbm1bZkko6LltnQva3Yx"

# 한인 밀집 핵심 상권 좌표 (둘루스, 스와니, 존스크릭, 알파레타, 뷰포드, 로렌스빌, 노크로스, 도라빌)
HOTSPOT_COORDS = [
    ("Duluth Core", 33.9615, -84.1325, 5000, "Gwinnett"),
    ("Suwanee / McGinnis Ferry", 34.0450, -84.0850, 6000, "Gwinnett"),
    ("Johns Creek Core", 34.0480, -84.1750, 5000, "Fulton"),
    ("Alpharetta / Windward", 34.0750, -84.2750, 5000, "Fulton"),
    ("Buford / Mall of GA", 34.0720, -83.9880, 5000, "Gwinnett"),
    ("Norcross / Peachtree Pkwy", 33.9680, -84.2150, 5000, "Gwinnett"),
    ("Doraville / Buford Hwy", 33.9020, -84.2750, 4500, "DeKalb"),
]

CAFE_TERMS = ["cafe", "bakery", "bakeries", "Tea", "bingsu", "croffle", "korean bakery", "korean cafe"]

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
            en4 = norm(r.get("en_name", ""))[:4]
            if num and en4:
                existing_keys.add((num, en4))
            digits = re.sub(r"\D", "", str(r.get("phone", "")))
            if len(digits) >= 7:
                existing_phones.add(digits[-7:])

    base_url = "/".join(["https://api" + ".yelp.com", "v3", "businesses", "search"])
    headers = {"Authorization": f"Bearer {YELP_API_KEY.strip()}", "User-Agent": "georgia-info/1.0"}

    new_items = []
    seen_ids = set()
    calls_made = 0
    remaining_quota = "확인 불가"

    for zone_name, lat, lng, radius, default_county in HOTSPOT_COORDS:
        for term in CAFE_TERMS:
            params = urllib.parse.urlencode({
                "latitude": lat,
                "longitude": lng,
                "radius": radius,
                "term": term,
                "categories": "cafes,bakeries,desserts,bubbletea,coffee",
                "limit": 50,
            })
            req = urllib.request.Request(f"{base_url}?{params}", headers=headers)
            try:
                with urllib.request.urlopen(req, timeout=20) as resp:
                    calls_made += 1
                    rem = resp.headers.get("RateLimit-Remaining")
                    if rem:
                        remaining_quota = rem
                    data = json.loads(resp.read().decode("utf-8"))
            except Exception as e:
                print(f"⚠️ {zone_name} ({term}) 오류: {e}")
                continue

            for b in data.get("businesses", []):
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
                en4 = norm(name)[:4]
                p7 = re.sub(r"\D", "", phone)[-7:]

                if (num and en4 and (num, en4) in existing_keys) or (p7 and p7 in existing_phones):
                    continue

                full_addr = f"{addr1}, {city}, GA {zipcode}".strip()
                new_items.append({
                    "matched_term": term,
                    "zone": zone_name,
                    "county": default_county,
                    "city": city,
                    "en_name": name,
                    "address": full_addr,
                    "phone": phone,
                    "categories": cats,
                    "rating": b.get("rating", ""),
                    "review_count": b.get("review_count", 0),
                })

    fieldnames = ("matched_term", "zone", "county", "city", "en_name", "address", "phone", "categories", "rating", "review_count")
    with open(OUT_CAFE_CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(new_items)

    print(f"🎉 한인 카페·디저트 보완 스캔 완료! 신규 후보 {len(new_items)}곳 -> {OUT_CAFE_CSV}")
    print(f"📊 이번 실행 API 호출: {calls_made}회 / 오늘 남은 일일 한도(RateLimit-Remaining): {remaining_quota}회")

if __name__ == "__main__":
    main()
