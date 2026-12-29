import json
import os
import re
import urllib.request
import xml.etree.ElementTree as ET

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MASTER_JSON = os.path.join(BASE_DIR, "raw_data", "master_restaurants.json")
SITEMAP_CACHE = os.path.join(BASE_DIR, "raw_data", "krud_sitemap_index.json")
SITEMAP_URL = "https://" + "krudalert.com" + "/sitemap.xml"

GDA_KEYWORDS = (
    "떡", "방앗간", "베이커리", "제과", "도넛", "반찬", "캐더링", "김치",
    "수산", "활어", "홀세일", "마트", "bakery", "rice cake", "banchan",
    "catering", "kimchi", "market", "donut"
)

GENERIC_WORDS = {
    "korean", "japanese", "restaurant", "bbq", "bar", "grill", "house", "cafe", "bakery",
    "chicken", "tofu", "the", "and", "inc", "llc", "of", "in", "at", "duluth", "suwanee", "buford"
}

def extract_street_num(addr):
    m = re.match(r"^\s*(\d+)", str(addr or ""))
    return m.group(1) if m else ""

def get_core_tokens(name):
    words = re.findall(r"[a-z0-9]+", str(name or "").lower())
    return [w for w in words if len(w) >= 2 and w not in GENERIC_WORDS]

def is_gda_suspect(item):
    text = f"{item.get('ko_name','')} {item.get('en_name','')} {item.get('specialty','')} {item.get('address','')}".lower()
    return str(item.get("regulator", "")).upper() == "GDA" or any(k in text for k in GDA_KEYWORDS)

def fetch_sitemap_urls():
    if os.path.exists(SITEMAP_CACHE):
        with open(SITEMAP_CACHE, "r", encoding="utf-8") as f:
            return json.load(f)

    print("🌐 KrudAlert Sitemap 인덱스 다운로드 중...")
    req = urllib.request.Request(SITEMAP_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        xml_bytes = resp.read()

    root = ET.fromstring(xml_bytes)
    ns = {"ns": "http://sitemaps.org"}
    locs = [el.text.strip() for el in root.findall(".//ns:loc", ns) if el.text]
    if not locs:
        locs = [el.text.strip() for el in root.findall(".//{*}loc") if el.text]

    # 하위 사이트맵(sitemap index)인 경우 재귀 수집
    sub_sitemaps = [u for u in locs if u.endswith(".xml")]
    restaurant_urls = [u for u in locs if "/ga/" in u and len([p for p in u.split("/") if p]) >= 6]

    for sub in sub_sitemaps:
        print(f"  ↳ 하위 사이트맵 로드: {sub}")
        sub_req = urllib.request.Request(sub, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(sub_req, timeout=30) as sresp:
            sroot = ET.fromstring(sresp.read())
            slocs = [el.text.strip() for el in sroot.findall(".//{*}loc") if el.text]
            restaurant_urls.extend([u for u in slocs if "/ga/" in u and len([p for p in u.split("/") if p]) >= 6])

    by_city = {}
    for u in restaurant_urls:
        parts = [p for p in u.split("/") if p]
        # https: / krudalert.com / ga / county / city / slug
        if len(parts) >= 6:
            city_slug = parts[4].lower()
            slug = parts[5].lower()
            by_city.setdefault(city_slug, []).append({"url": u, "slug": slug})

    with open(SITEMAP_CACHE, "w", encoding="utf-8") as f:
        json.dump(by_city, f, ensure_ascii=False, indent=2)
    print(f"✅ 총 {len(restaurant_urls)}개 조지아 식당 URL 인덱싱 완료!")
    return by_city

def slug_to_clean_name(slug, street_num):
    # 예: "buenos-tacos-3631-peachtree-industrial-blvd-suite-101-duluth" -> "BUENOS TACOS"
    if street_num and f"-{street_num}-" in slug:
        name_part = slug.split(f"-{street_num}-")[0]
    else:
        name_part = re.split(r"-\d{2,5}-", slug)[0]
    return " ".join(w.upper() for w in name_part.split("-") if w)

def main():
    by_city = fetch_sitemap_urls()
    with open(MASTER_JSON, "r", encoding="utf-8") as f:
        records = json.load(f)

    matched_cnt, gda_cnt, unmatched_cnt = 0, 0, 0

    for r in records:

        city_slug = re.sub(r"[^a-z0-9]+", "-", r.get("city", "").lower()).strip("-")
        num = extract_street_num(r.get("address", ""))
        tokens = get_core_tokens(f"{r.get('health_exact_name','')} {r.get('search_keyword','')} {r.get('en_name','')}")

        candidates = by_city.get(city_slug, [])
        best = None
        best_score = 0

        for c in candidates:
            slug = c["slug"]
            sc = 0
            if num and re.search(rf"(?:^|-){re.escape(num)}(?:-|$)", slug):
                sc += 55
            matched_toks = [t for t in tokens if t[:4] in slug]
            if matched_toks:
                sc += min(45, len(matched_toks) * 20)
            if sc > best_score:
                best_score = sc
                best = c

        if best and best_score >= 70:
            exact_name = slug_to_clean_name(best["slug"], num)
            if exact_name:
                r["health_exact_name"] = exact_name
                r["search_keyword"] = exact_name
            r["notes"] = f"KrudAlert Sitemap 매칭 ({best['slug']})"
            matched_cnt += 1
        elif is_gda_suspect(r):
            r["regulator"] = "GDA"
            r["notes"] = "Sitemap 미검색 - GDA 라이선스 조회 대상"
            gda_cnt += 1
        else:
            r["notes"] = "Sitemap 미매칭 (폐업/법인명 상이 의심)"
            unmatched_cnt += 1

    with open(MASTER_JSON, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)

    print(f"\n=== 336곳 Sitemap 일괄 매칭 결과 ===")
    print(f"  • 공식 상호 매칭 성공 (health_exact_name 확보): {matched_cnt}곳")
    print(f"  • 농무부(GDA) 관할 대상 자동 분류: {gda_cnt}곳")
    print(f"  • 순수 미매칭 (폐업/법인명 상이 의심): {unmatched_cnt}곳")

if __name__ == "__main__":
    main()

