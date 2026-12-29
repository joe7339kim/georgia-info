import json
import os
import re

MASTER_JSON = "raw_data/master_restaurants.json"
SITEMAP_CACHE = "raw_data/krud_sitemap_index.json"

MORE_UPDATES = {
    240: ("DO RE MI KARAOKE", "GNR", ""),
    241: ("DAN SUNG SA", "GNR", ""),
    370: ("KIMCHI RED", "DPH", ""),
    111: ("CHAI HONG CHINESE RESTAURANT", "GNR", "3131 Lawrenceville-Suwanee Rd Suite C-10, Suwanee, GA 30024"),
}

GENERIC_WORDS = {
    "korean", "japanese", "restaurant", "bbq", "bar", "grill", "house", "cafe", "bakery",
    "chicken", "tofu", "the", "and", "inc", "llc", "of", "in", "at", "duluth", "suwanee", "buford"
}

def extract_num(addr):
    m = re.match(r"^\s*(\d+)", str(addr or ""))
    return m.group(1) if m else ""

def slug_to_name(slug, num):
    if num and f"-{num}-" in slug:
        part = slug.split(f"-{num}-")[0]
    else:
        part = re.split(r"-\d{2,5}-", slug)[0]
    return " ".join(w.upper() for w in part.split("-") if w)

def main():
    with open(MASTER_JSON, "r", encoding="utf-8") as f:
        records = json.load(f)
    with open(SITEMAP_CACHE, "r", encoding="utf-8") as f:
        by_city = json.load(f)

    all_slugs = [it["slug"] for items in by_city.values() for it in items]

    updated_4 = 0
    filled_verified = 0

    for r in records:
        idx = r.get("master_index")
        status = r.get("verification_status")

        # 1. 추가 발굴 4곳 반영
        if idx in MORE_UPDATES:
            exact_name, reg, new_addr = MORE_UPDATES[idx]
            r["health_exact_name"] = exact_name
            r["search_keyword"] = exact_name
            r["regulator"] = reg
            if new_addr:
                r["address"] = new_addr
            r["notes"] = "동일건물 스캔 정밀 매칭 완료"
            updated_4 += 1

        # 2. 이미 확정된 verified 업소의 빈 health_exact_name 보강
        if status == "verified" and not r.get("health_exact_name"):
            num = extract_num(r.get("address", ""))
            raw_tokens = re.findall(r"[a-z0-9]+", f"{r.get('en_name','')} {r.get('search_keyword','')}".lower())
            toks = [w for w in raw_tokens if len(w) >= 3 and w not in GENERIC_WORDS]
            if num and toks:
                best_slug = None
                best_sc = 0
                for slug in all_slugs:
                    if not re.search(rf"(?:^|-){re.escape(num)}(?:-|$)", slug):
                        continue
                    matched = [t for t in toks if t in slug]
                    if matched:
                        sc = 50 + len(matched) * 25
                        if sc > best_sc:
                            best_sc = sc
                            best_slug = slug
                if best_slug:
                    r["health_exact_name"] = slug_to_name(best_slug, num)
                    filled_verified += 1

    with open(MASTER_JSON, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)

    v_total = sum(1 for r in records if r.get("verification_status") == "verified")
    v_exact = sum(1 for r in records if r.get("verification_status") == "verified" and r.get("health_exact_name"))
    t_total = sum(1 for r in records if r.get("verification_status") == "target")
    t_exact = sum(1 for r in records if r.get("verification_status") == "target" and r.get("health_exact_name"))

    print("=== 전체 정식 명칭(health_exact_name) 최종 집계 ===")
    print(f"  • 추가 발굴 4곳 반영 완료: {updated_4}곳")
    print(f"  • 확정 업소(verified) 정식 명칭 추가 보강: {filled_verified}곳")
    print(f"  • [확정 verified] 정식 명칭 보유: {v_exact} / {v_total}곳")
    print(f"  • [타겟 target]   정식 명칭 보유: {t_exact} / {t_total}곳")

if __name__ == "__main__":
    main()
