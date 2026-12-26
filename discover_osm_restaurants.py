import csv
import json
import os
import re
import urllib.parse
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MASTER_CSV = os.path.join(BASE_DIR, "raw_data", "master_restaurants.csv")
OUT_NEW_CSV = os.path.join(BASE_DIR, "raw_data", "new_candidates_osm.csv")

# Gwinnett, Fulton, Forsyth 3개 카운티를 포괄하는 Bounding Box (남, 서, 북, 동)
BBOX = "33.75,-84.55,34.35,-83.80"

KOREAN_NAME_PATTERN = re.compile(
    r"(korean|k-?bbq|galbi|kalbi|bulgogi|tofu|soondubu|sundubu|bibimbap|"
    r"pocha|bunsik|kimbap|gimbap|tteok|topokki|seolleongtang|gomtang|gukbap|"
    r"naengmyeon|jajang|jjajang|jjamppong|tangsuyuk|bossam|jokbal|gopchang|"
    r"dakgalbi|katsu|tonkatsu|bingsu|sulbing|paris baguette|tous les jours|"
    r"hanshin|baekjeong|jang dok|myung ga|choong man|bb\.q|pelicana|bonchon|"
    r"kyochon|vons|9292|honey pig|iron age|embop|dubu|han il|seo ra|miss gogi|"
    r"shabu|hot pot|hotpot|izakaya|teriyaki|hibachi|ramen|poke|boba|tea house)",
    re.I,
)

def extract_num(addr):
    m = re.match(r"^\s*(\d+)", str(addr))
    return m.group(1) if m else ""

def norm(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())

def main():
    # 1. 기존 마스터 CSV 로드 (중복 제외용)
    existing_keys = set()
    existing_nums = set()
    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            num = extract_num(r.get("address", ""))
            en = norm(r.get("en_name", ""))
            if num and en:
                existing_keys.add((num, en[:6]))
            if num:
                existing_nums.add((num, norm(r.get("city", ""))))

    # 2. Overpass API 쿼리 (restaurant, cafe, fast_food, bakery)
    query = f"""
    [out:json][timeout:60];
    (
      node["amenity"~"restaurant|cafe|fast_food"]["cuisine"~"korean",i]({BBOX});
      way["amenity"~"restaurant|cafe|fast_food"]["cuisine"~"korean",i]({BBOX});
      node["amenity"~"restaurant|cafe|fast_food"]({BBOX});
      node["shop"="bakery"]({BBOX});
    );
    out center tags;
    """
    overpass_url = "/".join(["https://overpass-api" + ".de", "api", "interpreter"])
    data = urllib.parse.urlencode({"data": query}).encode("utf-8")
    req = urllib.request.Request(overpass_url, data=data, headers={"User-Agent": "georgia-info-collector/1.0"})

    print("📡 OpenStreetMap(Overpass API) 3개 카운티 상권 데이터 조회 중...")
    with urllib.request.urlopen(req, timeout=70) as resp:
        res = json.loads(resp.read().decode("utf-8"))

    elements = res.get("elements", [])
    print(f"   -> 전체 POI {len(elements)}건 수신 완료. 한인 업소 필터링 및 기존 DB 대조 중...")

    new_candidates = []
    seen_local = set()

    for el in elements:
        tags = el.get("tags", {})
        name = tags.get("name", "").strip()
        if not name:
            continue

        cuisine = tags.get("cuisine", "").lower()
        is_korean_tag = "korean" in cuisine
        is_korean_name = bool(KOREAN_NAME_PATTERN.search(name))

        if not (is_korean_tag or is_korean_name):
            continue

        housenumber = tags.get("addr:housenumber", "").strip()
        street = tags.get("addr:street", "").strip()
        city = tags.get("addr:city", "").strip()
        postcode = tags.get("addr:postcode", "").strip()
        phone = tags.get("phone", "") or tags.get("contact:phone", "")

        full_addr = " ".join(x for x in [housenumber, street, city, "GA", postcode] if x).strip()
        key = (housenumber, norm(name)[:6])

        if key in existing_keys or norm(name) in seen_local:
            continue
        seen_local.add(norm(name))

        new_candidates.append({
            "match_reason": "cuisine=korean" if is_korean_tag else "keyword_match",
            "en_name": name,
            "city": city,
            "address": full_addr,
            "phone": phone.strip(),
            "cuisine": cuisine,
            "amenity": tags.get("amenity", tags.get("shop", "")),
        })

    fieldnames = ["match_reason", "en_name", "city", "address", "phone", "cuisine", "amenity"]
    with open(OUT_NEW_CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(new_candidates)

    print(f"\n✅ 발굴 완료! 기존 321곳에 없는 신규 한인 식당·카페 후보 {len(new_candidates)}건 추출 -> {OUT_NEW_CSV}")

if __name__ == "__main__":
    main()
