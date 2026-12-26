import json
import os
import re
import shutil
import urllib.request
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SCH_JSON = os.path.join(BASE_DIR, "data", "schools.json")

COUNTY_FIPS = {
    "Gwinnett": "13135",
    "Fulton": "13121",
    "Forsyth": "13117",
}

CITY_KO_MAP = {
    "Duluth": "둘루스", "Suwanee": "스와니", "Johns Creek": "존스크릭",
    "Alpharetta": "알파레타", "Cumming": "커밍", "Buford": "뷰포드",
    "Sugar Hill": "슈가힐", "Lawrenceville": "로렌스빌", "Norcross": "노크로스",
    "Peachtree Corners": "피치트리코너스", "Doraville": "도라빌", "Chamblee": "챔블리",
    "Atlanta": "애틀랜타", "Dunwoody": "던우디", "Roswell": "로즈웰",
    "Sandy Springs": "샌디스프링스", "Milton": "밀턴", "Palmetto": "팔메토",
    "Fairburn": "페어번", "College Park": "칼리지파크", "East Point": "이스트포인트",
    "Union City": "유니온시티", "Hapeville": "헤이프빌", "Chattahoochee Hills": "채터후치힐스",
    "Mountain Park": "마운틴파크", "Braselton": "브래즐턴", "Dacula": "다큘라",
    "Lilburn": "릴번", "Snellville": "스넬빌", "Grayson": "그레이슨",
    "Loganville": "로건빌", "Auburn": "오번", "Berkeley Lake": "버클리레이크",
    "Gainesville": "게인스빌", "Dawsonville": "도슨빌",
}

def norm_school_name(name):
    s = str(name).lower()
    s = re.sub(r"\(.*?\)", "", s)
    s = s.replace("school", "").replace("elementary", "elem").replace("middle", "mid").replace("high", "hi")
    return re.sub(r"[^a-z0-9]", "", s)

def fetch_georgia_nces_schools():
    base = "https://educationdata" + ".urban.org"
    # fips=13 (Georgia State FIPS)로 조지아주 공립학교 전체 조회
    url = "/".join([base, "api", "v1", "schools", "ccd", "directory", "2022", "?fips=13&limit=5000"])
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=45) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data.get("results", [])

def main():
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    shutil.copy2(SCH_JSON, f"{SCH_JSON}.bak_nces2_{ts}")

    print("📡 연방 교육부(NCES) 조지아주(FIPS=13) 전체 공립학교 주소록 수신 중...")
    records = fetch_georgia_nces_schools()
    print(f"   -> 조지아주 전체 {len(records)}개교 공식 레코드 수신 완료")

    fips_to_county = {v: k.lower() for k, v in COUNTY_FIPS.items()}
    nces_lookup = {}
    for rec in records:
        c_code = str(rec.get("county_code", "")).strip()
        county_low = fips_to_county.get(c_code)
        if not county_low:
            continue
        raw_name = rec.get("school_name", "")
        street = str(rec.get("street_location", "")).strip()
        city = str(rec.get("city_location", "")).strip().title()
        zipcode = str(rec.get("zip_location", "")).strip().zfill(5)[:5]
        if raw_name and street and city:
            key = (county_low, norm_school_name(raw_name))
            nces_lookup[key] = {
                "official_name": raw_name.title(),
                "street": street.title(),
                "city": city,
                "zip": zipcode,
                "full_address": f"{street.title()}, {city}, GA {zipcode}",
            }

    print(f"   -> 대상 3개 카운티(Gwinnett/Fulton/Forsyth) 인덱스 구축: {len(nces_lookup)}개교")

    with open(SCH_JSON, "r", encoding="utf-8") as f:
        schools = json.load(f)

    updated = 0
    unmatched = []
    for s in schools:
        county = s.get("county", "").strip()
        en_name = s.get("en_name", "").strip()
        key = (county.lower(), norm_school_name(en_name))
        match = nces_lookup.get(key)

        if not match:
            unmatched.append(f"{s['ko_name']} ({en_name} / {county})")
            continue

        old_city = s.get("city", "")
        new_city = match["city"]
        new_city_ko = CITY_KO_MAP.get(new_city, new_city)
        new_addr = match["full_address"]

        s["city"] = new_city
        s["city_ko"] = new_city_ko
        s["address"] = new_addr

        if f"({CITY_KO_MAP.get(old_city, old_city)})" in s["ko_name"] and old_city != new_city:
            s["ko_name"] = s["ko_name"].replace(f"({CITY_KO_MAP.get(old_city, old_city)})", f"({new_city_ko})")

        if "school_metrics" in s and "cluster" in s["school_metrics"]:
            s["school_metrics"]["cluster"] = re.sub(r"\([^)]+\)", f"({new_city_ko})", s["school_metrics"]["cluster"])
        if "school_metrics_en" in s and "cluster" in s["school_metrics_en"]:
            s["school_metrics_en"]["cluster"] = re.sub(r"\([^)]+\)", f"({new_city})", s["school_metrics_en"]["cluster"])

        if "ai_summary" in s:
            s["ai_summary"]["one_line"] = re.sub(r"^[^(]+\(", f"{new_city_ko}(", s["ai_summary"]["one_line"])
            s["ai_summary"]["detailed_report"] = re.sub(
                r"•\s*주소:.*", f"• 주소: {new_addr}", s["ai_summary"]["detailed_report"]
            )
        if "ai_summary_en" in s:
            s["ai_summary_en"]["detailed_report"] = re.sub(
                r"•\s*Address:.*", f"• Address: {new_addr}", s["ai_summary_en"]["detailed_report"]
            )

        updated += 1

    with open(SCH_JSON, "w", encoding="utf-8") as f:
        json.dump(schools, f, ensure_ascii=False, indent=2)

    print(f"\n✅ schools.json 실제 도로명 주소 및 도시 교정 완료: {updated}/{len(schools)}개교 업데이트")
    if unmatched:
        print(f"⚠️ 미매칭 {len(unmatched)}개교:")
        for u in unmatched[:20]:
            print(f"   - {u}")

if __name__ == "__main__":
    main()

