import json, os, re, urllib.parse

BASE_DIR = r"C:\JOE\georgia-info"
DINING_PATH = os.path.join(BASE_DIR, "data", "dining.json")
SAMPLE_PATH = os.path.join(BASE_DIR, "sample_data.json")

with open(DINING_PATH, "r", encoding="utf-8") as f:
    dining = json.load(f)

# 1) 야구장 내 비한인 펍 1건 제외 및 영문만 있는 한인 식당 한글명 보완
KO_FIX = {
    "Golmok Daejang": "골목대장",
    "The Bibimbab And Bbq": "더 비빔밥 & BBQ",
    "Sushi Cafe": "스시 카페",
    "Paik'S Noodle": "홍콩반점 (Paik's Noodle)"
}

cleaned_dining = []
for item in dining:
    en = item.get("en_name", "")
    if "wicked weed" in en.lower() or "stripers stadium" in en.lower():
        continue
    if en in KO_FIX:
        item["ko_name"] = KO_FIX[en]
    cleaned_dining.append(item)

# 2) 존스크릭 · 알파레타 · 커밍 한인 식당 추가 (기존 스키마와 100% 동일)
NEW_RESTAURANTS = [
    {"en": "Thank U Chicken", "ko": "땡큐치킨 (존스크릭)", "city": "Johns Creek", "city_ko": "존스크릭", "county": "Fulton", "addr": "10305 Medlock Bridge Rd, Johns Creek, GA 30097"},
    {"en": "Stone Bowl House", "ko": "스톤볼하우스", "city": "Johns Creek", "city_ko": "존스크릭", "county": "Fulton", "addr": "5805 State Bridge Rd, Johns Creek, GA 30097"},
    {"en": "Kang Nam Japanese Restaurant", "ko": "강남일식", "city": "Johns Creek", "city_ko": "존스크릭", "county": "Fulton", "addr": "5805 State Bridge Rd, Johns Creek, GA 30097"},
    {"en": "K-BBQ Factory", "ko": "K-BBQ 팩토리", "city": "Johns Creek", "city_ko": "존스크릭", "county": "Fulton", "addr": "10900 Medlock Bridge Rd, Johns Creek, GA 30097"},
    {"en": "Pelicana Chicken", "ko": "페리카나 치킨 (존스크릭)", "city": "Johns Creek", "city_ko": "존스크릭", "county": "Fulton", "addr": "10305 Medlock Bridge Rd, Johns Creek, GA 30097"},
    {"en": "Yet Tuh", "ko": "옛터 (존스크릭)", "city": "Johns Creek", "city_ko": "존스크릭", "county": "Fulton", "addr": "9775 Medlock Bridge Rd, Johns Creek, GA 30097"},
    {"en": "Ari Korean Steakhouse", "ko": "아리 코리안 스테이크하우스", "city": "Johns Creek", "city_ko": "존스크릭", "county": "Fulton", "addr": "9700 Medlock Bridge Rd, Johns Creek, GA 30097"},
    {"en": "Tous Les Jours", "ko": "뚜레쥬르 (존스크릭)", "city": "Johns Creek", "city_ko": "존스크릭", "county": "Fulton", "addr": "10305 Medlock Bridge Rd, Johns Creek, GA 30097"},
    {"en": "Jang Su Jang", "ko": "장수장 (알파레타)", "city": "Alpharetta", "city_ko": "알파레타", "county": "Fulton", "addr": "3645 Marketplace Blvd, Alpharetta, GA 30005"},
    {"en": "Breakers Korean BBQ", "ko": "브레이커스 코리안 BBQ (알파레타)", "city": "Alpharetta", "city_ko": "알파레타", "county": "Fulton", "addr": "3645 Marketplace Blvd, Alpharetta, GA 30005"},
    {"en": "Paris Baguette", "ko": "파리바게뜨 (알파레타)", "city": "Alpharetta", "city_ko": "알파레타", "county": "Fulton", "addr": "3645 Marketplace Blvd, Alpharetta, GA 30005"},
    {"en": "Cho Sun Ok", "ko": "조선옥 (커밍)", "city": "Cumming", "city_ko": "커밍", "county": "Forsyth", "addr": "410 Peachtree Pkwy, Cumming, GA 30041"},
    {"en": "Manna Korean Restaurant", "ko": "만나 한식당 (커밍)", "city": "Cumming", "city_ko": "커밍", "county": "Forsyth", "addr": "5485 Bethelview Rd, Cumming, GA 30040"},
    {"en": "bb.q Chicken", "ko": "비비큐 치킨 (커밍)", "city": "Cumming", "city_ko": "커밍", "county": "Forsyth", "addr": "410 Peachtree Pkwy, Cumming, GA 30041"},
    {"en": "Umaido", "ko": "우마이도 (커밍/스와니)", "city": "Cumming", "city_ko": "커밍", "county": "Forsyth", "addr": "2790 Lawrenceville-Suwanee Rd, Suwanee, GA 30024"},
    {"en": "Cupbop", "ko": "컵밥 (커밍)", "city": "Cumming", "city_ko": "커밍", "county": "Forsyth", "addr": "580 Atlanta Rd, Cumming, GA 30040"},
]

existing_ids = {item["id"] for item in cleaned_dining}
added = 0

for r in NEW_RESTAURANTS:
    c_slug = re.sub(r"[^a-z0-9]", "", r["city"].lower())
    n_slug = re.sub(r"[^a-z0-9]", "", r["en"].lower())
    rid = f"rest-{c_slug}-{n_slug}"
    if rid in existing_ids:
        continue

    dph_url = f"https://healthinspections.us{urllib.parse.quote(r['en'])}&city={urllib.parse.quote(r['city'])}"
    entry = {
        "id": rid,
        "category": "dining",
        "category_label": "식당 위생",
        "city": r["city"],
        "city_ko": r["city_ko"],
        "county": r["county"],
        "en_name": r["en"],
        "ko_name": r["ko"],
        "address": r["addr"],
        "score_or_grade": "DPH 조회",
        "score_or_grade_en": "GA DPH",
        "status_color": "green",
        "updated_date": "December 2026",
        "dining_metrics": "조지아 보건부(DPH) 관할 · 공식 위생점수 조회 가능",
        "dining_metrics_en": "GA DPH Jurisdiction · Official Inspection Lookup",
        "ai_summary": f"{r['city_ko']}({r['county']} 카운티) 소재 한인 업소입니다. 하단 공식 조회 버튼으로 최신 위생점수를 확인할 수 있습니다.",
        "ai_summary_en": f"Korean dining establishment in {r['city']} ({r['county']} County). Check official GA DPH score via the link below.",
        "official_url": dph_url
    }
    cleaned_dining.append(entry)
    existing_ids.add(rid)
    added += 1

with open(DINING_PATH, "w", encoding="utf-8") as f:
    json.dump(cleaned_dining, f, ensure_ascii=False, indent=2)

with open(SAMPLE_PATH, "r", encoding="utf-8") as f:
    sample = json.load(f)

non_dining = [item for item in sample if item.get("category") != "dining"]
merged = non_dining + cleaned_dining

with open(SAMPLE_PATH, "w", encoding="utf-8") as f:
    json.dump(merged, f, ensure_ascii=False, indent=2)

print(f"✅ 최종 완료! 귀넷 정제 + 풀턴/포사이스 {added}곳 추가 -> 식당 총 {len(cleaned_dining)}곳 (전체 {len(merged)}건)")
