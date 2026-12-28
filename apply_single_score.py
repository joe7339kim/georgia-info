import csv
import json
import os
import sys
from sync_all_restaurants import (
    MASTER_CSV,
    OUT_REST_JSON,
    apply_score_update,
    extract_num,
    load_inspection_history,
    load_or_sync_restaurants,
    save_inspection_history,
)

def main():
    row_idx = int(sys.argv[1])
    score_str = sys.argv[2].strip()
    grade = sys.argv[3].strip()
    insp_date = sys.argv[4].strip()
    raw_snippet = sys.argv[5].strip()

    csv_ko = ""
    csv_num = ""
    csv_permit = ""
    csv_exact_name = ""
    if os.path.exists(MASTER_CSV):
        with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
            if 1 <= row_idx <= len(rows):
                r = rows[row_idx - 1]
                csv_ko = (r.get("ko_name") or "").strip()
                csv_num = extract_num(r.get("address") or "")
                csv_permit = (r.get("permit_number") or "").strip()
                csv_exact_name = (r.get("health_exact_name") or "").strip()

    restaurants = load_or_sync_restaurants()
    history = load_inspection_history()

    target = None
    for item in restaurants:
        if (item.get("ko_name") or "").strip() == csv_ko and extract_num(item.get("address") or "") == csv_num:
            target = item
            break

    if target is not None:
        if csv_permit:
            target["permit_number"] = csv_permit
        if csv_exact_name:
            target["health_exact_name"] = csv_exact_name
        if score_str.isdigit() and grade:
            apply_score_update(target, int(score_str), grade, insp_date, raw_snippet, history=history)

    with open(OUT_REST_JSON, "w", encoding="utf-8") as f:
        json.dump(restaurants, f, ensure_ascii=False, indent=2)
    save_inspection_history(history)

    print(f"✅ #{row_idx} ({csv_ko}) restaurants.json 및 inspection_history.json 즉시 반영 완료 (permit: {csv_permit or '없음'})")

if __name__ == "__main__":
    main()
