import csv
import os
import re

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_TXT_DIR = os.path.join(BASE_DIR, "raw_data", "raw_paste_txt")
OUT_MASTER_CSV = os.path.join(BASE_DIR, "raw_data", "master_restaurants.csv")

def find_restaurant_txt():
    default_path = os.path.join(RAW_TXT_DIR, "raw_paste_restaurant.txt")
    if os.path.exists(default_path):
        return default_path
    if os.path.exists(RAW_TXT_DIR):
        for fn in sorted(os.listdir(RAW_TXT_DIR)):
            if "restaurant" in fn.lower() and fn.endswith(".txt"):
                return os.path.join(RAW_TXT_DIR, fn)
    raise FileNotFoundError(f"{RAW_TXT_DIR} 폴더에서 식당 원본 텍스트 파일을 찾을 수 없습니다.")

CITY_COUNTY_MAP = {
    "duluth": ("Duluth", "Gwinnett"),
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
    "columbus": ("Columbus", "Muscogee"),
    "savannah": ("Savannah", "Chatham"),
    "augusta": ("Augusta", "Richmond"),
    "macon": ("Macon", "Bibb"),
    "warner robins": ("Warner Robins", "Houston"),
    "hinesville": ("Hinesville", "Liberty"),
    "lagrange": ("LaGrange", "Troup"),
    "dalton": ("Dalton", "Whitfield"),
    "dawsonville": ("Dawsonville", "Dawson"),
    "martinez": ("Martinez", "Columbia"),
    "west point": ("West Point", "Troup"),
    "hephzibah": ("Hephzibah", "Richmond"),
}

PHONE_RE = re.compile(r"^\s*\d{3}[-.\s=]+\d{3}[-.\s=]+\d{4}\s*$")
GA_ADDR_RE = re.compile(r"\bGA\b\s*3\d{4}", re.IGNORECASE)
ANY_STATE_ADDR_RE = re.compile(r"\b(?:AL|GA|NC|SC|TN|FL|VA|TX|CA|NY|NV)\b\s*\d{5}", re.IGNORECASE)

KO_TO_EN_HINTS = {
    "아리랑": "Arirang", "비비큐": "bb.q", "충만치킨": "Choong Man", "페리카나": "Pelicana",
    "본촌": "Bonchon", "죠스": "Jaws", "장수장": "Jang Su Jang", "서라벌": "Seo Ra Beol",
    "소공동": "So Kong Dong", "뚜레쥬르": "Tous Les Jours", "파리바게뜨": "Paris Baguette",
    "파리바게트": "Paris Baguette", "하얀풍차": "White Windmill", "한신포차": "Hanshin",
    "강호동": "678", "9292": "9292", "허니피그": "Honey Pig", "기소야": "Kisoya",
    "도시스시": "Doshi", "미송": "Misong", "하루": "Haru", "강남": "Kang Nam",
    "홍콩반점": "Paik", "청담": "Chungdam", "단무지": "Dan Moo Ji", "무봉리": "Moo Bong Ri",
    "옛터": "Yet Tuh", "탐앤탐스": "Tom N Toms", "카페블루": "Cafe Blue", "카페베네": "Caffebene",
    "낙원": "Nakwon", "시온": "Zion", "스톤볼": "Stone Bowl", "컵밥": "Cupbop",
    "보글보글": "Bogle", "피노키오": "Pinocchio", "타이거": "Tiger", "국가대표": "Kukga",
    "맛나": "Matna", "장터": "Jangteo", "쉼플": "Shimple", "라꾸": "Raku", "유카": "Yuka",
    "이규": "Lee Kyu", "아지카츠": "Ajikatsu", "쿠라": "Kura", "오주리": "O Zuri",
    "이자가야": "O Zuri", "오이스트라": "Oystra", "스시모모": "Sushi Momo", "오대양": "Odaeyang",
    "키쿠": "Kiku", "사카에": "Saka-E", "코코스": "Coco", "카니하우스": "Kani House",
    "아오미": "Aomi", "스시카시": "Sushi Kashi", "모모야": "Momoya", "미토": "Mito",
    "감빠이": "Kampai", "나루": "Naru", "기린": "Kirin", "유키": "Yuki", "영차우루": "Young Chow",
    "이스트펄": "East Pearl", "만천홍": "Man Chun Hong", "옥짜장": "Ok Jjajang",
    "차이홍": "Chai Hong", "취성루": "Chui Sung Ru", "소림마라": "Sorim", "연경": "Yun Kyung",
    "베이징": "Beijing", "꼬끼오": "Kkokkio", "본본": "Bonbon", "신촌포차": "Shinchon",
    "돈돼지": "Don Dwaeji", "삼봉냉면": "Sambong", "투다리": "Tudari", "엄마밥상": "Umma",
    "동네방네": "Dongne", "두부공방": "Tofu", "이씨명가": "Lee", "나주면옥": "Naju",
    "88순두부": "88 Tofu", "원미찬방": "Wonmi", "강스테이블": "Kang", "강식당": "Kang",
    "담온": "Damon", "만두랑": "Mandurang", "카우와우": "Cow Wow", "곱창쌀롱": "Gopchang",
    "애향": "Ae Hyang", "부대찌게": "Bally", "두부마을": "Tofu", "족과의동침": "Jok",
    "이엠밥": "Em Bap", "하준농원": "Hajun", "소반": "Soban", "칠칠공": "770",
    "토푸키친": "Tofu Kitchen", "불타는곱창": "Bultaneun", "해운대": "Haeundae",
    "부뚜막": "Buttumat", "철기시대": "Iron Age", "한일관": "Han Il Kwan", "장원정": "Jang Won",
    "한밭": "Hanbat", "본가": "Bonga", "소들녘": "Sodulnyuk", "새벽집": "Saebyuk",
    "강서설렁탕": "Kangseo", "장충동": "Jangchungdong", "운암정": "Unamjung",
    "서울순두부": "Seoul Tofu", "장독대": "Jang Dok", "트리스토리": "Tree Story",
    "헨젤": "Hansel", "모짜르트": "Mozart", "황소곱창": "Hwangso", "오뚜기": "Ottogi",
}
def extract_city_county(addr):
    cleaned = re.sub(r"\bbuford\s+(hwy|highway|rd|road|dr|drive)\b", "", addr, flags=re.IGNORECASE)
    m = re.search(r"([A-Za-z\s]+?)\s*,?\s*\bGA\b\s*3\d{4}", cleaned, re.IGNORECASE)
    if m:
        tail = m.group(1).strip().lower()
        for k, v in CITY_COUNTY_MAP.items():
            if tail.endswith(k):
                return v
    for k, v in CITY_COUNTY_MAP.items():
        if re.search(rf"\b{re.escape(k)}\b", cleaned.lower()):
            return v
    return ("Other GA", "Georgia")

def map_specialty(section, name):
    comb = f"{section} {name}".lower()
    if "치킨" in comb or "chicken" in comb:
        return "치킨 · 펍"
    if "분식" in comb or "떡볶이" in comb or "순대" in comb:
        return "분식 · 떡볶이"
    if "일식" in comb or "스시" in comb or "횟집" in comb:
        return "일식 · 스시"
    if "중식" in comb or "짜장" in comb or "마라" in comb:
        return "중식 · 중화요리"
    if "월남" in comb or "pho" in comb:
        return "월남국수 · 아시안"
    if "부페" in comb or "뷔페" in comb or "buffet" in comb:
        return "뷔페 · 그릴"
    if any(k in comb for k in ["제과", "베이커리", "커피", "카페", "까페", "떡집", "방앗간"]):
        return "카페 · 베이커리 · 떡집"
    if any(k in comb for k in ["잔치", "캐더링", "반찬"]):
        return "반찬 · 캐더링"
    return "한식 · 고기구이"

def infer_en_keyword(ko_name):
    if not re.search(r"[가-힣]", ko_name):
        return re.sub(r"\([^)]*\)", "", ko_name).strip()
    m = re.search(r"\(([A-Za-z0-9\s&'-]{3,})\)", ko_name)
    if m:
        return m.group(1).strip()
    compact = re.sub(r"\s+", "", ko_name)
    for k, v in KO_TO_EN_HINTS.items():
        if k in compact:
            return v
    return ""

def is_promo_or_noise(line):
    s = line.strip()
    if len(s) > 35:
        return True
    if s.startswith(('"', "“", "'", "*")) or s.endswith((".", "!", "~", "니다", "세요", "함", "음", "다")):
        return True
    if "검색 결과" in s or s in ("ABOUT", "higoodday", "업소 검색하기"):
        return True
    return False

def main():
    raw_txt_path = find_restaurant_txt()
    print(f"📖 원본 파일 로드: {raw_txt_path}")

    with open(raw_txt_path, "r", encoding="utf-8", errors="ignore") as f:
        lines = [line.strip() for line in f if line.strip()]

    section = ""
    in_footer = False
    results = []
    seen = set()

    for i, line in enumerate(lines):
        if "검색 결과 입니다" in line:
            section = line
            in_footer = False
            continue
        if line == "ABOUT" or line.startswith("Address : 320 Maltbie"):
            in_footer = True
            continue
        if in_footer or "식품/마켓" in section:
            continue

        if PHONE_RE.match(line):
            phone = line.replace("=", "").strip()
            if i + 1 >= len(lines) or not ANY_STATE_ADDR_RE.search(lines[i + 1]):
                continue

            addr = lines[i + 1]
            if i - 1 >= 0 and re.match(r"^\d+\s+", lines[i - 1]):
                addr = f"{lines[i - 1]} {addr}"

            if not GA_ADDR_RE.search(addr):
                continue

            cand_idx = i - 1
            if cand_idx >= 0 and re.match(r"^\d+\s+", lines[cand_idx]):
                cand_idx -= 1

            ko_name = ""
            if cand_idx >= 0:
                c1 = lines[cand_idx]
                if cand_idx - 1 >= 0 and lines[cand_idx - 1] == c1 and not is_promo_or_noise(c1):
                    ko_name = c1
                elif (
                    cand_idx - 1 >= 0
                    and not ANY_STATE_ADDR_RE.search(lines[cand_idx - 1])
                    and not PHONE_RE.match(lines[cand_idx - 1])
                    and not is_promo_or_noise(lines[cand_idx - 1])
                    and len(lines[cand_idx - 1].split()) <= 6
                ):
                    ko_name = lines[cand_idx - 1]
                elif not is_promo_or_noise(c1):
                    ko_name = c1

            if not ko_name:
                continue

            city, county = extract_city_county(addr)
            num_m = re.match(r"^\d+", addr)
            snum = num_m.group(0) if num_m else ""
            dedup_key = (re.sub(r"[^가-힣a-z0-9]", "", ko_name.lower()), snum)
            if dedup_key in seen:
                continue
            seen.add(dedup_key)

            en_kw = infer_en_keyword(ko_name)
            spec = map_specialty(section, ko_name)
            results.append([ko_name, en_kw or ko_name, en_kw, city, county, addr, spec, phone])

    os.makedirs(os.path.dirname(OUT_MASTER_CSV), exist_ok=True)
    with open(OUT_MASTER_CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["ko_name", "en_name", "search_keyword", "city", "county", "address", "specialty", "phone"])
        writer.writerows(results)

    print(f"✅ 파싱 완료! 조지아 식당 총 {len(results)}곳 추출 -> {OUT_MASTER_CSV}")

if __name__ == "__main__":
    main()
