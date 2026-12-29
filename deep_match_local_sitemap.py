import json
import re
from difflib import SequenceMatcher

MASTER_JSON = "raw_data/master_restaurants.json"
SITEMAP_CACHE = "raw_data/krud_sitemap_index.json"

STREET_SUFFIXES = {
    "rd", "road", "st", "street", "blvd", "boulevard", "ave", "avenue",
    "hwy", "highway", "pkwy", "parkway", "dr", "drive", "ln", "lane", "way", "cir", "ct", "pl",
    "nw", "ne", "sw", "se", "n", "s", "e", "w"
}

ASIAN_HINTS = {
    "korean", "bbq", "sushi", "pho", "tofu", "pocha", "chicken", "katsu", "ramen",
    "noodle", "hibachi", "teriyaki", "asian", "kimbap", "boba", "tea", "hotpot", "jokbal", "bossam"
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

def compact_str(s):
    return re.sub(r"[^a-z0-9]", "", str(s or "").lower())

def main():
    with open(MASTER_JSON, "r", encoding="utf-8") as f:
        records = json.load(f)
    with open(SITEMAP_CACHE, "r", encoding="utf-8") as f:
        by_city = json.load(f)

    all_slugs = [it["slug"] for items in by_city.values() for it in items]
    matched_cnt = 0

    for r in records:
        if r.get("verification_status") != "target":
            continue
        if r.get("health_exact_name"):
            continue
        if str(r.get("regulator", "")).upper() == "GDA":
            continue

        idx = r.get("master_index")
        num, street = extract_num_and_street(r.get("address", ""))
        if not num or not street:
            continue

        # 동일 번지수 + 도로명 후보 슬러그 수집
        building_slugs = [
            s for s in all_slugs
            if re.search(rf"(?:^|-){re.escape(num)}(?:-|$)", s) and street in s
        ]
        if not building_slugs:
            continue

        target_compact = compact_str(f"{r.get('en_name','')} {r.get('search_keyword','')}")
        best_slug = None
        best_score = 0.0
        reason = ""

        for slug in building_slugs:
            cand_name = slug_to_name(slug, num)
            cand_compact = compact_str(cand_name)
            if not cand_compact:
                continue

            # 1) 공백 제거 후 포함 여부 (예: Don Dwaeji -> DONDWAEJI)
            if len(target_compact) >= 5 and (target_compact in cand_compact or cand_compact in target_compact):
                best_slug = slug
                best_score = 0.95
                reason = "공백제거일치"
                break

            # 2) 철자 유사도 (음차 변형: Gyodong vs Kyodong 등)
            ratio = SequenceMatcher(None, target_compact, cand_compact).ratio()
            if ratio >= 0.72 and ratio > best_score:
                best_slug = slug
                best_score = ratio
                reason = f"철자유사도({ratio:.2f})"

        # 3) 유사도 매칭 실패 시, 동일 건물에 한식/아시안 키워드 식당이 단 1곳뿐이면 매칭
        if not best_slug:
            asian_cands = [
                s for s in building_slugs
                if any(h in slug_to_name(s, num).lower() for h in ASIAN_HINTS)
            ]
            if len(asian_cands) == 1:
                best_slug = asian_cands[0]
                best_score = 0.80
                reason = "동일건물_아시안단독입점"

        if best_slug:
            exact_name = slug_to_name(best_slug, num)
            r["health_exact_name"] = exact_name
            r["search_keyword"] = exact_name
            r["notes"] = f"로컬심화매칭({reason}: {best_slug})"
            matched_cnt += 1
            print(f"[#{idx:03d}] {r['ko_name']} ({r['en_name']}) -> {exact_name} [{reason}]")

    with open(MASTER_JSON, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)

    rem_empty = sum(
        1 for r in records
        if r.get("verification_status") == "target"
        and not r.get("health_exact_name")
        and str(r.get("regulator", "")).upper() != "GDA"
    )
    print(f"\n=== 1단계 로컬 Sitemap 심화 매칭 완료 ===")
    print(f"  • 추가 정식 명칭 확보: {matched_cnt}곳")
    print(f"  • 이제 남은 일반 미매칭 (2단계 외부 웹 검색 대상): {rem_empty}곳")

if __name__ == "__main__":
    main()
