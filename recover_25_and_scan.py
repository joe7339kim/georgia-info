import json
import os
import re

MASTER_JSON = "raw_data/master_restaurants.json"
SITEMAP_CACHE = "raw_data/krud_sitemap_index.json"

# GDA로 잘못 분류된 일반 식당·주점·카페 25곳 복구 목록
RECOVER_IDS = {
    19, 20, 64, 92, 113, 225, 227, 228, 229, 230, 232, 235,
    237, 238, 239, 240, 241, 243, 246, 248, 251, 370, 390, 414, 436
}

# 동일 건물 스캔으로 이미 확인된 정식 등록명 매핑
KNOWN_EXACT = {
    19: "SIMFULL",  # simfull-2855-lawrenceville-suwanee-rd-suite-910-suwanee
}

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

def main():
    with open(MASTER_JSON, "r", encoding="utf-8") as f:
        records = json.load(f)
    with open(SITEMAP_CACHE, "r", encoding="utf-8") as f:
        by_city = json.load(f)

    all_slugs = [it["slug"] for items in by_city.values() for it in items]

    recovered_cnt = 0
    matched_cnt = 0

    print("=== GDA 오분류 25곳 복구 및 Sitemap 동일건물 스캔 ===\n")
    for r in records:
        idx = r.get("master_index")
        if idx not in RECOVER_IDS:
            continue

        county = str(r.get("county", "")).strip().lower()
        # #370 김치레드 존스크릭은 주소가 Suwanee(Forsyth)이므로 DPH 적용
        reg = "GNR" if county == "gwinnett" else "DPH"
        r["regulator"] = reg
        recovered_cnt += 1

        if idx in KNOWN_EXACT:
            r["health_exact_name"] = KNOWN_EXACT[idx]
            r["search_keyword"] = KNOWN_EXACT[idx]
            r["notes"] = "GDA 오분류 복구 및 Sitemap 정식명칭 매칭"
            matched_cnt += 1
            print(f"[#{idx:03d}] {r['ko_name']} -> 복구({reg}) + 정식명칭 확보: {KNOWN_EXACT[idx]}")
            continue

        r["notes"] = f"GDA 오분류 복구({reg})"
        num, street = extract_num_and_street(r.get("address", ""))
        hits = []
        if num and street:
            hits = [s for s in all_slugs if re.search(rf"(?:^|-){num}(?:-|$)", s) and street in s]

        if hits:
            print(f"[#{idx:03d}] {r['ko_name']} ({r['address']}) -> 복구({reg}) | 동일건물 후보:")
            for h in hits[:6]:
                print(f"       - {h}")
        else:
            print(f"[#{idx:03d}] {r['ko_name']} ({r['address']}) -> 복구({reg}) | 동일건물 Sitemap 0건")

    with open(MASTER_JSON, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)

    gda_left = sum(1 for r in records if r.get("verification_status") == "target" and r.get("regulator") == "GDA")
    print(f"\n✅ 복구 완료: {recovered_cnt}곳 (정식명칭 즉시확보 {matched_cnt}곳) | 남은 진짜 GDA 대상: {gda_left}곳")

if __name__ == "__main__":
    main()
