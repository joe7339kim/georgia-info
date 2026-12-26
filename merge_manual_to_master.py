import csv
import json
import os
import re

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SAMPLE_PATH = os.path.join(BASE_DIR, "sample_data.json")
MASTER_CSV = os.path.join(BASE_DIR, "raw_data", "master_restaurants.csv")

def extract_num(addr):
    m = re.match(r"^\s*(\d+)", str(addr))
    return m.group(1) if m else ""

def norm_brand(name):
    s = str(name).lower()
    s = re.sub(r"\([^)]*\)", "", s)
    s = re.sub(
        r"\b(korean|restaurant|bbq|bar|grill|house|cafe|bakery|chicken|tofu|duluth|suwanee|buford|johns|creek|alpharetta|cumming|doraville|norcross|atlanta)\b",
        "",
        s,
    )
    return re.sub(r"[^a-z0-9가-힣]", "", s)

def main():
    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        master_rows = list(csv.DictReader(f))

    # 기존 master_restaurants.csv의 번지+상호 인덱싱
    existing_keys = set()
    for r in master_rows:
        num = extract_num(r["address"])
        b_ko = norm_brand(r["ko_name"])
        b_en = norm_brand(r["en_name"])
        if num and b_ko:
            existing_keys.add((num, b_ko))
        if num and b_en:
            existing_keys.add((num, b_en))

    with open(SAMPLE_PATH, "r", encoding="utf-8") as f:
        sample_data = json.load(f)

    added_items = []
    for item in sample_data:
        if item.get("category") != "restaurant":
            continue

        ko = item.get("ko_name", "").strip()
        en = item.get("en_name", "").strip()
        city = item.get("city", "").strip()
        county = item.get("county", "").strip()
        addr = item.get("address", "").strip()
        num = extract_num(addr)
        b_ko = norm_brand(ko)
        b_en = norm_brand(en)

        # 이미 master_restaurants.csv에 있는 식당인지 중복 검사
        is_dup = False
        for (e_num, e_brand) in existing_keys:
            if num and num == e_num and e_brand:
                if (b_ko and (b_ko == e_brand or b_ko in e_brand or e_brand in b_ko)) or \
                   (b_en and len(b_en) >= 3 and (b_en == e_brand or b_en in e_brand or e_brand in b_en)):
                    is_dup = True
                    break

        if is_dup:
            continue

        # 검색 키워드 정제 (한글만 있는 경우 비움, 영문명 있으면 활용)
        kw = en if (en and not re.search(r"[가-힣]", en)) else ""
        spec = "한식 · 고기구이"
        if isinstance(item.get("dining_metrics"), dict):
            hist = item["dining_metrics"].get("history", "")
            if "·" in hist and "정기점검" not in hist:
                spec = hist.split("·")[0].strip()
        if "베이커리" in ko or "Bakery" in en or "Cafe" in en:
            spec = "카페 · 베이커리 · 떡집"

        new_row = {
            "ko_name": ko,
            "en_name": en or ko,
            "search_keyword": kw,
            "city": city,
            "county": county,
            "address": addr,
            "specialty": spec,
            "phone": item.get("phone", ""),
        }
        master_rows.append(new_row)
        added_items.append(new_row)

        if num and b_ko:
            existing_keys.add((num, b_ko))
        if num and b_en:
            existing_keys.add((num, b_en))

    fieldnames = ["ko_name", "en_name", "search_keyword", "city", "county", "address", "specialty", "phone"]
    with open(MASTER_CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(master_rows)

    print(f"✅ 기존 고유 식당 {len(added_items)}곳 추가 완료! (총 {len(master_rows)}곳)")
    for a in added_items:
        print(f"  + {a['ko_name']} ({a['en_name']}) | {a['city']} | {a['address']}")

if __name__ == "__main__":
    main()
