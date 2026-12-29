import json
import os
import random
import re
import sys
import urllib.parse
import urllib.request

MASTER_JSON = "raw_data/master_restaurants.json"
SITEMAP_CACHE = "raw_data/krud_sitemap_index.json"
WEB_CACHE_FILE = "raw_data/web_search_cache.json"

STREET_SUFFIXES = {
    "rd", "road", "st", "street", "blvd", "boulevard", "ave", "avenue",
    "hwy", "highway", "pkwy", "parkway", "dr", "drive", "ln", "lane", "way", "cir", "ct", "pl",
    "nw", "ne", "sw", "se", "n", "s", "e", "w"
}

def extract_num_and_street(addr):
    m = re.match(r"^\s*(\d+)\s+([A-Za-z0-9\s.-]+)", str(addr or ""))
    if not m:
        return "", ""
    num = m.group(1)
    words = [
        w.lower() for w in re.findall(r"[A-Za-z]+", m.group(2))
        if w.lower() not in STREET_SUFFIXES and len(w) >= 3
    ]
    return num, (words[0] if words else "")

def slug_to_name(slug, num):
    if num and f"-{num}-" in slug:
        part = slug.split(f"-{num}-")[0]
    else:
        part = re.split(r"-\d{2,5}-", slug)[0]
    return " ".join(w.upper() for w in part.split("-") if w)

def load_web_cache():
    if os.path.exists(WEB_CACHE_FILE):
        try:
            with open(WEB_CACHE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_web_cache(cache):
    with open(WEB_CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)

def ddg_search(query, cache):
    key = query.strip().lower()
    if key in cache:
        return cache[key], True

    url = "https://" + "https://duckduckgo.com" + "/html/?q=" + urllib.parse.quote(query)

    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Accept-Language": "en-US,en;q=0.9",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = resp.read().decode("utf-8", "ignore")
        # 결과 제목과 스니펫 텍스트 추출
        titles = re.findall(r'class="result__a"[^>]*>(.*?)</a>', html, re.S)
        snippets = re.findall(r'class="result__snippet"[^>]*>(.*?)</a>', html, re.S)
        clean_titles = [re.sub(r"<[^>]+>", "", t).strip() for t in titles[:6]]
        clean_snips = [re.sub(r"<[^>]+>", "", s).strip() for s in snippets[:6]]
        res = {"titles": clean_titles, "snippets": clean_snips}
        cache[key] = res
        save_web_cache(cache)
        return res, False
    except Exception as e:
        return {"titles": [], "snippets": [], "error": str(e)}, False

def extract_english_candidate_names(titles):
    names = []
    for t in titles:
        # 예: "DON DWAEJI - Updated December 2025 - Yelp" -> "DON DWAEJI"
        part = re.split(r"\s+[-|–—]\s+", t)[0].strip()
        part = re.sub(r"\([^)]*\)", "", part).strip()
        if 3 <= len(part) <= 45 and re.search(r"[A-Za-z]{3,}", part):
            names.append(part)
    return names

def main():
    limit = 25
    for arg in sys.argv:
        if arg.startswith("--limit="):
            limit = int(arg.split("=")[1])

    with open(MASTER_JSON, "r", encoding="utf-8") as f:
        records = json.load(f)
    with open(SITEMAP_CACHE, "r", encoding="utf-8") as f:
        by_city = json.load(f)

    all_slugs = [it["slug"] for items in by_city.values() for it in items]

    # 1. 직전 동일건물_아시안단독입점 오매칭 12건 자동 복구
    reset_cnt = 0
    for r in records:
        if "동일건물_아시안단독입점" in str(r.get("notes", "")):
            r["health_exact_name"] = ""
            r["search_keyword"] = r.get("en_name", "")
            r["notes"] = "동일건물 타업소 입점 확인 (폐업 의심)"
            reset_cnt += 1
    if reset_cnt:
        print(f"🧹 직전 동일건물 타업소 매칭 {reset_cnt}건 자동 초기화 완료.\n")

    # 2. 남은 미매칭 일반 식당 선별
    targets = [
        r for r in records
        if r.get("verification_status") == "target"
        and not r.get("health_exact_name")
        and str(r.get("regulator", "")).upper() != "GDA"
        and "웹검색완료" not in str(r.get("notes", ""))
    ]

    batch = targets[:limit]
    print(f"🌐 2단계 외부 웹 검색 보강 시작 (잔여 {len(targets)}곳 중 {len(batch)}곳 처리)...")
    cache = load_web_cache()

    matched_sitemap = 0
    closed_suspect = 0
    en_updated = 0

    for idx, r in enumerate(batch, 1):
        ko = r.get("ko_name", "")
        en = r.get("en_name", "")
        city = r.get("city", "")
        phone = r.get("phone", "").strip()
        num, street = extract_num_and_street(r.get("address", ""))

        query = f'"{phone}" {city} GA' if len(re.sub(r"\D", "", phone)) >= 10 else f'"{num} {street}" {en} {city} GA'
        res, from_cache = ddg_search(query, cache)
        if not from_cache:
            import time
            time.sleep(random.uniform(2.0, 3.5))

        combined_text = " ".join(res.get("titles", []) + res.get("snippets", [])).lower()
        is_closed = any(k in combined_text for k in ["permanently closed", "closed permanently", "this location has closed"])

        cand_names = extract_english_candidate_names(res.get("titles", []))
        found_slug = None

        if num and street and cand_names:
            building_slugs = [s for s in all_slugs if re.search(rf"(?:^|-){re.escape(num)}(?:-|$)", s) and street in s]
            for cn in cand_names:
                cn_toks = [w for w in re.findall(r"[a-z0-9]+", cn.lower()) if len(w) >= 3]
                for slug in building_slugs:
                    if any(t in slug for t in cn_toks):
                        found_slug = slug
                        break
                if found_slug:
                    break

        tag = " [캐시]" if from_cache else ""
        if found_slug:
            exact = slug_to_name(found_slug, num)
            r["health_exact_name"] = exact
            r["search_keyword"] = exact
            r["notes"] = f"웹검색완료_Sitemap매칭 ({found_slug})"
            matched_sitemap += 1
            print(f"[{idx}/{len(batch)}]{tag} ✅ #{r['master_index']:03d} {ko} -> {exact}")
        elif is_closed:
            r["notes"] = "웹검색완료_폐업표기확인 (Permanently Closed)"
            closed_suspect += 1
            print(f"[{idx}/{len(batch)}]{tag} 🚫 #{r['master_index']:03d} {ko} -> 폐업 확인됨")
        elif cand_names:
            r["search_keyword"] = cand_names[0]
            r["notes"] = f"웹검색완료_영문추출 ({cand_names[0]})"
            en_updated += 1
            print(f"[{idx}/{len(batch)}]{tag} 🔍 #{r['master_index']:03d} {ko} -> 영문후보: {cand_names[0]}")
        else:
            r["notes"] = "웹검색완료_정보없음"
            print(f"[{idx}/{len(batch)}]{tag} ⚠️ #{r['master_index']:03d} {ko} -> 검색 결과 없음")

        with open(MASTER_JSON, "w", encoding="utf-8") as f:
            json.dump(records, f, ensure_ascii=False, indent=2)

    print(f"\n=== 배치 완료! Sitemap매칭: {matched_sitemap}곳 | 폐업확인: {closed_suspect}곳 | 영문후보추출: {en_updated}곳 ===")

if __name__ == "__main__":
    main()

