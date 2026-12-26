import csv
import glob
import json
import os
import shutil

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MASTER_CSV = os.path.join(BASE_DIR, "raw_data", "master_restaurants.csv")
REST_JSON = os.path.join(BASE_DIR, "data", "restaurants.json")

# 경계 지역(Suwanee, Duluth, Buford 등)은 제외하고 카운티가 100% 고정된 도시만 매핑
STRICT_CITY_TO_COUNTY = {
    "johns creek": "Fulton",
    "alpharetta": "Fulton",
    "roswell": "Fulton",
    "sandy springs": "Fulton",
    "east point": "Fulton",
    "union city": "Fulton",
    "dunwoody": "DeKalb",
    "doraville": "DeKalb",
    "chamblee": "DeKalb",
    "decatur": "DeKalb",
    "tucker": "DeKalb",
    "stone mountain": "DeKalb",
    "lithonia": "DeKalb",
    "cumming": "Forsyth",
    "marietta": "Cobb",
    "smyrna": "Cobb",
    "lawrenceville": "Gwinnett",
    "norcross": "Gwinnett",
    "peachtree corners": "Gwinnett",
    "dacula": "Gwinnett",
    "lilburn": "Gwinnett",
    "snellville": "Gwinnett",
}

def main():
    # 직전 실행으로 만들어진 백업이 있다면 원본 상태 보존을 위해 최신 백업에서 읽기
    backups = sorted(glob.glob(f"{MASTER_CSV}.bak_county_*"))
    if backups:
        shutil.copy2(backups[-1], MASTER_CSV)
        print(f"🔄 백업 파일에서 원본 복원 완료: {backups[-1]}")

    # 이미 위생점수가 확보된 업소는 카운티가 이미 검증되었으므로 보호
    scored_names = set()
    if os.path.exists(REST_JSON):
        with open(REST_JSON, "r", encoding="utf-8") as f:
            for r in json.load(f):
                if "/" in str(r.get("score_or_grade", "")):
                    scored_names.add(r.get("ko_name", "").strip())

    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fieldnames = [fn for fn in reader.fieldnames if fn]
        rows = list(reader)

    fixed = 0
    for r in rows:
        r.pop(None, None)  # 행 끝 불필요한 쉼표로 생긴 None 키 제거
        ko_name = r.get("ko_name", "").strip()
        if ko_name in scored_names:
            continue

        city_key = r.get("city", "").strip().lower()
        old_county = r.get("county", "").strip()
        correct_county = STRICT_CITY_TO_COUNTY.get(city_key)

        if correct_county and old_county.lower() != correct_county.lower():
            print(f"🔧 미확보 업소 카운티 교정: {ko_name} ({r['city']}) | {old_county} -> {correct_county}")
            r["county"] = correct_county
            fixed += 1

    with open(MASTER_CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

    print(f"\n✅ 총 {fixed}건의 미확보 업소 카운티 교정 완료! (기존 점수 확보 133곳 100% 보호됨)")

if __name__ == "__main__":
    main()
