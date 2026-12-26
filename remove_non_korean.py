import csv
import json
import os
import shutil
from datetime import datetime
from sync_all_restaurants import MASTER_CSV, OUT_REST_JSON

TARGET_NAMES = {"Louisiana Shack"}

def main():
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    shutil.copy2(MASTER_CSV, f"{MASTER_CSV}.bak_del_{ts}")
    shutil.copy2(OUT_REST_JSON, f"{OUT_REST_JSON}.bak_del_{ts}")

    # 1. master_restaurants.csv에서 삭제
    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fieldnames = [fn for fn in reader.fieldnames if fn]
        m_rows = list(reader)

    new_m_rows = []
    for row in m_rows:
        row.pop(None, None)
        if row.get("ko_name", "").strip() in TARGET_NAMES or row.get("en_name", "").strip() in TARGET_NAMES:
            print(f"🗑️ CSV 삭제 완료: {row.get('ko_name')} ({row.get('en_name')})")
            continue
        new_m_rows.append(row)

    with open(MASTER_CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(new_m_rows)

    # 2. data/restaurants.json에서 삭제 및 ID 순번 재정렬
    with open(OUT_REST_JSON, "r", encoding="utf-8") as f:
        restaurants = json.load(f)

    new_rest = []
    for item in restaurants:
        if item.get("ko_name", "").strip() in TARGET_NAMES or item.get("en_name", "").strip() in TARGET_NAMES:
            print(f"🗑️ JSON 삭제 완료: {item.get('ko_name')} ({item.get('en_name')})")
            continue
        new_rest.append(item)

    for idx, item in enumerate(new_rest, 1):
        city_slug = item.get("city", "").lower().replace(" ", "")
        item["id"] = f"dph-rest-{city_slug}-{idx:03d}"

    with open(OUT_REST_JSON, "w", encoding="utf-8") as f:
        json.dump(new_rest, f, ensure_ascii=False, indent=2)

    total_scored = sum(1 for r in new_rest if "/" in str(r.get("score_or_grade", "")))
    print(f"\n✅ 삭제 및 1:1 동기화 완료! (전체 식당: {len(new_rest)}곳 / 점수 공개: {total_scored}곳)")

if __name__ == "__main__":
    main()
