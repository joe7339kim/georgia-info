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
    limit = 15
    for arg in sys.argv:
        if arg.startswith("--limit="):
            limit = int(arg.split("=")[1])

    if not os.path.exists(OUT_CANDIDATES):
        print("⚠️ health_candidates.json 파일이 없습니다.")
        return

    with open(OUT_CANDIDATES, "r", encoding="utf-8") as f:
        existing_groups = json.load(f)

    # 비귀넷(GA DPH) 중 후보 0건이거나 최고 신뢰도가 80점 미만(엉뚱한 후보만 잡힌 경우)인 row_index 추출
    recheck_row_indices = set()
    for v in existing_groups.values():
        if str(v.get("county", "")).strip().lower() == "gwinnett":
            continue
        cands = v.get("candidates") or []
        max_conf = max((int(c.get("confidence", 0)) for c in cands), default=0)
        if max_conf < 80:
            recheck_row_indices.add(v.get("row_index"))

    if not recheck_row_indices:
        print("✅ 재검색할 비귀넷 저신뢰도/0건 업소가 없습니다.")
        return

    targets = []
    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        for idx, row in enumerate(csv.DictReader(f), 1):
            if idx in recheck_row_indices:
                reg = row.get("regulator", "").strip().upper()
                exact = row.get("health_exact_name", "").strip()
                if reg not in ("GDA", "DELETE") and not exact:
                    row["_row_index"] = idx
                    targets.append(row)

    total_targets = len(targets)
    if limit > 0:
        targets = targets[:limit]

    print(f"🔎 비귀넷(GA DPH) 저신뢰도/0건 안전 재추출 시작 (대상 {total_targets}곳 중 이번 배치 {len(targets)}곳)...")
    plaza_cache = load_plaza_cache()
    ga_url = "https://" + "ga.healthinspections" + ".us/stateofgeorgia/"

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                ignore_https_errors=True,
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            )
            page = context.new_page()
            process_targets(
                page,
                "GA",
                ga_url,
                targets,
                existing_groups,
                plaza_cache,
                refresh_cache=True,
            )
            browser.close()
    except SystemExit as e:
        if e.code == 43:
            print("🛑 보건국 서버 일시 차단(403) 감지로 안전 중단되었습니다. 지금까지 처리된 데이터는 저장되었으며 1~2분 후 재실행하시면 이어집니다.")
            sys.exit(43)
        raise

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

    upgraded = sum(
        1 for row in targets
        for v in existing_groups.values()
        if v.get("row_index") == row["_row_index"]
        and max((int(c.get("confidence", 0)) for c in (v.get("candidates") or [])), default=0) >= 80
    )
    print(f"\n✅ 배치 완료! 이번 {len(targets)}곳 중 {upgraded}곳이 고신뢰도(80점 이상)로 복구되었습니다! (남은 대상: {max(0, total_targets - len(targets))}곳)")

if __name__ == "__main__":
    main()
