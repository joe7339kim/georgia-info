import csv
import json
import os
import sys
from playwright.sync_api import sync_playwright
from extract_health_candidates import (
    MASTER_CSV,
    OUT_CANDIDATES,
    OUT_UNMATCHED,
    load_plaza_cache,
    process_targets,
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

    plaza_cache = load_plaza_cache()
    is_gwinnett = target_row.get("county", "").strip().lower() == "gwinnett"
    portal_type = "GNR" if is_gwinnett else "GA"
    url = (
        "https://" + "inspections.myhealthdepartment" + ".com/gwinnett-ga"
        if is_gwinnett
        else "https://" + "ga.healthinspections" + ".us/stateofgeorgia/"
    )

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            ignore_https_errors=True,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        )
        page = context.new_page()
        process_targets(
            page,
            portal_type,
            url,
            [target_row],
            existing_groups,
            plaza_cache,
            refresh_cache=True,
        )
        browser.close()

    # unmatched_candidates.csv 최신화
    unmatched = sorted(
        [v for v in existing_groups.values() if v.get("candidate_count", 0) == 0],
        key=lambda x: x.get("row_index", 0),
    )
    fields = ["row_index", "ko_name", "en_name", "city", "county", "address", "specialty", "phone"]
    with open(OUT_UNMATCHED, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for item in unmatched:
            w.writerow({k: item.get(k, "") for k in fields})

    print(f"✅ #{target_idx} ({target_row['ko_name']}) 새 주소 기준 후보 재검색 완료")


if __name__ == "__main__":
    main()

