import csv
import glob
import json
import os
import shutil
from sync_all_restaurants import load_or_sync_restaurants, MASTER_CSV, OUT_REST_JSON

# 1. 직전 백업 파일(bak_dedup14_*)에서 최신 파일 찾아 복원
backups = sorted(glob.glob(f"{MASTER_CSV}.bak_dedup14_*"))
if not backups:
    backups = sorted(glob.glob(f"{MASTER_CSV}.bak_*"))

latest_bak = backups[-1]
shutil.copy2(latest_bak, MASTER_CSV)
print(f"🔄 백업에서 복원 완료: {latest_bak}")

# 2. 파일을 먼저 완전히 읽어서 메모리로 가져온 뒤 닫기
with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    fieldnames = [fn for fn in reader.fieldnames if fn]
    rows = list(reader)

# 3. remove_14_dups.py 대상 13건 + '도시 스시' 1건 = 총 14건 제거
DROP_TARGETS = [
    ("슈퍼 그랜드 부페", "1630 Pleasant Hill Rd. Duluth"),
    ("죠스 떡볶이 존스크릭", "10820 Abbotts Bridge"),
    ("중국집 (스와니)", "1291 Old Peachtree"),
    ("스와니 치킨 & 피자", "1291 Old Peachtree"),
    ("제이드 누들 하우스", "2550 Pleasant Hill Rd Suite 408"),
    ("도시 스시", "3473 Old Norcross"),
    ("삼봉냉면", "2820 Lawrenceville"),
    ("9292 샤브", "3780 Old Norcross"),
    ("678 코리안 바베큐", "3880 Satellite"),
    ("9292 코리안 바베큐 2호점", "3500 Gwinnett"),
    ("나주면옥", "3505 Gwinnett Place Dr NW, Duluth"),
    ("카우와우", "2820 Lawrenceville"),
    ("곱창살롱", "2820 Lawrenceville"),
    ("해와 달 카페", "3555 Gwinnett"),
]

cleaned = []
removed = 0
for r in rows:
    r.pop(None, None)
    ko = r.get("ko_name", "").strip()
    addr = r.get("address", "").strip()

    if any(ko == t_ko and addr.startswith(t_addr) for t_ko, t_addr in DROP_TARGETS):
        removed += 1
        continue

    if ko == "Super Hibachi Buffet" and "1630" in addr:
        r["ko_name"] = "슈퍼 히바치 부페"
    elif ko == "테이스트 오브 민" and "3360" in addr:
        r["phone"] = ""
    elif ko == "죠스 떡볶이" and "10820" in addr:
        r["address"] = "10820 Abbotts Bridge Rd #130, Johns Creek, GA 30097"
        r["phone"] = "(470) 889-2015"
    elif ko == "강호동 678" and "3880" in addr:
        r["phone"] = "(678) 417-6780"

    cleaned.append(r)

with open(MASTER_CSV, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(cleaned)

# 4. restaurants.json 1:1 동기화 (기존 145곳 위생점수는 load_or_sync_restaurants가 자동 보존)
restaurants = load_or_sync_restaurants()
with open(OUT_REST_JSON, "w", encoding="utf-8") as f:
    json.dump(restaurants, f, ensure_ascii=False, indent=2)

scored = sum(1 for x in restaurants if "/" in str(x.get("score_or_grade", "")))
print(f"✅ 완벽 복원 및 정리 완료! (중복 제거: {removed}건 / 최종 식당: {len(restaurants)}곳 / 점수 확보: {scored}곳)")
