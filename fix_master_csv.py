import csv
import os
import re

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MASTER_CSV = os.path.join(BASE_DIR, "raw_data", "master_restaurants.csv")

def main():
    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    fixed_count = 0
    for r in rows:
        ko = r["ko_name"].strip()
        addr = r["address"].strip()
        orig_ko, orig_addr = ko, addr

        if "Sushi Buffet, Catering" in ko:
            r["ko_name"] = "차우킹 그릴 앤 부페"
            r["en_name"] = "Chow King Grill & Buffet"
            r["search_keyword"] = "Chow King"
        elif "무제한 차돌박이" in ko:
            r["ko_name"] = "강남 불고기"
            r["en_name"] = "Kangnam Bulgogi"
            r["search_keyword"] = "Kangnam"
        elif "100% Real Wagyu" in ko:
            r["ko_name"] = "칠칠공 BBQ"
            r["en_name"] = "770 BBQ"
            r["search_keyword"] = "770"
        elif ko == "타이거 K 컵밥":
            r["en_name"] = "Tiger K"
            r["search_keyword"] = "Tiger K"
        elif ko == "마루 코리안 비비큐":
            r["en_name"] = "Maru Korean BBQ"
            r["search_keyword"] = "Maru"
        elif ko == "수원갈비":
            r["city"] = "West Point"
            r["county"] = "Troup"

        # 주소 내 중복 단어/번지 정제
        addr = re.sub(r"^3360\s+3360\b", "3360", addr)
        addr = re.sub(r"^9292\s+구이구이\s+바베큐\s+한식\s+", "", addr)
        r["address"] = addr

        if r["ko_name"] != orig_ko or r["address"] != orig_addr or ko in ("타이거 K 컵밥", "마루 코리안 비비큐", "수원갈비"):
            fixed_count += 1
            print(f"✅ 보정됨: {r['ko_name']} | {r['search_keyword']} | {r['city']} | {r['address']}")

    fieldnames = ["ko_name", "en_name", "search_keyword", "city", "county", "address", "specialty", "phone"]
    with open(MASTER_CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"\n🎉 총 {fixed_count}건 보정 완료 -> {MASTER_CSV}")

if __name__ == "__main__":
    main()
