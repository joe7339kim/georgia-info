import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
MASTER_PATH = BASE_DIR / "raw_data" / "master_restaurants.json"

# 형식: master_index: ("공식_영문_등록명", "허가번호_또는_빈칸", "관할_또는_메모")
MALL_PATCHES = {
    # 1. 스와니 아씨몰 (1291 Old Peachtree Rd NW)
    11: ("PINOCCHIO", "", "Assi Plaza Food Court"),
    46: ("PHO & HIBACHI", "", "Assi Plaza Suite B4"),
    257: ("NAKWON RICE CAKE HOUSE", "", "GDA"),
    286: ("CAFE MOZART BAKERY", "", "Assi Plaza"),

    # 2. 스와니 H마트 (2700 Lawrenceville-Suwanee Rd)
    15: ("MANDOO", "", "H-Mart Suwanee Food Court"),
    387: ("BCD TOFU HOUSE", "", "H-Mart Suwanee Food Court"),
    388: ("YONG SU SAN", "", "H-Mart Suwanee Food Court"),
    389: ("SAKURA SUSHI", "", "H-Mart Suwanee Food Court"),
    390: ("KING JAJANG", "", "H-Mart Suwanee Food Court"),
    426: ("TOREORE", "", "H-Mart Suwanee"),
    480: ("TOUS LES JOURS", "", "H-Mart Suwanee"),

    # 3. 둘루스 H마트 (2550 Pleasant Hill Rd)
    261: ("NAKWON RICE CAKE", "", "GDA"),
    275: ("TOUS LES JOURS", "", "H-Mart Duluth"),
    481: ("MOZART BAKERY", "", "H-Mart Duluth"),

    # 4. 메가마트 (3750 Venture Dr) & 시온마켓 (2340 Pleasant Hill Rd) 직영 푸드홀
    391: ("MEGA MART", "", "GDA"),
    392: ("MEGA MART", "", "GDA"),
    393: ("MEGA MART", "", "GDA"),
    394: ("ZION MARKET", "", "GDA"),
    395: ("ZION MARKET", "", "GDA"),

    # 5. 존스크릭 H마트 (10820 Abbotts Bridge Rd) & 도라빌 H마트 (6035 Peachtree Rd)
    113: ("CHUI SUNG RU", "", "H-Mart Johns Creek"),
    285: ("TOUS LES JOURS", "", "H-Mart Doraville"),
    289: ("TOUS LES JOURS", "", "H-Mart Johns Creek"),
    396: ("H MART", "", "GDA"),
    397: ("H MART", "", "GDA"),
    436: ("MIGA", "", "H-Mart Johns Creek"),
    476: ("HANSEL & GRETEL BAKERY", "", "H-Mart Johns Creek"),
    482: ("PELICANA CHICKEN", "", "H-Mart Doraville"),
}

def main():
    with open(MASTER_PATH, "r", encoding="utf-8") as f:
        records = json.load(f)

    updated = 0
    for r in records:
        idx = r.get("master_index")
        if idx in MALL_PATCHES:
            exact_name, permit, note = MALL_PATCHES[idx]
            if exact_name:
                r["health_exact_name"] = exact_name.strip()
                r["search_keyword"] = exact_name.strip()
            if permit:
                r["permit_number"] = permit.strip()
            if note.upper() == "GDA":
                r["regulator"] = "GDA"
                r["notes"] = "마트 직영 푸드홀 또는 떡집 (GDA 우선 검증)"
            elif note:
                r["notes"] = note.strip()
            updated += 1
            print(f"[#{idx:03d}] {r['ko_name']} -> exact:'{exact_name}' | reg:{r['regulator']}")

    with open(MASTER_PATH, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)

    print(f"\n총 {updated}건 쇼핑몰 입점 업소 정보 업데이트 완료!")

if __name__ == "__main__":
    main()
