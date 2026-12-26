import csv, json, os, re, shutil
from datetime import datetime
from sync_all_restaurants import load_or_sync_restaurants, MASTER_CSV, OUT_REST_JSON

NEW_8 = [
    {"ko_name": "비그린 비건 퓨전", "en_name": "VeGreen Vegan Fusion Restaurant", "search_keyword": "VeGreen", "city": "Duluth", "county": "Gwinnett", "address": "3780 Old Norcross Rd, Duluth, GA 30096", "phone": "(770) 495-8820", "specialty": "한식 · 아시안 퓨전"},
    {"ko_name": "티 드립 (둘루스)", "en_name": "Tea Drip", "search_keyword": "Tea Drip", "city": "Duluth", "county": "Gwinnett", "address": "3675 Satellite Blvd, Duluth, GA 30096", "phone": "(770) 837-0493", "specialty": "카페 · 보바/디저트"},
    {"ko_name": "티바 (둘루스)", "en_name": "TBaar", "search_keyword": "TBaar", "city": "Duluth", "county": "Gwinnett", "address": "3780 Old Norcross Rd, Duluth, GA 30096", "phone": "", "specialty": "카페 · 보바/주스"},
    {"ko_name": "스시 나미 (스와니)", "en_name": "Sushi Nami", "search_keyword": "Sushi Nami", "city": "Suwanee", "county": "Gwinnett", "address": "4369 Suwanee Dam Rd, Suwanee, GA 30024", "phone": "(470) 323-4093", "specialty": "일식 · 스시"},
    {"ko_name": "스시 유카", "en_name": "Sushi Yuka: Roll & Pho", "search_keyword": "Sushi Yuka", "city": "Suwanee", "county": "Gwinnett", "address": "1197 Old Peachtree Rd NW, Suwanee, GA 30024", "phone": "", "specialty": "일식 · 스시/롤"},
    {"ko_name": "공차 (스와니)", "en_name": "Gong Cha", "search_keyword": "Gong Cha", "city": "Suwanee", "county": "Gwinnett", "address": "1299 Old Peachtree Rd NW, Suwanee, GA 30024", "phone": "", "specialty": "카페 · 보바/티"},
    {"ko_name": "타이거 슈가 (존스크릭)", "en_name": "Tiger Sugar", "search_keyword": "Tiger Sugar", "city": "Johns Creek", "county": "Fulton", "address": "10820 Abbotts Bridge Rd, Johns Creek, GA 30097", "phone": "(678) 620-3030", "specialty": "카페 · 보바/디저트"},
    {"ko_name": "스시 스모 (알파레타)", "en_name": "Sushi Sumo", "search_keyword": "Sushi Sumo", "city": "Alpharetta", "county": "Fulton", "address": "3005 Old Alabama Rd, Alpharetta, GA 30022", "phone": "(770) 752-8488", "specialty": "일식 · 스시"},
]

ts = datetime.now().strftime("%Y%m%d_%H%M%S")
shutil.copy2(MASTER_CSV, f"{MASTER_CSV}.bak_deep8_{ts}")

with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    fieldnames = [fn for fn in reader.fieldnames if fn]
    rows = list(reader)

existing_keys = {
    (re.match(r"^\d+", r["address"]).group(0), re.sub(r"[^a-z0-9]", "", r["en_name"].lower())[:5])
    for r in rows if re.match(r"^\d+", str(r.get("address", "")))
}

added = 0
for item in NEW_8:
    num = re.match(r"^\d+", item["address"]).group(0)
    key = (num, re.sub(r"[^a-z0-9]", "", item["en_name"].lower())[:5])
    if key in existing_keys:
        continue
    existing_keys.add(key)
    new_row = {fn: "" for fn in fieldnames}
    new_row.update(item)
    rows.append(new_row)
    added += 1

with open(MASTER_CSV, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)

restaurants = load_or_sync_restaurants()
with open(OUT_REST_JSON, "w", encoding="utf-8") as f:
    json.dump(restaurants, f, ensure_ascii=False, indent=2)

print(f"✅ {added}곳 추가 병합 완료! (전체 식당: {len(restaurants)}곳)")
