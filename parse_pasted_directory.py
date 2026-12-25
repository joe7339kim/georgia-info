import csv
import os
import re

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_TXT_DIR = os.path.join(BASE_DIR, "raw_data", "raw_paste_txt")
OUT_CSV = os.path.join(BASE_DIR, "raw_data", "korean_reference.csv")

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

PHONE_RE = re.compile(r"\d{3}[-.\s=]+\d{3}[-.\s=]+\d{4}")
ANY_ADDR_RE = re.compile(r"^\d+\s*[A-Za-z0-9\s\.,#-]+\b(?:AL|GA|NC|SC|TN|FL|VA|TX|CA|NY|NV|Georgia)\b", re.IGNORECASE)

def is_invalid_name(cand: str) -> bool:
    s = cand.strip()
    if len(s) < 2 or len(s) > 35:
        return True
    # 따옴표로 시작하는 슬로건, 느낌표/물결표 광고, 문장형 어미 차단
    if s.startswith(('"', "“", "'", "*")) or s.endswith(("!", "~", "니다.", "니다", "입니다", "하세요", "드립니다")):
        return True
    # 주소나 전화번호가 상호명 자리에 들어오는 것 차단
    if PHONE_RE.search(s) or ANY_ADDR_RE.match(s):
        return True
    if "검색 결과" in s or s in ("ABOUT", "higoodday"):
        return True
    return False

def extract_city_county(addr_line: str):
    # [개선 1] 'Buford Hwy' 같은 도로명 오인식 방지를 위해 도로 접미사 앞의 Buford 제거 후 도시 검색
    cleaned_for_city = re.sub(r"\bbuford\s+(hwy|highway|rd|road|dr|drive)\b", "", addr_line, flags=re.IGNORECASE)
    # 1순위: 'City GA 30XXX' 끝부분에서 도시명 우선 매칭
    m = re.search(r"([A-Za-z\s]+?)\s*,?\s*\b(?:GA|Georgia)\b\s*30\d{3}", cleaned_for_city, re.IGNORECASE)
    if m:
        tail = m.group(1).strip().lower()
        for c_key, (c_en, cnty) in CITY_COUNTY_MAP.items():
            if tail.endswith(c_key):
                return c_en, cnty
    # 2순위: 전체 주소 문자열 내 매칭
    low = cleaned_for_city.lower()
    for c_key, (c_en, cnty) in CITY_COUNTY_MAP.items():
        if re.search(rf"\b{re.escape(c_key)}\b", low):
            return c_en, cnty
    return None, None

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

    records = []
    seen_sigs = set()
    if os.path.exists(OUT_CSV):
        with open(OUT_CSV, "r", encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            next(reader, None)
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

            matched_city, matched_county = extract_city_county(line)
            if not matched_city:
                continue

            # [개선 2] 전화번호 경계를 기준으로 안전하게 상호명 역추적 (이전 업소 영역 침범 원천 차단)
            ko_name = ""
            phone_idx = -1
            for back in range(1, 3):
                if i - back >= 0 and PHONE_RE.search(raw_lines[i - back]):
                    phone_idx = i - back
                    break

            search_start = (phone_idx - 1) if phone_idx != -1 else (i - 1)
            for step in range(2):  # 전화번호 바로 위 최대 2줄(상호명 + 서브키워드)까지만 탐색
                idx = search_start - step
                if idx < 0:
                    break
                cand = raw_lines[idx]
                # 이전 업소의 주소나 전화번호를 만나면 즉시 탐색 중단
                if ANY_ADDR_RE.match(cand) or PHONE_RE.search(cand):
                    break
                # 같은 상호명이 두 번 연속 적힌 경우(Higoodday 특징) 즉시 확정
                if idx - 1 >= 0 and raw_lines[idx - 1] == cand and not is_invalid_name(cand):
                    ko_name = cand
                    break
                if not is_invalid_name(cand):
                    ko_name = cand
                    # 한 줄 위에도 유효한 상호명이 있고 현재 줄은 서브 키워드인 경우 위 줄 선택
                    if idx - 1 >= 0 and not is_invalid_name(raw_lines[idx - 1]):
                        ko_name = raw_lines[idx - 1]
                    break

            if not ko_name or ko_name.lower() in ("i hop", "ihop", "subway"):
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
