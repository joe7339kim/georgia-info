import csv
import json
import os
import shutil
from sync_all_restaurants import (
    MASTER_CSV,
    OUT_REST_JSON,
    extract_num,
    extract_permit_number,
)

BAK_CSV = MASTER_CSV + ".bak"
TMP_CSV = MASTER_CSV + ".tmp"


def main():
    if not os.path.exists(OUT_REST_JSON) or not os.path.exists(MASTER_CSV):
        print("❌ 필요한 데이터 파일(restaurants.json 또는 master_restaurants.csv)이 없습니다.")
        return

    with open(OUT_REST_JSON, "r", encoding="utf-8") as f:
        restaurants = json.load(f)

    permit_by_key = {}
    for item in restaurants:
        raw = item.get("raw_details", "")
        permit = extract_permit_number(raw) or str(item.get("permit_number", "")).strip()
        if permit:
            ko = str(item.get("ko_name", "")).strip()
            snum = extract_num(item.get("address", ""))
            permit_by_key[(ko, snum)] = permit

    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        headers = list(reader.fieldnames or [])
        rows = list(reader)

    if "permit_number" not in headers:
        headers.append("permit_number")

    shutil.copy2(MASTER_CSV, BAK_CSV)
    updated = 0
    for r in rows:
        ko = str(r.get("ko_name", "")).strip()
        snum = extract_num(r.get("address", ""))
        existing = str(r.get("permit_number", "")).strip()
        found = permit_by_key.get((ko, snum), "")
        if found and existing != found:
            r["permit_number"] = found
            updated += 1
        elif "permit_number" not in r:
            r["permit_number"] = existing

    with open(TMP_CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)

    os.replace(TMP_CSV, MASTER_CSV)
    print(f"✅ Permit Number 백필 완료! 신규 기록: {updated}곳 (백업: {BAK_CSV})")


if __name__ == "__main__":
    main()
