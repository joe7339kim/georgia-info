import json
import os
import sys
from sync_all_restaurants import (
    OUT_REST_JSON,
    apply_score_update,
    load_or_sync_restaurants,
)

def main():
    row_idx = int(sys.argv[1])
    score_str = sys.argv[2].strip()
    grade = sys.argv[3].strip()
    insp_date = sys.argv[4].strip()
    raw_snippet = sys.argv[5].strip()

    restaurants = load_or_sync_restaurants()
    if 1 <= row_idx <= len(restaurants):
        target = restaurants[row_idx - 1]
        if score_str.isdigit() and grade:
            apply_score_update(target, int(score_str), grade, insp_date, raw_snippet)

    with open(OUT_REST_JSON, "w", encoding="utf-8") as f:
        json.dump(restaurants, f, ensure_ascii=False, indent=2)

    print(f"✅ #{row_idx} restaurants.json 즉시 반영 완료")

if __name__ == "__main__":
    main()
