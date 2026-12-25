import csv
import os
import re

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_TXT_DIR = os.path.join(BASE_DIR, "raw_data", "raw_paste_txt")
OUT_CSV = os.path.join(BASE_DIR, "raw_data", "korean_reference.csv")

# 메트로 애틀랜타 주요 한인 생활권 도시 및 오타 보정 매핑
CITY_COUNTY_MAP = {
    "duluth": ("Duluth", "Gwinnett"),
    "dulut": ("Duluth", "Gwinnett"),
    "dluth": ("Duluth", "Gwinnett"),
    "suwanee": ("Suwanee", "Gwinnett"),
    "johns creek": ("Johns Creek", "Fulton"),
    "alpharetta": ("Alpharetta", "Fulton"),
    "cumming": ("Cumming", "Forsyth"),
    "buford": ("Buford", "Gwinnett"),
    "sugar hill": ("Sugar Hill", "Gwinnett"),
    "lawrenceville": ("Lawrenceville", "Gwinnett"),
    "norcross": ("Norcross", "Gwinnett"),
    "peachtree corners": ("Peachtree Corners", "Gwinnett"),
    "doraville": ("Doraville", "DeKalb"),
    "chamblee": ("Chamblee", "DeKalb"),
    "atlanta": ("Atlanta", "Fulton"),
    "dunwoody": ("Dunwoody", "DeKalb"),
    "roswell": ("Roswell", "Fulton"),
    "rosewell": ("Roswell", "Fulton"),
    "marietta": ("Marietta", "Cobb"),
    "smyrna": ("Smyrna", "Cobb"),
    "canton": ("Canton", "Cherokee"),
    "woodstock": ("Woodstock", "Cherokee"),
    "gainesville": ("Gainesville", "Hall"),
    "braselton": ("Braselton", "Gwinnett"),
    "dacula": ("Dacula", "Gwinnett"),
    "lilburn": ("Lilburn", "Gwinnett"),
    "snellville": ("Snellville", "Gwinnett"),
    "tucker": ("Tucker", "DeKalb"),
    "decatur": ("Decatur", "DeKalb"),
    "stone mountain": ("Stone Mountain", "DeKalb"),
    "lithonia": ("Lithonia", "DeKalb"),
    "morrow": ("Morrow", "Clayton"),
    "riverdale": ("Riverdale", "Clayton"),
    "forest park": ("Forest Park", "Clayton"),
    "east point": ("East Point", "Fulton"),
    "union city": ("Union City", "Fulton"),
    "douglasville": ("Douglasville", "Douglas"),
    "fayetteville": ("Fayetteville", "Fayette"),
    "stockbridge": ("Stockbridge", "Henry"),
    "mulberry": ("Mulberry", "Gwinnett"),
}

def map_hospital_specialty(header_text, name_text):
    combined = f"{header_text} {name_text}".lower()
    if any(k in combined for k in ["치과", "dental", "orthodont", "치아교정", "틀니"]):
        return "치과 · 교정치과"
    if any(k in combined for k in ["한의원", "한방", "한약", "침술", "acupuncture"]):
        return "한의원 · 한방치료"
    if any(k in combined for k in ["카이로", "척추", "재활", "물리치료", "통증", "마취", "정형", "chiro", "rehab", "spine"]):
        return "통증재활 · 카이로프랙틱"
    if any(k in combined for k in ["소아과", "pediatric"]):
        return "소아청소년과"
    if any(k in combined for k in ["산부인과", "산후조리", "ob/gyn"]):
        return "산부인과 · 여성의학"
    if any(k in combined for k in ["안과", "검안", "아이", "eye", "vision"]):
        return "안과 · 검안과"
    if any(k in combined for k in ["이비인후과", "코숨"]):
        return "이비인후과"
    if any(k in combined for k in ["피부", "성형", "스킨"]):
        return "피부과 · 성형외과"
    if any(k in combined for k in ["심리", "최면", "신경", "비뇨", "족부", "발", "외과", "방사선", "mri", "호스피스"]):
        return "전문의 클리닉"
    if any(k in combined for k in ["가정의학", "내과", "위장", "심장", "알러지", "종합병원", "응급", "메디컬", "메디칼", "건강검진"]):
        return "내과 · 가정의학"
    return "한인 클리닉"

def map_restaurant_type(header_text, name_text):
    combined = f"{header_text} {name_text}".lower()
    if "치킨" in combined or "chicken" in combined or "통닭" in combined:
        return "치킨 · 펍"
    if "분식" in combined or "떡볶이" in combined or "김밥" in combined or "순대" in combined:
        return "분식 · 떡볶이"
    if "일식" in combined or "횟집" in combined or "스시" in combined or "sushi" in combined:
        return "일식 · 스시"
    if "중식" in combined or "짜장" in combined or "짬뽕" in combined or "마라" in combined:
        return "중식 · 중화요리"
    if "월남" in combined or "pho" in combined:
        return "월남국수 · 아시안"
    if "부페" in combined or "뷔페" in combined or "buffet" in combined:
        return "뷔페 · 그릴"
    if any(k in combined for k in ["커피", "카페", "까페", "제과", "베이커리", "떡집", "떡방", "방앗간", "coffee", "cafe", "dessert"]):
        return "카페 · 베이커리 · 떡집"
    if "잔치" in combined or "캐더링" in combined or "반찬" in combined:
        return "반찬 · 캐더링"
    return "한식 · 고기구이"

def main():
    if not os.path.exists(RAW_TXT_DIR):
        print(f"❌ {RAW_TXT_DIR} 폴더가 없습니다.")
        return

    txt_files = [f for f in os.listdir(RAW_TXT_DIR) if f.endswith(".txt")]
    if not txt_files:
        print(f"❌ {RAW_TXT_DIR} 안에 .txt 파일이 없습니다.")
        return

    # 1. 기존 korean_reference.csv 먼저 로드하여 관리자 추가/수정 데이터 영구 보존
    records = []
    seen_sigs = set()
    if os.path.exists(OUT_CSV):
        with open(OUT_CSV, "r", encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            header = next(reader, None)
            for row in reader:
                if len(row) >= 6:
                    records.append(row)
                    seen_sigs.add(f"{row[0]}_{row[1]}_{row[3]}")

    initial_count = len(records)

    for fname in sorted(txt_files):
        fpath = os.path.join(RAW_TXT_DIR, fname)
        file_cat = "restaurant" if any(k in fname.lower() for k in ["restaurant", "dining", "food", "bakery"]) else "hospital"

        with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
            raw_lines = [line.strip() for line in f if line.strip()]

        current_section = ""
        in_body = True

        for i, line in enumerate(raw_lines):
            if "검색 결과 입니다" in line:
                current_section = line
                in_body = True
                continue
            if line == "ABOUT" or line.startswith("Address : 320 Maltbie"):
                in_body = False
                continue
            if not in_body:
                continue

            if file_cat == "hospital" and any(ex in current_section for ex in ["치과기공", "지압·마사지"]):
                continue
            if file_cat == "restaurant" and "식품/마켓" in current_section:
                continue

            if not re.match(r"^\d+\s*[A-Za-z]", line):
                continue
            if not re.search(r"\b(GA|Georgia)\b", line, re.IGNORECASE):
                continue
            if not re.search(r"\b30\d{3}\b", line):
                continue

            matched_city = None
            matched_county = None
            line_lower = line.lower()
            for c_key, (c_en, cnty) in CITY_COUNTY_MAP.items():
                if c_key in line_lower:
                    matched_city = c_en
                    matched_county = cnty
                    break

            if not matched_city:
                continue

            ko_name = ""
            for back in range(1, 5):
                if i - back < 0:
                    break
                cand = raw_lines[i - back]
                if re.search(r"\d{3}[-.\s=]+\d{3}[-.\s=]+\d{4}", cand):
                    continue
                if i - back - 1 >= 0 and raw_lines[i - back - 1] == cand:
                    ko_name = cand
                    break
                if len(cand) >= 2 and not cand.endswith("니다.") and not cand.endswith("입니다") and "검색 결과" not in cand:
                    ko_name = cand
                    if i - back - 1 >= 0 and len(raw_lines[i - back - 1]) >= 2 and len(raw_lines[i - back - 1]) <= 30:
                        prev_line = raw_lines[i - back - 1]
                        if not prev_line.endswith("니다.") and "검색 결과" not in prev_line and not re.search(r"\d{3}-\d{3}-\d{4}", prev_line):
                            ko_name = prev_line
                    break

            if not ko_name:
                continue

            if ko_name.lower() in ("i hop", "ihop", "subway"):
                continue

            sig = f"{file_cat}_{ko_name}_{matched_city}"
            if sig in seen_sigs:
                continue
            seen_sigs.add(sig)

            spec = map_hospital_specialty(current_section, ko_name) if file_cat == "hospital" else map_restaurant_type(current_section, ko_name)
            records.append([file_cat, ko_name, ko_name, matched_city, matched_county, line, spec])

    with open(OUT_CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["category", "ko_name", "search_keyword", "city", "county", "address", "specialty"])
        writer.writerows(records)

    added_cnt = len(records) - initial_count
    hosp_cnt = sum(1 for r in records if r[0] == "hospital")
    rest_cnt = sum(1 for r in records if r[0] == "restaurant")
    print(f"✅ 마스터 레퍼런스 병합 완료! (기존 {initial_count}곳 보존 + 신규 {added_cnt}곳 추가 = 총 {len(records)}곳: 병원 {hosp_cnt}, 식당/카페 {rest_cnt})")

if __name__ == "__main__":
    main()
