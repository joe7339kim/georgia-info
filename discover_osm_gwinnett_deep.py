import csv
import json
import os
import re
import urllib.parse
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MASTER_CSV = os.path.join(BASE_DIR, "raw_data", "master_restaurants.csv")
OUT_DEEP_CSV = os.path.join(BASE_DIR, "raw_data", "new_candidates_osm_deep.csv")

# 귀넷 카운티 전역(로렌스빌, 뷰포드, 다큘라, 노크로스, 피치트리코너스, 스넬빌, 릴번) + 커밍/존스크릭/알파레타
BBOX = "33.83,-84.35,34.25,-83.82"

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
    "cumming": ("Cumming", "Forsyth"),
}

# 한인 운영 비중이 높은 외식·카페·일식·베이커리 키워드 확장
BROAD_ASIAN_KOREAN = re.compile(
    r"(korean|asian|sushi|hibachi|teriyaki|ramen|udon|katsu|poke|boba|bubble tea|"
    r"bakery|bunsik|pocha|galbi|kalbi|tofu|soondubu|bbq|barbecue|wings|chicken|"
    r"shabu|hot pot|hotpot|noodle|dumpling|bingsu|dessert|tea|cafe|grill)",
    re.I,
)

# 명백한 미국 패스트푸드·체인 제외
NON_ASIAN_CHAINS = re.compile(
    r"(mcdonald|burger king|wendy|taco bell|chick-fil-a|subway|starbucks|dunkin|"
    r"chipotle|panera|zaxby|popeyes|kfc|domino|papa john|pizza hut|little caesars|"
    r"waffle house|cracker barrel|applebee|chili's|olive garden|outback|longhorn|"
    r"bojangles|sonic|arbys|arby's|dairy queen|culver|five guys|cook out|hardee|"
    r"jimmy john|jersey mike|firehouse subs|tropical smoothie|smoothie king)",
    re.I,
)

def extract_num(addr):
    m = re.match(r"^\s*(\d+)", str(addr))
    return m.group(1) if m else ""

def norm(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())

def main():
    existing_keys = set()
    existing_names = set()
    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            num = extract_num(r.get("address", ""))
            en = norm(r.get("en_name", ""))
            if num and en:
                existing_keys.add((num, en[:5]))
            if len(en) >= 5:
                existing_names.add(en)

    query = f"""
    [out:json][timeout:60];
    (
      node["amenity"~"restaurant|cafe|fast_food"]({BBOX});
      way["amenity"~"restaurant|cafe|fast_food"]({BBOX});
      node["shop"="bakery"]({BBOX});
    );
    out center tags;
    """
    overpass_url = "/".join(["https://overpass-api" + ".de", "api", "interpreter"])
    data = urllib.parse.urlencode({"data": query}).encode("utf-8")
    req = urllib.request.Request(overpass_url, data=data, headers={"User-Agent": "georgia-info-deep/1.0"})

    print("📡 귀넷 전역(로렌스빌·노크로스·뷰포드·다큘라 등) 2차 확장 상권 조회 중...")
    with urllib.request.urlopen(req, timeout=70) as resp:
        res = json.loads(resp.read().decode("utf-8"))

    elements = res.get("elements", [])
    print(f"   -> 전체 POI {len(elements)}건 수신. 기존 382곳 및 미국 프랜차이즈 필터링 중...")

    results = []
    seen = set()

    for el in elements:
        tags = el.get("tags", {})
        name = tags.get("name", "").strip()
        if not name or NON_ASIAN_CHAINS.search(name):
            continue

        cuisine = tags.get("cuisine", "").lower()
        city_raw = tags.get("addr:city", "").strip()
        housenumber = tags.get("addr:housenumber", "").strip()
        street = tags.get("addr:street", "").strip()
        postcode = tags.get("addr:postcode", "").strip()
        phone = tags.get("phone", "") or tags.get("contact:phone", "")

        if not housenumber or not street:
            continue

        # 귀넷/풀턴/포사이스 14개 도시 필터
        c_pair = TARGET_CITIES.get(city_raw.lower())
        if not c_pair:
            continue
        city, county = c_pair

        # 한식·아시안·일식·베이커리·치킨 키워드 매칭
        if not (BROAD_ASIAN_KOREAN.search(name) or BROAD_ASIAN_KOREAN.search(cuisine)):
            continue

        key = (housenumber, norm(name)[:5])
        if key in existing_keys or (housenumber, norm(name)) in seen:
            continue
        seen.add((housenumber, norm(name)))

        full_addr = f"{housenumber} {street}, {city}, GA {postcode}".strip()
        results.append({
            "county": county,
            "city": city,
            "en_name": name,
            "address": full_addr,
            "phone": phone.strip(),
            "cuisine": cuisine,
            "amenity": tags.get("amenity", tags.get("shop", "")),
        })

    # 카운티·도시별 정렬
    results.sort(key=lambda x: (x["county"], x["city"], x["en_name"]))

    fieldnames = ["county", "city", "en_name", "address", "phone", "cuisine", "amenity"]
    with open(OUT_DEEP_CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    print(f"\n✅ 2차 확장 발굴 완료! 기존 382곳에 없는 신규 후보 {len(results)}건 -> {OUT_DEEP_CSV}")

if __name__ == "__main__":
    main()
