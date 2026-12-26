import csv
import os
import re

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OSM_CSV = os.path.join(BASE_DIR, "raw_data", "new_candidates_osm.csv")
MASTER_CSV = os.path.join(BASE_DIR, "raw_data", "master_restaurants.csv")
OUT_READY_CSV = os.path.join(BASE_DIR, "raw_data", "osm_ready_to_merge.csv")

# 3개 핵심 카운티(Gwinnett, Fulton, Forsyth) 소속 도시 및 도로명 매핑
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

STREET_HINTS = {
    "pleasant hill": ("Duluth", "Gwinnett"),
    "gwinnett place": ("Duluth", "Gwinnett"),
    "satellite": ("Duluth", "Gwinnett"),
    "old norcross": ("Duluth", "Gwinnett"),
    "mall boulevard": ("Duluth", "Gwinnett"),
    "peachtree industrial": ("Duluth", "Gwinnett"),
    "lawrenceville suwanee": ("Suwanee", "Gwinnett"),
    "old peachtree": ("Suwanee", "Gwinnett"),
    "buford drive": ("Buford", "Gwinnett"),
    "medlock bridge": ("Johns Creek", "Fulton"),
    "holcomb bridge": ("Peachtree Corners", "Gwinnett"),
    "howell mill": ("Atlanta", "Fulton"),
    "monroe drive": ("Atlanta", "Fulton"),
    "collier road": ("Atlanta", "Fulton"),
    "peachtree street": ("Atlanta", "Fulton"),
}

EXCLUDE_CHAINS = {
    "jinya ramen", "pokeworks", "poke burri", "lifting noodles", "silverlake ramen",
    "chong qing hot pot", "lanzhou ramen", "bao bun hibachi", "fitlife foods",
    "wais gong fu", "kyuramen", "enzo izakaya", "fumi hibachi"
}

def infer_city_county(city_raw, addr_raw):
    c_low = city_raw.strip().lower()
    if c_low in TARGET_CITIES:
        return TARGET_CITIES[c_low]
    a_low = addr_raw.lower()
    for st, pair in STREET_HINTS.items():
        if st in a_low:
            return pair
    return None, None

def main():
    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        existing_nums_names = {
            (re.match(r"^\d+", r["address"]).group(0), re.sub(r"[^a-z0-9]", "", r["en_name"].lower())[:5])
            for r in csv.DictReader(f)
            if re.match(r"^\d+", str(r.get("address", "")))
        }

    with open(OSM_CSV, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    curated = []
    for r in rows:
        en_name = r["en_name"].strip()
        addr = r["address"].strip()
        # 번지수가 없으면 스킵
        m_num = re.match(r"^(\d+)", addr)
        if not m_num:
            continue
        if any(ex in en_name.lower() for ex in EXCLUDE_CHAINS):
            continue

        city, county = infer_city_county(r.get("city", ""), addr)
        if not county:
            continue

        # 기존 DB 중복 체크 (예: E.M. Bop 등)
        key = (m_num.group(1), re.sub(r"[^a-z0-9]", "", en_name.lower())[:5])
        if key in existing_nums_names:
            continue

        # 주소에 도시명이 빠진 경우 보완
        if city.lower() not in addr.lower():
            addr = addr.replace(" GA", f" {city} GA")

        curated.append({
            "approve": "Y",
            "ko_name": en_name,  # 한글 상호명 보정용 초안
            "en_name": en_name,
            "search_keyword": en_name,
            "city": city,
            "county": county,
            "address": addr,
            "phone": r.get("phone", "").strip(),
            "specialty": "한식 · 외식" if "korean" in r.get("cuisine", "") else "아시안 · 일식",
        })

    fieldnames = ["approve", "ko_name", "en_name", "search_keyword", "city", "county", "address", "phone", "specialty"]
    with open(OUT_READY_CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(curated)

    print(f"✅ 3개 카운티(Gwinnett/Fulton/Forsyth) 정제 완료: 즉시 편입 가능 신규 업소 {len(curated)}곳 -> {OUT_READY_CSV}")

if __name__ == "__main__":
    main()

