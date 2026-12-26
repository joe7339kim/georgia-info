import csv
import json
import os
import sys
from playwright.sync_api import sync_playwright
from extract_health_candidates import (
    BASE_DIR,
    MASTER_CSV,
    OUT_CANDIDATES,
    search_ga_candidates,
    search_gnr_candidates,
)

def main():
    if len(sys.argv) < 2:
        raise ValueError("row_index 인자가 필요합니다.")
    target_idx = int(sys.argv[1])

    target_row = None
    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        for idx, row in enumerate(csv.DictReader(f), 1):
            if idx == target_idx:
                row["_row_index"] = idx
                target_row = row
                break

    if not target_row:
        raise ValueError(f"#{target_idx} 행을 찾을 수 없습니다.")

    existing_groups = {}
    if os.path.exists(OUT_CANDIDATES):
        with open(OUT_CANDIDATES, "r", encoding="utf-8") as f:
            existing_groups = json.load(f)

    # 동일 row_index의 기존 후보 그룹 키 제거 후 새 주소로 재추출
    old_keys = [k for k, v in existing_groups.items() if v.get("row_index") == target_idx]
    for k in old_keys:
        del existing_groups[k]

    is_gwinnett = target_row.get("county", "").strip().lower() == "gwinnett"
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            ignore_https_errors=True,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        )
        page = context.new_page()
        if is_gwinnett:
            search_gnr_candidates(page, [target_row], existing_groups)
        else:
            search_ga_candidates(page, [target_row], existing_groups)
        browser.close()

    print(f"✅ #{target_idx} ({target_row['ko_name']}) 새 주소 기준 후보 재검색 완료")

if __name__ == "__main__":
    main()
