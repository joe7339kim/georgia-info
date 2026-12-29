import json

MASTER_JSON = "raw_data/master_restaurants.json"

DISCOVERED = {
    50: ("E GYU REVOLVING", "DPH", ""),
    51: ("E GYU REVOLVING SUSHI AND KOREAN BBQ", "DPH", ""),
    75: ("KOKO S SUSHI", "DPH", ""),
    126: ("KOQUIO", "GNR", ""),
    128: ("BBQ CHICKEN", "DPH", ""),
    135: ("BBQ OLIVE CHICKEN", "DPH", ""),
    162: ("WON MI CHAN BANG", "DPH", ""),
    184: ("TOPKANGSAN INC", "DPH", ""),
    194: ("HAE WOON DAE RESTAURANT", "DPH", ""),
    196: ("KOREAN RESTAURANT", "DPH", ""),
    209: ("IL MEE RESTAURANT", "DPH", ""),
    328: ("TWO SSAM KOREAN DISHES", "GNR", "2850 Lawrenceville-Suwanee Rd Suite F, Suwanee, GA 30024"),
    329: ("BBQ OLIVE CHICKEN", "GNR", "2850 Lawrenceville-Suwanee Rd Suite E, Suwanee, GA 30024"),
    345: ("JJAMPPONG ZIZON MEGAMART", "GNR", "2106 Pleasant Hill Rd Suite A-3, Duluth, GA 30096"),
    348: ("H AND W STEAK HOUSE", "GNR", ""),
    441: ("PARK 27 KOREAN BBQ CENTENNIAL PARK", "DPH", ""),
}

def main():
    with open(MASTER_JSON, "r", encoding="utf-8") as f:
        records = json.load(f)

    updated = 0
    for r in records:
        idx = r.get("master_index")
        if idx in DISCOVERED:
            exact_name, reg, new_addr = DISCOVERED[idx]
            r["health_exact_name"] = exact_name
            r["search_keyword"] = exact_name
            r["regulator"] = reg
            if new_addr:
                r["address"] = new_addr
            r["notes"] = "동일건물 Sitemap 정밀 발굴 완료"
            updated += 1
            print(f"[#{idx:03d}] {r['ko_name']} -> {exact_name} ({reg})")

    with open(MASTER_JSON, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)

    total_exact = sum(1 for r in records if r.get("verification_status") == "target" and r.get("health_exact_name"))
    print(f"\n총 {updated}곳 추가 발굴 반영 완료! (현재 정식 명칭 확보 target: 총 {total_exact}곳)")

if __name__ == "__main__":
    main()
