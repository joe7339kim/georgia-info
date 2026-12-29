import json

MASTER_JSON = "raw_data/master_restaurants.json"

UPDATES = {
    360: ("CM CHICKEN", "GNR"),
    185: ("TOFU AND GALBI", "DPH"),
    340: ("MISS GOGI", "DPH"),
    482: ("PELICANA CHICKEN", "DPH"),
}

def main():
    with open(MASTER_JSON, "r", encoding="utf-8") as f:
        records = json.load(f)

    updated = 0
    for r in records:
        idx = r.get("master_index")
        if idx in UPDATES:
            exact_name, reg = UPDATES[idx]
            r["health_exact_name"] = exact_name
            r["search_keyword"] = exact_name
            r["regulator"] = reg
            r["notes"] = "Sitemap 정밀 확인 완료"
            updated += 1
            print(f"[#{idx:03d}] {r['ko_name']} -> {exact_name} ({reg})")

    with open(MASTER_JSON, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)

    print(f"\n총 {updated}곳 정식 명칭 반영 완료!")

if __name__ == "__main__":
    main()
