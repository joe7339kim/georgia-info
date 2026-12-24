import csv
import json
import os
import re

BASE_DIR = r"C:\JOE\georgia-info"
CSV_PATH = os.path.join(BASE_DIR, "raw_data", "Enrollment_by_Subgroup_Metrics_2024-25_2026-02-19_00_31_56.csv")
SAMPLE_PATH = os.path.join(BASE_DIR, "sample_data.json")

def norm_name(s):
    s = str(s).lower().strip()
    s = re.sub(r"\bschool\b|\belementary\b|\bmiddle\b|\bhigh\b", "", s)
    return re.sub(r"[^a-z0-9]", "", s)

def fmt_pct(val):
    try:
        v = float(val)
        return f"{v:.1f}%"
    except (ValueError, TypeError):
        return None

def fmt_int(val):
    try:
        v = int(float(str(val).replace(",", "").strip()))
        return f"{v:,}" if v > 0 else None
    except (ValueError, TypeError):
        return None

# 1) CSV에서 총 재학생 수 컬럼 자동 탐색 및 학교별 데이터 로드
school_stats = {}
with open(CSV_PATH, "r", encoding="utf-8-sig", errors="ignore") as f:
    reader = csv.DictReader(f)
    headers = reader.fieldnames or []
    # 총 재학생 수 컬럼 후보 탐색 (예: ENROLL_COUNT_TOTAL, TOTAL_ENROLL_CNT, ALL_STUDENTS_CNT 등)
    total_col = next(
        (h for h in headers if any(k in h.upper() for k in ["TOTAL_ENROLL", "ENROLL_TOTAL", "ENROLL_COUNT_ALL", "ALL_STUDENTS", "TOTAL_CNT", "STUDENT_CNT"])),
        None
    )

    for row in reader:
        if row.get("DETAIL_LVL_DESC", "").strip().lower() != "school":
            continue
        dstrct = row.get("SCHOOL_DSTRCT_NM", "").lower()
        if not any(c in dstrct for c in ["gwinnett", "fulton", "forsyth", "buford"]):
            continue

        # 총 재학생 수 추출 (직접 컬럼이 없으면 남학생+여학생 합산으로 자동 계산)
        total_students = fmt_int(row.get(total_col)) if total_col else None
        if not total_students:
            try:
                m_cnt = float(row.get("ENROLL_COUNT_MALE") or 0)
                f_cnt = float(row.get("ENROLL_COUNT_FEMALE") or 0)
                if m_cnt + f_cnt > 0:
                    total_students = f"{int(m_cnt + f_cnt):,}"
            except ValueError:
                pass

        inst_name = row.get("INSTN_NAME", "").strip()
        key = norm_name(inst_name)
        school_stats[key] = {
            "total": total_students,
            "asian": fmt_pct(row.get("ENROLL_PCT_ASIAN")),
            "white": fmt_pct(row.get("ENROLL_PCT_WHITE")),
            "black": fmt_pct(row.get("ENROLL_PCT_BLACK")),
            "hispanic": fmt_pct(row.get("ENROLL_PCT_HISPANIC")),
            "gifted": fmt_pct(row.get("ENROLL_PCT_GIFTED")),
            "esol": fmt_pct(row.get("ENROLL_PCT_ESOL")),
        }

# 2) sample_data.json 내 학교 데이터 업데이트
with open(SAMPLE_PATH, "r", encoding="utf-8") as f:
    sample_data = json.load(f)

matched_count = 0
for item in sample_data:
    if item.get("category") != "school":
        continue

    en_key = norm_name(item.get("en_name", ""))
    st = school_stats.get(en_key)
    if not st:
        for k, v in school_stats.items():
            if len(en_key) >= 5 and (en_key in k or k in en_key):
                st = v
                break

    if st and st["asian"] is not None:
        matched_count += 1
        race_ko = f"아시안 {st['asian']} · 백인 {st['white']} · 흑인 {st['black']} · 히스패닉 {st['hispanic']}"
        race_en = f"Asian {st['asian']} · White {st['white']} · Black {st['black']} · Hispanic {st['hispanic']}"

        if st["total"]:
            demo_ko = f"총 {st['total']}명 · {race_ko}"
            demo_en = f"{st['total']} students · {race_en}"
        else:
            demo_ko = race_ko
            demo_en = race_en

        extra_ko, extra_en = [], []
        if st["gifted"]:
            extra_ko.append(f"영재반(Gifted) {st['gifted']}")
            extra_en.append(f"Gifted {st['gifted']}")
        if st["esol"]:
            extra_ko.append(f"ESOL {st['esol']}")
            extra_en.append(f"ESOL {st['esol']}")

        # 요약 카드 업데이트
        if "school_metrics" in item:
            item["school_metrics"]["demographics"] = demo_ko
        if "school_metrics_en" in item:
            item["school_metrics_en"]["demographics"] = demo_en

        # 상세 리포트 기존 추가 줄 정리 후 추천 1 포맷으로 재작성
        base_ko = item.get("ai_summary", {}).get("detailed_report", "").split("\n• 학생 인종 구성:")[0].split("\n• 총 재학생 수")[0]
        new_ko = ""
        if st["total"]:
            new_ko += f"\n• 총 재학생 수 (Enrollment): {st['total']}명"
        new_ko += f"\n• 인종 구성 (Race & Ethnicity): {race_ko}"
        if extra_ko:
            new_ko += f"\n• 특화 · 언어 지원: {' · '.join(extra_ko)}"
        item["ai_summary"]["detailed_report"] = base_ko + new_ko

        base_en = item.get("ai_summary_en", {}).get("detailed_report", "").split("\n• Demographics:")[0].split("\n• Enrollment:")[0]
        new_en = ""
        if st["total"]:
            new_en += f"\n• Enrollment: {st['total']} students"
        new_en += f"\n• Race & Ethnicity: {race_en}"
        if extra_en:
            new_en += f"\n• Programs: {' · '.join(extra_en)}"
        item["ai_summary_en"]["detailed_report"] = base_en + new_en

with open(SAMPLE_PATH, "w", encoding="utf-8") as f:
    json.dump(sample_data, f, ensure_ascii=False, indent=2)

print(f"✅ 재학생 수 + 인종 구성(추천 1 포맷) 반영 완료! ({matched_count}개 학교)")
