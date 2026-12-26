import json
import os
import shutil
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SCH_JSON = os.path.join(BASE_DIR, "data", "schools.json")

TARGET_IDS = {
    "sch-mountainparkelementary",
    "sch-mountainparkelementary-2",
    "sch-jacksonelementaryschoo",
    "sch-jacksonelementaryschoo-2",
}

def main():
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    shutil.copy2(SCH_JSON, f"{SCH_JSON}.bak_{ts}")

    with open(SCH_JSON, "r", encoding="utf-8") as f:
        schools = json.load(f)

    print("=== 중복 의심 4개 레코드 상세 비교 ===")
    for s in schools:
        if s.get("id") in TARGET_IDS:
            print(f"- ID: {s['id']} | ko: {s['ko_name']} | en: {s['en_name']} | city: {s['city']} | county: {s['county']} | cluster: {s.get('school_metrics', {}).get('cluster')}")

    seen = {}
    cleaned = []
    removed = 0
    renamed = 0

    for s in schools:
        en_key = s.get("en_name", "").strip().lower()
        county_key = s.get("county", "").strip().lower()
        pair = (en_key, county_key)

        if pair in seen:
            # 같은 카운티 내 동일 영문명 -> 완전 중복이므로 제거
            print(f"🗑️ 동일 카운티 중복 제거: {s['ko_name']} ({s['id']}, {s['county']})")
            removed += 1
            continue

        seen[pair] = s

        # 다른 카운티에 동명이교가 존재하는 경우 한글명에 카운티/도시 구분 추가
        if s.get("id") in TARGET_IDS:
            city_ko = s.get("city_ko") or s.get("city")
            if f"({city_ko})" not in s["ko_name"]:
                s["ko_name"] = f"{s['ko_name']} ({city_ko})"
                renamed += 1
                print(f"✏️ 동명이교 구분 표기: {s['id']} -> {s['ko_name']} [{s['county']}]")

        cleaned.append(s)

    with open(SCH_JSON, "w", encoding="utf-8") as f:
        json.dump(cleaned, f, ensure_ascii=False, indent=2)

    print(f"\n✅ schools.json 정리 완료: 전체 {len(cleaned)}개교 (중복 제거 {removed}건 / 동명이교 구분 {renamed}건)")

if __name__ == "__main__":
    main()
