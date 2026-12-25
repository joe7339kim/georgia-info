import csv
import json
import os
import re

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REF_CSV = os.path.join(BASE_DIR, "raw_data", "korean_reference.csv")
SAMPLE_PATH = os.path.join(BASE_DIR, "sample_data.json")

CITY_KO_MAP = {
    "Duluth": "둘루스", "Suwanee": "스와니", "Johns Creek": "존스크릭",
    "Alpharetta": "알파레타", "Cumming": "커밍", "Buford": "뷰포드",
    "Sugar Hill": "슈가힐", "Lawrenceville": "로렌스빌", "Norcross": "노크로스",
    "Peachtree Corners": "피치트리코너스", "Doraville": "도라빌", "Chamblee": "챔블리",
    "Atlanta": "애틀랜타", "Dunwoody": "던우디", "Roswell": "로즈웰",
    "Marietta": "마리에타", "Smyrna": "스머나", "Canton": "캔턴",
    "Woodstock": "우드스탁", "Gainesville": "게인스빌", "Braselton": "브래즐턴",
    "Dacula": "다큘라", "Lilburn": "릴번", "Snellville": "스넬빌",
    "Tucker": "터커", "Decatur": "디케이터", "Stone Mountain": "스톤마운틴",
    "Lithonia": "리소니아", "Morrow": "모로우", "Riverdale": "리버데일",
    "Forest Park": "포레스트파크", "East Point": "이스트포인트",
    "Union City": "유니온시티", "Douglasville": "더글러스빌",
    "Fayetteville": "페이엣빌", "Stockbridge": "스톡브리지", "Mulberry": "멀베리"
}

CITY_WORDS_RE = re.compile(
    r"(duluth|suwanee|johnscreek|alpharetta|cumming|buford|sugarhill|lawrenceville|norcross|atlanta|doraville|chamblee|marietta|roswell|gwinnett|fulton|forsyth)",
    re.IGNORECASE
)

def extract_street_num(addr):
    m = re.match(r"^(\d+)", str(addr).strip())
    return m.group(1) if m else ""

def norm_text(t):
    s = re.sub(r"[^a-z0-9가-힣]", "", str(t).lower())
    return CITY_WORDS_RE.sub("", s)

with open(SAMPLE_PATH, "r", encoding="utf-8") as f:
    sample_data = json.load(f)

# [수정 1] 이미 위생점수가 수집된 ref- 항목은 지우지 않고 보존 (점수 미수집 ref-만 재정리)
preserved_data = []
for item in sample_data:
    item_id = str(item.get("id", ""))
    score_val = str(item.get("score_or_grade", ""))
    is_unscored_ref = item_id.startswith("ref-") and ("조회" in score_val or "클리닉" in score_val)
    if not is_unscored_ref:
        preserved_data.append(item)

sample_data = preserved_data

# 기존 항목 인덱싱
existing_items = []
existing_ids = set()
for item in sample_data:
    existing_ids.add(item["id"])
    if item.get("category") in ("hospital", "restaurant"):
        existing_items.append(item)

updated_cnt = 0
added_cnt = 0

with open(REF_CSV, "r", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    for idx, row in enumerate(reader, 1):
        cat = row["category"].strip()
        ko_name = row["ko_name"].strip()
        # [수정 2] CSV의 search_keyword(영문명) 열 함께 로드
        kw_name = row.get("search_keyword", "").strip()
        en_display = kw_name if kw_name else ko_name

        city = row["city"].strip()
        county = row["county"].strip()
        addr = row["address"].strip()
        spec = row["specialty"].strip()
        city_ko = CITY_KO_MAP.get(city, city)
        snum = extract_street_num(addr)

        ko_norm = norm_text(ko_name)
        kw_norm = norm_text(kw_name)

        # [수정 3] 한글명(ko_norm) + 영문 키워드(kw_norm) + 번지수(snum) 교차 매칭
        matched_target = None
        for ex in existing_items:
            if ex.get("category") != cat or ex.get("city", "").lower() != city.lower():
                continue

            ex_ko = norm_text(ex.get("ko_name", ""))
            ex_en = norm_text(ex.get("en_name", ""))
            if kw_norm and ex_en and len(kw_norm) >= 3 and len(ex_en) >= 3:
                if kw_norm not in ex_en and ex_en not in kw_norm:
                    continue
            ex_snum = extract_street_num(ex.get("address", ""))

            # 1) 한글 상호명 일치/포함
            ko_match = bool(ko_norm and (
                ko_norm == ex_ko or
                (len(ko_norm) >= 2 and (ko_norm in ex_ko or ex_ko in ko_norm)) or
                (len(ko_norm) >= 3 and ko_norm in ex_en)
            ))
            # 2) 영문 키워드 일치/포함 (예: bbqchicken <-> bbqchickenduluth)
            en_match = bool(kw_norm and len(kw_norm) >= 3 and (
                kw_norm == ex_en or kw_norm in ex_en or ex_en in kw_norm
            ))
            # 3) 같은 번지수 + 앞 4글자 이상 유사
            addr_name_match = bool(
                snum and snum == ex_snum and kw_norm and ex_en and
                len(kw_norm) >= 4 and kw_norm[:4] == ex_en[:4]
            )

            if ko_match or en_match or addr_name_match:
                matched_target = ex
                break

        if matched_target:
            matched_target["ko_name"] = ko_name
            if kw_name and matched_target.get("en_name") == matched_target.get("ko_name"):
                matched_target["en_name"] = kw_name
            if cat == "hospital" and "hospital_metrics" in matched_target:
                matched_target["hospital_metrics"]["specialties"] = spec
            updated_cnt += 1
            continue

        rid = f"ref-{cat}-{city.lower().replace(' ', '')}-{idx}"
        if rid in existing_ids:
            continue
        existing_ids.add(rid)

        if cat == "hospital":
            sample_data.append({
                "id": rid,
                "category": "hospital",
                "category_label": "병원·의료",
                "city": city,
                "city_ko": city_ko,
                "county": county,
                "en_name": en_display,
                "ko_name": ko_name,
                "address": addr,
                "score_or_grade": "한인 클리닉",
                "score_or_grade_en": "Korean Clinic",
                "status_color": "purple",
                "updated_date": "December 2026",
                "hospital_metrics": {
                    "emergency": spec,
                    "specialties": spec,
                    "korean_support": "한국어 진료 및 상담 지원",
                    "rating_insurance": "주요 건강보험 취급 (방문 전 확인)"
                },
                "hospital_metrics_en": {
                    "emergency": spec,
                    "specialties": spec,
                    "korean_support": "Korean-speaking Staff & Doctor",
                    "rating_insurance": "Major Insurances Accepted"
                },
                "ai_summary": {
                    "one_line": f"{city_ko}({county}) 소재 한인 의료기관 · {spec}",
                    "detailed_report": f"• 의료기관명: {ko_name}\n• 진료 분야: {spec}\n• 주소: {addr}",
                    "tip": "방문 전 전화로 진료 시간과 보유 보험 플랜 적용 여부를 확인하세요."
                },
                "ai_summary_en": {
                    "one_line": f"Korean medical clinic in {city} ({county} County) · {spec}",
                    "detailed_report": f"• Clinic: {en_display}\n• Specialty: {spec}\n• Address: {addr}",
                    "tip": "Call ahead to confirm office hours and insurance acceptance."
                }
            })
        else:
            is_gwinnett = (county.lower() == "gwinnett")
            sample_data.append({
                "id": rid,
                "category": "restaurant",
                "category_label": "식당 위생",
                "city": city,
                "city_ko": city_ko,
                "county": county,
                "en_name": en_display,
                "ko_name": ko_name,
                "address": addr,
                "score_or_grade": "귀넷 보건국 조회" if is_gwinnett else "주정부 DPH 조회",
                "score_or_grade_en": "Gwinnett Health" if is_gwinnett else "GA DPH",
                "status_color": "green",
                "updated_date": "December 2026",
                "dining_metrics": {
                    "history": f"{spec} · {'귀넷 보건국 관할' if is_gwinnett else '조지아 DPH 관할'}",
                    "deduction": "하단 보건국 공식 조회 링크 확인",
                    "cos": "해당 없음",
                    "repeat": "해당 없음"
                },
                "dining_metrics_en": {
                    "history": f"{spec} · {'GNR Health' if is_gwinnett else 'GA DPH'}",
                    "deduction": "Check official health report below",
                    "cos": "N/A",
                    "repeat": "N/A"
                },
                "ai_summary": {
                    "one_line": f"{city_ko}({county}) 소재 한인 업소 · {spec}",
                    "detailed_report": f"• 업소명: {ko_name}\n• 업종: {spec}\n• 주소: {addr}",
                    "tip": "하단 보건국 공식 조회 버튼으로 최신 위생점수를 확인하세요."
                },
                "ai_summary_en": {
                    "one_line": f"Korean dining in {city} ({county} County) · {spec}",
                    "detailed_report": f"• Name: {en_display}\n• Category: {spec}\n• Address: {addr}",
                    "tip": "Click Official Health Report below for the latest inspection score."
                }
            })
        added_cnt += 1

with open(SAMPLE_PATH, "w", encoding="utf-8") as f:
    json.dump(sample_data, f, ensure_ascii=False, indent=2)

print(f"✅ 재병합 완료! 상호 일치 업데이트 {updated_cnt}곳 + 신규 한인 업소 추가 {added_cnt}곳 (전체 {len(sample_data)}건)")
