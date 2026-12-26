import csv
import json
import os
import re
import shutil
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MASTER_CSV = os.path.join(BASE_DIR, "raw_data", "master_restaurants.csv")
REST_JSON = os.path.join(BASE_DIR, "data", "restaurants.json")

# 존스크릭(Fulton County) 전용 핵심 간선도로 및 10000번대 이상 Medlock Bridge 구간
JOHNS_CREEK_STREETS = [
    "state bridge", "jones bridge", "abbott bridge", "abbotts bridge",
    "mcginnis ferry", "sargent rd", "parsons rd", "bell rd", "morton rd", "buice rd"
]

ZIP_TO_COUNTY = {
    "30022": ("Johns Creek", "Fulton"),
    "30005": ("Alpharetta", "Fulton"),
    "30004": ("Alpharetta", "Fulton"),
    "30009": ("Alpharetta", "Fulton"),
    "30075": ("Roswell", "Fulton"),
    "30076": ("Roswell", "Fulton"),
    "30328": ("Sandy Springs", "Fulton"),
    "30338": ("Dunwoody", "DeKalb"),
    "30340": ("Doraville", "DeKalb"),
    "30360": ("Doraville", "DeKalb"),
    "30341": ("Chamblee", "DeKalb"),
    "30040": ("Cumming", "Forsyth"),
    "30041": ("Cumming", "Forsyth"),
}

def main():
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = f"{MASTER_CSV}.bak_geo_{ts}"
    shutil.copy2(MASTER_CSV, backup_path)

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
        r.pop(None, None)
        ko_name = r.get("ko_name", "").strip()
        if ko_name in scored_names:
            continue

        addr = r.get("address", "")
        addr_low = addr.lower()
        old_city = r.get("city", "").strip()
        old_county = r.get("county", "").strip()

        new_city, new_county = None, None

        # 1) Medlock Bridge Rd (존스크릭 메인 도로 -> 전 구간 Fulton County)
        if "medlock bridge" in addr_low:
            new_city, new_county = "Johns Creek", "Fulton"
        # 2) 기타 존스크릭 고유 도로명
        elif any(st in addr_low for st in JOHNS_CREEK_STREETS):
            new_city, new_county = "Johns Creek", "Fulton"
        # 3) Zip 코드 매칭 (경계 코드 30097/30024 제외 고정 코드)
        else:
            zm = re.search(r"\b(\d{5})\b", addr)
            if zm and zm.group(1) in ZIP_TO_COUNTY:
                new_city, new_county = ZIP_TO_COUNTY[zm.group(1)]

        if new_county and (old_county.lower() != new_county.lower() or old_city.lower() != new_city.lower()):
            print(f"🔧 주소기반 교정: {ko_name} | {old_city}/{old_county} -> {new_city}/{new_county} ({addr})")
            r["city"] = new_city
            r["county"] = new_county
            fixed += 1

    with open(MASTER_CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

    print(f"\n✅ 총 {fixed}건의 숨은 도시·카운티 오기입 교정 완료! (백업: {backup_path})")

if __name__ == "__main__":
    main()
