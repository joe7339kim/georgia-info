import csv
import os
import re
import shutil
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(BASE_DIR, "raw_data", "korean_reference.csv")
BACKUP_DIR = os.path.join(BASE_DIR, "backup")
os.makedirs(BACKUP_DIR, exist_ok=True)

ts = datetime.now().strftime("%Y%m%d_%H%M%S")
shutil.copy2(CSV_PATH, os.path.join(BACKUP_DIR, f"korean_reference_before_fix_{ts}.csv"))

# 원문 대조를 통해 밝혀진 실제 상호명 복구 매핑 (부분 일치 키워드 -> 실제 상호명, 영문키워드)
RESTORE_MAP = [
    ("sushi buffet, catering", "차우킹 그릴 앤 부페", "Chow King Grill & Buffet"),
    ("우거지 갈비탕", "키쿠(알파레타)", "Kiku Japanese Restaurant"),
    ("닭을 죽인자는", "비비큐 치킨 쟌스크릭", "bb.q Chicken Johns Creek"),
    ("무제한 차돌박이", "강남 불고기", "Kangnam Bulgogi"),
    ("매일 신선한 재료", "무봉리 순대국 (스와니점)", "Moobongri Soondae"),
    ("단체 예약 받습니다", "장독대", "Jang Dok Dae"),
    ("100% real wagyu", "칠칠공 BBQ", "770 BBQ"),
    ("cary nc 27511", "해운대 암소갈비", "Haeundae Cow Ribs"),
]

# 삭제할 순수 중복/노이즈 병원 행
DROP_PATTERNS = [
    r'^ga$', r'^100세 시대를', r'^healing one at a time$', r'florence al 35630',
    r'상주하고 있습', r'^교통사고 클리닉 /', r'아이들을 편안하게'
]

cleaned_rows = []
seen_keys = set()
restored_cnt = 0
removed_cnt = 0
fixed_city_cnt = 0

with open(CSV_PATH, "r", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    fieldnames = reader.fieldnames
    for row in reader:
        ko = row["ko_name"].strip()
        ko_lower = ko.strip('"').lower()
        addr = row["address"].strip()

        # 1) 순수 노이즈 제거
        if any(re.search(p, ko_lower) for p in DROP_PATTERNS):
            removed_cnt += 1
            print(f"[노이즈 제거] {ko}")
            continue

        # 2) 밀려서 들어간 식당 상호명 실제 상호로 복구
        for key_sub, real_ko, real_en in RESTORE_MAP:
            if key_sub in ko_lower:
                print(f"[상호 복구] {ko}  ==>  {real_ko} ({real_en})")
                row["ko_name"] = real_ko
                row["search_keyword"] = real_en
                ko = real_ko
                restored_cnt += 1
                break

        # 3) Doraville 주소인데 Buford / Gwinnett으로 오매핑된 도시·카운티 교정
        if re.search(r'\bdoraville\b', addr, re.I) and row["city"].strip().lower() == "buford":
            row["city"] = "Doraville"
            row["county"] = "DeKalb"
            fixed_city_cnt += 1

        # 4) 동일 카테고리+번지수+정규화 상호 중복 제거
        norm_ko = re.sub(r'[^a-z0-9가-힣]', '', ko.lower())
        snum_m = re.match(r'^(\d+)', addr)
        snum = snum_m.group(1) if snum_m else addr.lower()
        dedup_key = (row["category"].strip(), snum, norm_ko)
        if dedup_key in seen_keys:
            removed_cnt += 1
            print(f"[중복 제거] {ko} ({addr})")
            continue
        seen_keys.add(dedup_key)

        cleaned_rows.append(row)

with open(CSV_PATH, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(cleaned_rows)

print(f"\n✅ 복구 및 정리 완료! 실제 상호 복구 {restored_cnt}건, 노이즈·중복 제거 {removed_cnt}건, 도시 교정 {fixed_city_cnt}건 -> 최종 {len(cleaned_rows)}행")
