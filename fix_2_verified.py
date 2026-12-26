import csv
import json
import os
import shutil
from datetime import datetime
from sync_all_restaurants import load_or_sync_restaurants, MASTER_CSV, OUT_REST_JSON

def main():
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    shutil.copy2(MASTER_CSV, f"{MASTER_CSV}.bak_2fix_{ts}")

    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fieldnames = [fn for fn in reader.fieldnames if fn]
        rows = list(reader)

    cleaned_rows = []
    for r in rows:
        r.pop(None, None)
        ko = r.get("ko_name", "").strip()
        addr = r.get("address", "").strip()

        # 1) OSM 번지수 오기입 중복 레코드(2820 Lawrenceville Suwanee Rd) 제거
        if ko == "올댓 코리안 바베큐" and addr.startswith("2820"):
            print(f"🗑️ 중복 제거: {ko} ({addr})")
            continue

        # 2) 미스 고기 BBQ 도시·카운티 교정 (Atlanta/Fulton -> Doraville/DeKalb)
        if ko == "미스 고기 BBQ" and "6035" in addr:
            r["city"] = "Doraville"
            r["county"] = "DeKalb"
            r["address"] = "6035 Peachtree Rd Ste C115, Doraville, GA 30360"
            print(f"🔧 도시/카운티 교정: {ko} -> Doraville / DeKalb ({r['address']})")

        cleaned_rows.append(r)

    with open(MASTER_CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(cleaned_rows)

    restaurants = load_or_sync_restaurants()
    with open(OUT_REST_JSON, "w", encoding="utf-8") as f:
        json.dump(restaurants, f, ensure_ascii=False, indent=2)

    print(f"\n✅ 반영 완료! 전체 식당: {len(restaurants)}곳 (1:1 동기화 완료)")

if __name__ == "__main__":
    main()
