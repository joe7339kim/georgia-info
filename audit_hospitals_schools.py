import json
import os
import re
from collections import Counter, defaultdict

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HOSP_JSON = os.path.join(BASE_DIR, "data", "hospitals.json")
SCH_JSON = os.path.join(BASE_DIR, "data", "schools.json")

REQUIRED_FIELDS = ["id", "category", "city", "city_ko", "county", "en_name", "ko_name", "address"]

def normalize_name(name):
    return re.sub(r"[^a-z0-9가-힣]", "", str(name).lower())

def extract_num(addr):
    m = re.match(r"^\s*(\d+)", str(addr))
    return m.group(1) if m else ""

def audit_dataset(label, path):
    print(f"\n{'='*55}")
    print(f"🔍 [{label}] 데이터 무결성 감사 시작: {path}")
    print(f"{'='*55}")

    with open(path, "r", encoding="utf-8") as f:
        items = json.load(f)

    total = len(items)
    print(f"• 전체 레코드 수: {total}건")

    # 1. ID 중복 및 필수 필드 누락 검사
    ids = [x.get("id", "") for x in items]
    dup_ids = [k for k, v in Counter(ids).items() if v > 1]

    missing_fields = []
    bad_addresses = []
    for idx, x in enumerate(items):
        miss = [f for f in REQUIRED_FIELDS if not str(x.get(f, "")).strip()]
        if miss:
            missing_fields.append((x.get("ko_name") or f"index:{idx}", miss))
        addr = str(x.get("address", "")).strip()
        if not re.search(r"^\d+", addr) or len(addr) < 10:
            bad_addresses.append((x.get("ko_name"), addr))

    # 2. 상호명 + 번지수 기반 중복 레코드 탐지
    seen_keys = defaultdict(list)
    for x in items:
        key = (normalize_name(x.get("en_name") or x.get("ko_name")), extract_num(x.get("address", "")))
        seen_keys[key].append(x)

    dup_entities = {k: v for k, v in seen_keys.items() if len(v) > 1 and k[0]}

    # 3. 도시(city) & 카운티(county) 분포 및 표기 불일치 확인
    city_counts = Counter(x.get("city", "MISSING") for x in items)
    county_counts = Counter(x.get("county", "MISSING") for x in items)

    print(f"• ID 중복 건수: {len(dup_ids)}건 {dup_ids[:5] if dup_ids else ''}")
    print(f"• 필수 필드 누락: {len(missing_fields)}건")
    for name, m in missing_fields[:5]:
        print(f"   - {name}: 누락 필드 {m}")

    print(f"• 주소 형식 이상(번지수 누락 등): {len(bad_addresses)}건")
    for name, a in bad_addresses[:5]:
        print(f"   - {name}: '{a}'")

    print(f"• 중복 업소/학교 의심 그룹: {len(dup_entities)}그룹")
    for k, group in list(dup_entities.items())[:8]:
        names = [f"{g.get('ko_name')} ({g.get('id')})" for g in group]
        print(f"   - {names}")

    print(f"• 카운티별 분포: {dict(county_counts.most_common())}")
    print(f"• 상위 10개 도시 분포: {dict(city_counts.most_common(10))}")

def main():
    audit_dataset("병원·의료기관", HOSP_JSON)
    audit_dataset("공립학교·학군", SCH_JSON)

if __name__ == "__main__":
    main()
