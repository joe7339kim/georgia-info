import json
import os
import re

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MASTER_JSON = os.path.join(BASE_DIR, "raw_data", "master_restaurants.json")
SITEMAP_CACHE = os.path.join(BASE_DIR, "raw_data", "krud_sitemap_index.json")

# 1. 동일 번지수의 전혀 다른 가게로 오매칭된 인덱스 목록 (강제 초기화)
WRONG_MATCH_INDICES = {
    209, 276, 352, 354, 360, 387, 388, 389, 397, 412, 416, 417, 441
}

# 2. 실제 보건국(GNR/DPH) 관할인데 GDA로 잘못 태깅된 업소 복구 목록
FORCE_HEALTH_REGULATOR = {
    8, 11, 15, 226, 233, 268, 313, 332, 337, 343, 422, 423, 426, 427, 438,
    446, 451, 452, 453, 454, 455, 456, 457, 461, 465, 466, 468, 469, 470, 472, 484
}

ALIAS_TOKENS = {
    "bb.q": ["bbq"],
    "bb q": ["bbq"],
    "jjamppong": ["jjampong", "jjamppong"],
    "bultaneun": ["gopchang", "fire"],
    "kang": ["kangs", "kang"],
    "charkor": ["charkor", "char"],
    "kpot": ["kpot"],
    "twoha": ["twoha", "twohas"],
}

GENERIC_WORDS = {
    "korean", "japanese", "restaurant", "bbq", "bar", "grill", "house", "cafe", "bakery",
    "chicken", "tofu", "the", "and", "inc", "llc", "of", "in", "at", "duluth", "suwanee", "buford", "mart", "hmart"
}

def extract_street_num(addr):
    m = re.match(r"^\s*(\d+)", str(addr or ""))
    return m.group(1) if m else ""

def get_strict_tokens(item):
    raw = f"{item.get('en_name','')} {item.get('search_keyword','')}".lower()
    raw = raw.replace("bb.q", "bbq").replace("bb q", "bbq")
    words = re.findall(r"[a-z0-9]+", raw)
    toks = [w for w in words if len(w) >= 3 and w not in GENERIC_WORDS]
    expanded = list(toks)
    for t in toks:
        expanded.extend(ALIAS_TOKENS.get(t, []))
    return list(dict.fromkeys(expanded))

def slug_to_clean_name(slug, street_num):
    if street_num and f"-{street_num}-" in slug:
        name_part = slug.split(f"-{street_num}-")[0]
    else:
        name_part = re.split(r"-\d{2,5}-", slug)[0]
    return " ".join(w.upper() for w in name_part.split("-") if w)

def find_best_slug(item, all_entries):
    num = extract_street_num(item.get("address", ""))
    tokens = get_strict_tokens(item)
    if not num or not tokens:
        return None
    best_slug = None
    best_sc = 0
    for _, slug in all_entries:
        if not re.search(rf"(?:^|-){re.escape(num)}(?:-|$)", slug):
            continue
        matched = [t for t in tokens if re.search(rf"(?:^|-){re.escape(t)}(?:-|$)", slug)]
        if not matched:
            continue
        sc = 50 + len(matched) * 25
        if sc > best_sc:
            best_sc = sc
            best_slug = slug
    return best_slug

def main():
    with open(MASTER_JSON, "r", encoding="utf-8") as f:
        records = json.load(f)

    by_city = {}
    if os.path.exists(SITEMAP_CACHE):
        with open(SITEMAP_CACHE, "r", encoding="utf-8") as f:
            by_city = json.load(f)

    all_entries = [(c_slug, it["slug"]) for c_slug, items in by_city.items() for it in items]

    fixed_wrong = 0
    fixed_reg = 0
    new_target_matched = 0
    verified_filled = 0

    for r in records:
        status = r.get("verification_status")
        if status == "deleted":
            continue

        idx = r.get("master_index")
        num = extract_street_num(r.get("address", ""))

        # [A] 이미 확정된 verified 업소의 빈 health_exact_name만 안전 보강
        if status == "verified":
            if not r.get("health_exact_name"):
                best_slug = find_best_slug(r, all_entries)
                if best_slug:
                    r["health_exact_name"] = slug_to_clean_name(best_slug, num)
                    verified_filled += 1
            continue

        if status != "target":
            continue

        county = str(r.get("county", "")).strip().lower()
        default_reg = "GNR" if county == "gwinnett" else "DPH"

        # [B] 오매칭 14건 초기화
        if idx in WRONG_MATCH_INDICES:
            r["health_exact_name"] = ""
            r["search_keyword"] = r.get("en_name", "")
            r["notes"] = "오매칭 초기화 (번지수/보건국 직접조회 필요)"
            fixed_wrong += 1

        # [C] GDA로 잘못 표기된 일반 식당을 보건국 관할로 복구
        if idx in FORCE_HEALTH_REGULATOR or "KrudAlert Sitemap 매칭" in str(r.get("notes", "")):
            if r.get("regulator") == "GDA" and idx not in {387, 388, 389, 397, 426}:
                r["regulator"] = default_reg
                fixed_reg += 1

        # [D] 빈 health_exact_name에 대해 엄격한 토큰+번지수 재매칭
        if not r.get("health_exact_name"):
            best_slug = find_best_slug(r, all_entries)
            if best_slug:
                exact_name = slug_to_clean_name(best_slug, num)
                r["health_exact_name"] = exact_name
                r["search_keyword"] = exact_name
                r["regulator"] = default_reg
                r["notes"] = f"KrudAlert Sitemap 정밀매칭 ({best_slug})"
                new_target_matched += 1
                print(f"  + [신규정밀매칭] #{idx:03d} {r['ko_name']} -> {exact_name}")

    with open(MASTER_JSON, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)

    total_exact = sum(1 for r in records if r.get("verification_status") == "target" and r.get("health_exact_name"))
    total_gda = sum(1 for r in records if r.get("verification_status") == "target" and r.get("regulator") == "GDA")
    print(f"\n=== 정밀 교정 및 확정 업소 보강 완료 ===")
    print(f"  • 기존 확정(verified) 업소 정식 명칭 보강: {verified_filled}곳")
    print(f"  • 오매칭 초기화: {fixed_wrong}건")
    print(f"  • GDA->보건국(GNR/DPH) 관할 복구: {fixed_reg}건")
    print(f"  • target 추가 정밀 매칭 성공: {new_target_matched}건")
    print(f"  • 현재 target 중 정확한 상호 확보(health_exact_name): 총 {total_exact}곳")
    print(f"  • 현재 target 중 농무부(GDA) 조회 대상: 총 {total_gda}곳")

if __name__ == "__main__":
    main()
