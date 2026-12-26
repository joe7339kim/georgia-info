import csv
import json
import os
import re
import urllib.parse
import urllib.request
from discover_yelp_cafes import YELP_API_KEY

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MASTER_CSV = os.path.join(BASE_DIR, "raw_data", "master_restaurants.csv")
OUT_FRANCHISE_CSV = os.path.join(BASE_DIR, "raw_data", "franchise_audit_report.csv")

# 조지아 주요 한인 프랜차이즈 12개 브랜드 (검색어, 브랜드 필터 키워드, 한글 브랜드명)
FRANCHISES = [
    ("Paris Baguette", "paris baguette", "파리바게트"),
    ("Tous Les Jours", "tous les jours", "뚜레쥬르"),
    ("Mozart Bakery", "mozart", "모짜르트 베이커리"),
    ("Hansel & Gretel", "hansel", "헨젤과 그레텔"),
    ("White Windmill", "white windmill", "하얀풍차"),
    ("bb.q Chicken", "bb.q", "비비큐 치킨"),
    ("Choong Man Chicken", "choong man", "충만치킨"),
    ("Bonchon", "bonchon", "본촌치킨"),
    ("Pelicana Chicken", "pelicana", "페리카나 치킨"),
    ("Jaws Topokki", "jaws", "죠스떡볶이"),
    ("BCD Tofu House", "bcd tofu", "북창동순두부"),
    ("Sogongdong Tofu", "sogongdong", "소공동순두부"),
]

# 핵심 3개 카운티 + 디캡(도라빌/챔블리) 주요 도시 판별
CORE_CITIES = {
    "duluth", "suwanee", "buford", "lawrenceville", "norcross",
    "peachtree corners", "sugar hill", "dacula", "lilburn", "snellville",
    "johns creek", "alpharetta", "roswell", "sandy springs", "atlanta",
    "cumming", "doraville", "chamblee", "dunwoody", "marietta", "smyrna"
}

def extract_num(addr):
    m = re.match(r"^\s*(\d+)", str(addr))
    return m.group(1) if m else ""

def main():
    if not YELP_API_KEY or "YOUR_YELP" in YELP_API_KEY:
        print("⚠️ discover_yelp_cafes.py의 YELP_API_KEY가 설정되어 있는지 확인해 주세요.")
        return

    # 1. 현재 마스터 DB(478곳) 로드
    master_rows = []
    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            master_rows.append(r)

    base_url = "/".join(["https://api" + ".yelp.com", "v3", "businesses", "search"])
    headers = {"Authorization": f"Bearer {YELP_API_KEY.strip()}", "User-Agent": "georgia-info/1.0"}

    audit_results = []
    remaining_quota = "확인 불가"

    for search_term, match_key, brand_ko in FRANCHISES:
        params = urllib.parse.urlencode({
            "term": search_term,
            "location": "Duluth, GA",
            "radius": 40000,
            "limit": 50,
        })
        req = urllib.request.Request(f"{base_url}?{params}", headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                rem = resp.headers.get("RateLimit-Remaining")
                if rem:
                    remaining_quota = rem
                data = json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            print(f"⚠️ {brand_ko} ({search_term}) 조회 오류: {e}")
            continue

        brand_found = 0
        brand_missing = 0

        for b in data.get("businesses", []):
            if b.get("is_closed"):
                continue
            name = b.get("name", "").strip()
            # 브랜드명 일치 여부 확인 (bb.q의 경우 bbq chicken도 허용)
            name_low = name.lower().replace(".", "")
            key_low = match_key.replace(".", "")
            if key_low not in name_low:
                continue

            loc = b.get("location", {})
            state = loc.get("state", "").strip()
            if state != "GA":
                continue

            addr1 = loc.get("address1", "").strip()
            city = loc.get("city", "").strip()
            zipcode = loc.get("zip_code", "").strip()
            phone = b.get("display_phone", "").strip()
            full_addr = f"{addr1}, {city}, GA {zipcode}".strip()
            num = extract_num(addr1)

            # 마스터 DB에서 동일 번지수 + 유사 브랜드가 이미 있는지 대조
            matched_master = None
            for mr in master_rows:
                m_num = extract_num(mr.get("address", ""))
                m_en = mr.get("en_name", "").lower().replace(".", "")
                m_ko = mr.get("ko_name", "")
                if num and num == m_num and (key_low[:4] in m_en or brand_ko[:2] in m_ko):
                    matched_master = mr
                    break

            brand_found += 1
            if matched_master:
                status = "ALREADY_IN_MASTER"
                master_info = f"{matched_master['ko_name']} ({matched_master['address']})"
            else:
                status = "NEW_CANDIDATE"
                master_info = ""
                brand_missing += 1

            audit_results.append({
                "status": status,
                "brand_ko": brand_ko,
                "city": city,
                "en_name": name,
                "address": full_addr,
                "phone": phone,
                "rating": b.get("rating", ""),
                "review_count": b.get("review_count", 0),
                "matched_in_master": master_info,
            })

        print(f"🔎 {brand_ko:<12}: Yelp 영업중 {brand_found}곳 확인 (미등록 신규 후보: {brand_missing}곳)")

    # 미등록 신규 후보가 위쪽에 오도록 정렬
    audit_results.sort(key=lambda x: (0 if x["status"] == "NEW_CANDIDATE" else 1, x["brand_ko"], x["city"]))

    fieldnames = (
        "status", "brand_ko", "city", "en_name", "address",
        "phone", "rating", "review_count", "matched_in_master"
    )
    with open(OUT_FRANCHISE_CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(audit_results)

    new_cnt = sum(1 for r in audit_results if r["status"] == "NEW_CANDIDATE")
    print(f"\n✅ 프랜차이즈 전 지점 교차 검증 완료! -> {OUT_FRANCHISE_CSV}")
    print(f"   • 전체 확인: {len(audit_results)}곳 / 기존 등록: {len(audit_results) - new_cnt}곳 / 미등록 신규 후보: {new_cnt}곳")
    print(f"📊 남은 오늘 API 한도: {remaining_quota}회")

if __name__ == "__main__":
    main()
