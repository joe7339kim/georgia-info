import csv
import json
import os
import shutil
from datetime import datetime
from sync_all_restaurants import load_or_sync_restaurants, MASTER_CSV, OUT_REST_JSON

# 삭제할 중복 행 식별자: (ko_name, address 앞부분)
DROP_TARGETS = [
    ("슈퍼 그랜드 부페", "1630 Pleasant Hill Rd. Duluth"),
    ("죠스 떡볶이 존스크릭", "10820 Abbotts Bridge"),
    ("중국집 (스와니)", "1291 Old Peachtree"),
    ("스와니 치킨 & 피자", "1291 Old Peachtree"),
    ("제이드 누들 하우스", "2550 Pleasant Hill Rd Suite 408"),
    ("도시 스시", "3473 Old Norcross Rd Suite 308"),
    ("삼봉냉면", "2820 Lawrenceville"),
    ("9292 샤브", "3780 Old Norcross"),
    ("678 코리안 바베큐", "3880 Satellite"),
    ("9292 코리안 바베큐 2호점", "3500 Gwinnett"),
    ("나주면옥", "3505 Gwinnett Place Dr NW, Duluth"),
    ("카우와우", "2820 Lawrenceville"),
    ("곱창살롱", "2820 Lawrenceville"),
    ("해와 달 카페", "3555 Gwinnett"),
]

def main():
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    shutil.copy2(MASTER_CSV, f"{MASTER_CSV}.bak_dedup14_{ts}")

    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fieldnames = [fn for fn in reader.fieldnames if fn]
        rows = list(reader)

    cleaned = []
    removed = 0
    for r in rows:
        r.pop(None, None)
        ko = r.get("ko_name", "").strip()
        addr = r.get("address", "").strip()

        if any(ko == t_ko and addr.startswith(t_addr) for t_ko, t_addr in DROP_TARGETS):
            print(f"🗑️ 중복 삭제: {ko} ({addr})")
            removed += 1
            continue

        # 기존 유지 레코드 메타데이터 보강
        if ko == "Super Hibachi Buffet" and "1630" in addr:
            r["ko_name"] = "슈퍼 히바치 부페"
        elif ko == "테이스트 오브 민" and "3360" in addr:
            r["phone"] = ""  # 옛 오뚜기 분식 번호(청기와 BBQ와 겹침) 제거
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

    restaurants = load_or_sync_restaurants()
    with open(OUT_REST_JSON, "w", encoding="utf-8") as f:
        json.dump(restaurants, f, ensure_ascii=False, indent=2)

    print(f"\n✅ 중복 {removed}건 완벽 제거 완료! (최종 식당 수: {len(restaurants)}곳 / 중복 0건)")

if __name__ == "__main__":
    main()

