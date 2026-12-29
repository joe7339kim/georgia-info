import json

MASTER_JSON = "raw_data/master_restaurants.json"

MORE_UPDATES = {
    240: ("DO RE MI KARAOKE", "GNR", ""),
    241: ("DAN SUNG SA", "GNR", ""),
    370: ("KIMCHI RED", "DPH", ""),
    111: ("CHAI HONG CHINESE RESTAURANT", "GNR", "3131 Lawrenceville-Suwanee Rd Suite C-10, Suwanee, GA 30024"),
}

def main():
    with open(MASTER_JSON, "r", encoding="utf-8") as f:
        records = json.load(f)

    updated = 0
    for r in records:
        idx = r.get("master_index")
        if idx in MORE_UPDATES:
            exact_name, reg, new_addr = MORE_UPDATES[idx]
            r["health_exact_name"] = exact_name
            r["search_keyword"] = exact_name
            r["regulator"] = reg
            if new_addr:
                r["address"] = new_addr
            r["notes"] = "동일건물 스캔 정밀 매칭 완료"
            updated += 1
            print(f"[#{idx:03d}] {r['ko_name']} -> {exact_name} ({reg})")

    with open(MASTER_JSON, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)

    total_exact = sum(1 for r in records if r.get("verification_status") == "target" and r.get("health_exact_name"))
    total_gda = sum(1 for r in records if r.get("verification_status") == "target" and r.get("regulator") == "GDA")
    print(f"\n총 {updated}곳 추가 반영 완료! (정식명칭 확보 target: {total_exact}곳 / 남은 GDA 대상: {total_gda}곳)")

if __name__ == "__main__":
    main()
