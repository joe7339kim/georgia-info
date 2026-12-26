import csv
import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MASTER_CSV = os.path.join(BASE_DIR, "raw_data", "master_restaurants.csv")
REST_JSON = os.path.join(BASE_DIR, "data", "restaurants.json")

# 1. 기존 명부에 이미 있는 6곳 점수/키워드 업데이트
EXISTING_UPDATES = [
    ("돈마을", "Don Maeul", "DON MAEUL", 87, "B", "2026-10-20", "DON MAEUL | 2550 Pleasant Hill Rd Suite 300C Duluth, GA 30096 | October 20, 2026 | 87 B"),
    ("무봉리 순대국 (둘루스)", "Moobongri", "MOOBONGRI", 81, "B", "2026-12-10", "MOOBONGRI | 2550 Pleasant Hill Rd Suite 111 Duluth, GA 30096 | December 10, 2026 | 81 B"),
    ("두부마을", "Dubu Gong Bang", "DUBU GONG BANG", 91, "A", "2026-12-11", "DUBU GONG BANG | 2180 Pleasant Hill Rd Unit D Duluth, GA 30096 | December 11, 2026 | 91 A"),
    ("중국집", "Zoong Guk Jib", "ZOONG GUK JIB", 95, "A", "2026-10-09", "ZOONG GUK JIB | 3585 Peachtree Industrial Blvd Suite 136 Duluth, GA 30096 | October 9, 2026 | 95 A"),
    ("Jin Pho & Sushi", "Jin Pho Sushi", "JIN PHO SUSHI", 100, "A", "2026-04-02", "JIN PHO SUSHI | 2790 Lawrenceville-Suwanee Rd Suite 185 Suwanee, GA 30024 | April 2, 2026 | 100 A"),
    ("유미 카츠", "Yumee Katsu", "YUMEE KATSU", 96, "A", "2026-09-25", "YUMEE KATSU | 3473 Old Norcross Rd Suite 302 Duluth, GA 30096 | September 25, 2026 | 96 A"),
]

# 2. 최신 한인 업소 19곳 신규 추가
NEW_KOREAN_SPOTS = [
    ("공간 (GONGGAN)", "Gonggan", "GONGGAN", "Duluth", "둘루스", "Gwinnett", "2645 N Berkeley Lake Rd NW Bldg A1 Suite 109 & 110, Duluth, GA 30096", "한식 · 주점", 93, "A", "2026-08-11"),
    ("K 맘스 키친", "K Mom's Kitchen", "K MOM'S KITCHEN", "Duluth", "둘루스", "Gwinnett", "2645 N Berkeley Lake Rd NW Suite F-140, Duluth, GA 30096", "한식 · 도시락", 80, "B", "2026-10-01"),
    ("핏파이어 BBQ", "Pitfire BBQ", "PITFIRE BBQ", "Duluth", "둘루스", "Gwinnett", "2645 N Berkeley Lake Rd NW Suite 234-235, Duluth, GA 30096", "한식 · 바베큐", 95, "A", "2026-11-23"),
    ("라면 갤러리", "Ramyun Gallery", "RAMYUN GALLERY", "Duluth", "둘루스", "Gwinnett", "2645 N Berkeley Lake Rd NW Suite E-233, Duluth, GA 30096", "분식 · 라면", 91, "A", "2026-10-27"),
    ("씽 포차", "Ssing Pocha", "SSING POCHA", "Duluth", "둘루스", "Gwinnett", "2645 N Berkeley Lake Rd NW Suite D-228, Duluth, GA 30096", "한식 · 포차", 89, "B", "2026-10-08"),
    ("투하스 카페", "Twoha's Cafe", "TWOHA'S CAFE", "Duluth", "둘루스", "Gwinnett", "2645 N Berkeley Lake Rd NW Suite 231, Duluth, GA 30096", "카페 · 디저트", 85, "B", "2026-01-15"),
    ("조지아 스파랜드 식당", "Georgia Spa Land & Sauna", "Georgia Spa Land", "Duluth", "둘루스", "Gwinnett", "2645 N Berkeley Lake Rd NW Bldg C, Duluth, GA 30096", "한식 · 스파내식당", 96, "A", "2026-04-06"),
    ("제이드 누들 하우스", "Jade Noodle House", "JADE NOODLE HOUSE", "Duluth", "둘루스", "Gwinnett", "2550 Pleasant Hill Rd Suite 408, Duluth, GA 30096", "중식 · 면요리", 84, "B", "2026-11-23"),
    ("청춘쌀핫도그 (둘루스)", "Ssong's Hotdog", "SSONGS HOTDOG", "Duluth", "둘루스", "Gwinnett", "2550 Pleasant Hill Rd Suite 300C, Duluth, GA 30096", "분식 · 간식", 96, "A", "2026-09-29"),
    ("라이프 수프 (스와니)", "Life Soup", "LIFE SOUP", "Suwanee", "스와니", "Gwinnett", "1291 Old Peachtree Rd NW Suite 401, Suwanee, GA 30024", "한식 · 국밥", 80, "B", "2026-09-10"),
    ("라이브 가라오케", "Live Karaoke", "LIVE KARAOKE", "Suwanee", "스와니", "Gwinnett", "1291 Old Peachtree Rd NW Suite 121, Suwanee, GA 30024", "주점 · 가라오케", 99, "A", "2026-04-30"),
    ("만홍 (스와니)", "Man Hong", "MAN HONG", "Suwanee", "스와니", "Gwinnett", "1291 Old Peachtree Rd NW Suite B2, Suwanee, GA 30024", "중식", 95, "A", "2026-04-10"),
    ("놀리 소주 박스", "Noli Soju Box", "NOLI SOJU BOX", "Suwanee", "스와니", "Gwinnett", "1291 Old Peachtree Rd NW Unit 226 & 227, Suwanee, GA 30024", "한식 · 주점", 87, "B", "2026-10-30"),
    ("더 비빔밥 & BBQ", "The Bibimbab and BBQ", "THE BIBIMBAB", "Suwanee", "스와니", "Gwinnett", "1291 Old Peachtree Rd NW Suite 300, Suwanee, GA 30024", "한식 · 비빔밥", 95, "A", "2026-12-15"),
    ("와바 2 (스와니)", "Waba 2", "WABA 2", "Suwanee", "스와니", "Gwinnett", "1291 Old Peachtree Rd NW Suite 109, Suwanee, GA 30024", "일식 · 덮밥", 94, "A", "2026-12-16"),
    ("중국집 (스와니)", "Zoong Guk Jib Suwanee", "ZOONG GUK JIB", "Suwanee", "스와니", "Gwinnett", "1291 Old Peachtree Rd NW Suite 103, Suwanee, GA 30024", "중식", 80, "B", "2026-10-05"),
    ("아싸 테크 가라오케", "Assa Tech Karaoke", "ASSA TECH KARAOKE", "Duluth", "둘루스", "Gwinnett", "3230 Steve Reynolds Blvd #117, Duluth, GA 30096", "주점 · 가라오케", 83, "B", "2026-12-15"),
    ("브레드 뮤지엄", "Bread Museum", "BREAD MUSEUM", "Duluth", "둘루스", "Gwinnett", "3473 Old Norcross Rd Suite 306, Duluth, GA 30096", "제과점 · 카페", 97, "A", "2026-09-17"),
    ("단지 (DANJI)", "Danji", "DANJI", "Buford", "뷰포드", "Gwinnett", "3350 Buford Dr Suite A-160, Buford, GA 30519", "한식", 97, "A", "2026-08-10"),
]

def build_entry(idx, ko, en, kw, city, city_ko, county, addr, spec, phone, sc, gr, dt, raw):
    phone_line = f"• 전화번호: {phone}\n" if phone else ""
    return {
        "id": f"dph-rest-{city.lower().replace(' ', '')}-{idx:03d}",
        "category": "restaurant",
        "category_label": "식당 위생",
        "city": city,
        "city_ko": city_ko,
        "county": county,
        "en_name": en,
        "ko_name": ko,
        "search_keyword": kw,
        "phone": phone,
        "address": addr,
        "score_or_grade": f"{sc} / {gr}",
        "score_or_grade_en": f"{sc} / {gr}",
        "status_color": "green" if sc >= 90 else ("yellow" if sc >= 80 else "red"),
        "updated_date": dt,
        "raw_details": raw,
        "dining_metrics": {
            "history": f"정기점검 · 최신 {sc}점 ({gr}등급)",
            "deduction": f"{county} 보건국 공식 검증",
            "cos": "해당 없음",
            "repeat": "해당 없음",
        },
        "dining_metrics_en": {
            "history": f"Latest Inspection: {sc} ({gr})",
            "deduction": f"Verified by {county} Health Dept",
            "cos": "N/A",
            "repeat": "N/A",
        },
        "ai_summary": {
            "one_line": f"{city_ko}({county}) 소재 한인 업소 · {spec}",
            "detailed_report": (
                f"• 최신 검사 점수: {sc} / {gr}\n"
                f"• 검사 일자: {dt}\n"
                f"• 업종: {spec}\n"
                f"{phone_line}"
                f"• 등록 주소: {addr}"
            ),
            "tip": "하단 보건국 공식 조회 버튼으로 최신 위생점수를 확인하세요.",
        },
        "ai_summary_en": {
            "one_line": f"Korean dining in {city} ({county} County) · {spec}",
            "detailed_report": (
                f"• Latest Score: {sc} / {gr}\n"
                f"• Inspection Date: {dt}\n"
                f"• Category: {spec}\n"
                f"• Address: {addr}"
            ),
            "tip": "Click Official Health Report below for the latest inspection score.",
        },
    }

def main():
    with open(REST_JSON, "r", encoding="utf-8") as f:
        items = json.load(f)
    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    # 1. 기존 6곳 업데이트
    for ko, en, kw, sc, gr, dt, raw in EXISTING_UPDATES:
        target = next((x for x in items if ko in x["ko_name"]), None)
        if target:
            spec = target["dining_metrics"]["history"].split("·")[0].strip()
            updated_obj = build_entry(0, target["ko_name"], en, kw, target["city"], target["city_ko"], target["county"], target["address"], spec, target.get("phone", ""), sc, gr, dt, raw)
            updated_obj["id"] = target["id"]
            target.update(updated_obj)
        row = next((r for r in rows if ko in r["ko_name"]), None)
        if row:
            row["en_name"] = en
            row["search_keyword"] = kw

    # 2. 신규 19곳 추가
    existing_ko = {x["ko_name"].strip() for x in items}
    for ko, en, kw, city, city_ko, county, addr, spec, sc, gr, dt in NEW_KOREAN_SPOTS:
        if ko in existing_ko:
            continue
        raw = f"{kw} | {addr} | {dt} | {sc} {gr}"
        items.append(build_entry(len(items) + 1, ko, en, kw, city, city_ko, county, addr, spec, "", sc, gr, dt, raw))
        rows.append({
            "ko_name": ko,
            "en_name": en,
            "search_keyword": kw,
            "city": city,
            "county": county,
            "address": addr,
            "specialty": spec,
            "phone": "",
        })

    # 전체 ID 깔끔하게 재정렬
    for idx, x in enumerate(items, 1):
        x["id"] = f"dph-rest-{x['city'].lower().replace(' ', '')}-{idx:03d}"

    with open(REST_JSON, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)

    fieldnames = ["ko_name", "en_name", "search_keyword", "city", "county", "address", "specialty", "phone"]
    with open(MASTER_CSV, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)

    scored = sum(1 for x in items if "/" in str(x.get("score_or_grade", "")))
    print(f"🎉 플라자 발굴 업소 반영 완료! (총 식당: {len(items)}곳 / 공식 위생점수 확보: {scored}곳)")

if __name__ == "__main__":
    main()

