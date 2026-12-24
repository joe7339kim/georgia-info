import csv
import json
import os
import re

BASE_DIR = r"C:\JOE\georgia-info"
SAMPLE_PATH = os.path.join(BASE_DIR, "sample_data.json")
CSV_PATH = os.path.join(BASE_DIR, "raw_data", "curated_korean_places.csv")

with open(SAMPLE_PATH, "r", encoding="utf-8") as f:
    old_data = json.load(f)

old_map = {item["id"]: item for item in old_data}

# 학교 290곳 + 연방 CMS 종합병원 6곳은 원본 그대로 보존
preserved = [
    item for item in old_data
    if item.get("category") == "school"
    or item.get("score_or_grade") in ("CMS 종합병원", "종합병원")
    or "medical center" in item.get("en_name", "").lower()
]

curated_items = []
with open(CSV_PATH, "r", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    for row in reader:
        cat = row["category"].strip().lower()
        city = row["city"].strip()
        city_ko = row["city_ko"].strip()
        county = row["county"].strip()
        ko_name = row["ko_name"].strip()
        en_name = row["en_name"].strip()
        addr = row["address"].strip()
        score = row["score_or_grade"].strip()
        spec = row["specialty_or_type"].strip()
        tip = row["tip"].strip()

        if not en_name:
            continue

        rid = row["id"].strip()
        if not rid:
            prefix = "hosp" if cat == "hospital" else "rest"
            c_slug = re.sub(r"[^a-z0-9]", "", city.lower())
            n_slug = re.sub(r"[^a-z0-9]", "", en_name.lower())
            rid = f"{prefix}-{c_slug}-{n_slug}"

        # 기존 데이터에 있던 항목이면 기존 상세 지표(실제 위생점수/NPI 정보 등)를 유지한 채 이름·주소·진료과 업데이트
        if rid in old_map:
            entry = old_map[rid]
            entry["city"] = city
            entry["city_ko"] = city_ko
            entry["county"] = county
            entry["ko_name"] = ko_name
            entry["en_name"] = en_name
            entry["address"] = addr
            if score:
                entry["score_or_grade"] = score
            if cat == "hospital" and "hospital_metrics" in entry and spec:
                entry["hospital_metrics"]["specialties"] = spec
            if tip and "ai_summary" in entry:
                entry["ai_summary"]["tip"] = tip
            curated_items.append(entry)
        else:
            # 새로 추가된 업소 생성
            if cat == "hospital":
                curated_items.append({
                    "id": rid,
                    "category": "hospital",
                    "category_label": "병원·의료",
                    "city": city,
                    "city_ko": city_ko,
                    "county": county,
                    "en_name": en_name,
                    "ko_name": ko_name,
                    "address": addr,
                    "score_or_grade": score or "한인 클리닉",
                    "score_or_grade_en": "Korean Clinic",
                    "status_color": "purple",
                    "updated_date": "December 2026",
                    "hospital_metrics": {
                        "emergency": spec or "한인 전문 클리닉",
                        "specialties": spec or "일반·전문 진료",
                        "korean_support": "한국어 진료 및 상담 지원",
                        "rating_insurance": "주요 건강보험 취급 (방문 전 확인)"
                    },
                    "hospital_metrics_en": {
                        "emergency": spec or "Korean Clinic",
                        "specialties": spec or "General & Specialty Care",
                        "korean_support": "Korean-speaking Staff & Doctor",
                        "rating_insurance": "Major Insurances Accepted"
                    },
                    "ai_summary": {
                        "one_line": f"{city_ko}({county}) 소재 한인 의료기관 · {spec}",
                        "detailed_report": f"• 의료기관명: {ko_name}\n• 영문명: {en_name}\n• 진료 분야: {spec}\n• 주소: {addr}",
                        "tip": tip or "방문 전 보험 적용 여부를 전화로 확인하세요."
                    },
                    "ai_summary_en": {
                        "one_line": f"Korean clinic in {city} ({county} County) · {spec}",
                        "detailed_report": f"• Clinic: {en_name} ({ko_name})\n• Specialty: {spec}\n• Address: {addr}",
                        "tip": tip or "Call ahead to verify insurance coverage."
                    }
                })
            else:
                is_gwinnett = (county.lower() == "gwinnett")
                curated_items.append({
                    "id": rid,
                    "category": "restaurant",
                    "category_label": "식당 위생",
                    "city": city,
                    "city_ko": city_ko,
                    "county": county,
                    "en_name": en_name,
                    "ko_name": ko_name,
                    "address": addr,
                    "score_or_grade": score or ("귀넷 보건국 조회" if is_gwinnett else "주정부 DPH 조회"),
                    "score_or_grade_en": "Gwinnett Health" if is_gwinnett else "GA DPH",
                    "status_color": "green",
                    "updated_date": "December 2026",
                    "dining_metrics": {
                        "history": spec or ("귀넷 보건국 관할" if is_gwinnett else "조지아 DPH 관할"),
                        "deduction": "하단 보건국 공식 조회 링크 확인",
                        "cos": "해당 없음",
                        "repeat": "해당 없음"
                    },
                    "dining_metrics_en": {
                        "history": spec or ("GNR Health" if is_gwinnett else "GA DPH"),
                        "deduction": "Check official health report below",
                        "cos": "N/A",
                        "repeat": "N/A"
                    },
                    "ai_summary": {
                        "one_line": f"{city_ko}({county}) 소재 한인 업소 · {spec}",
                        "detailed_report": f"• 업소명: {ko_name}\n• 영문명: {en_name}\n• 업종: {spec}\n• 주소: {addr}",
                        "tip": tip or "하단 보건국 공식 조회 버튼으로 최신 위생점수를 확인하세요."
                    },
                    "ai_summary_en": {
                        "one_line": f"Korean dining in {city} ({county} County) · {spec}",
                        "detailed_report": f"• Name: {en_name} ({ko_name})\n• Category: {spec}\n• Address: {addr}",
                        "tip": tip or "Click Official Health Report below for the latest inspection score."
                    }
                })

merged = preserved + curated_items
with open(SAMPLE_PATH, "w", encoding="utf-8") as f:
    json.dump(merged, f, ensure_ascii=False, indent=2)

print(f"✅ 마스터 CSV 동기화 완료! (보존 {len(preserved)}건 + 큐레이션 {len(curated_items)}건 = 총 {len(merged)}건)")
