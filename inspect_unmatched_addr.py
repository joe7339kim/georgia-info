import json
import os
import re

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MASTER_JSON = os.path.join(BASE_DIR, "raw_data", "master_restaurants.json")
SITEMAP_CACHE = os.path.join(BASE_DIR, "raw_data", "krud_sitemap_index.json")
OUT_TXT = os.path.join(BASE_DIR, "raw_data", "unmatched_addr_candidates.txt")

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
    street_core = words[0] if words else ""
    return num, street_core

def main():
    with open(MASTER_JSON, "r", encoding="utf-8") as f:
        records = json.load(f)
    with open(SITEMAP_CACHE, "r", encoding="utf-8") as f:
        by_city = json.load(f)

    all_slugs = [it["slug"] for items in by_city.values() for it in items]

    lines = []
    found_any = 0
    empty_any = 0

    for r in records:
        if r.get("verification_status") != "target":
            continue
        if r.get("health_exact_name"):
            continue
        if str(r.get("regulator", "")).upper() == "GDA":
            continue

        idx = r.get("master_index")
        ko = r.get("ko_name", "")
        en = r.get("en_name", "")
        addr = r.get("address", "")
        num, street = extract_num_and_street(addr)

        hits = []
        if num and street:
            for slug in all_slugs:
                if re.search(rf"(?:^|-){re.escape(num)}(?:-|$)", slug) and street in slug:
                    hits.append(slug)

        if hits:
            found_any += 1
            lines.append(f"[#{idx:03d}] {ko} ({en}) | {addr}")
            for h in hits[:8]:
                lines.append(f"      -> {h}")
        else:
            empty_any += 1
            lines.append(f"[#{idx:03d}] {ko} ({en}) | {addr}  ==> (동일 건물 Sitemap 0건)")

    report = "\n".join(lines)
    with open(OUT_TXT, "w", encoding="utf-8") as f:
        f.write(report)

    print(f"=== 미매칭 일반 식당 {found_any + empty_any}곳 동일 건물 Sitemap 스캔 완료 ===")
    print(f"  • 동일 건물 등록 업소 발견: {found_any}곳 (법인명/상호 변경 확인 가능)")
    print(f"  • 동일 건물 Sitemap 0건: {empty_any}곳 (폐업 또는 미등록 유력)")
    print(f"  • 전체 리포트 저장: {OUT_TXT}\n")
    print("\n".join(lines[:45]))

if __name__ == "__main__":
    main()
