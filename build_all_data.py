import os
import glob
import json
import re
import pandas as pd

RAW_DIR = "raw_data"
DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)

TARGET_CITIES = {
    "DULUTH": ("Duluth", "둘루스", "Gwinnett"),
    "JOHNS CREEK": ("Johns Creek", "존스크릭", "Fulton"),
    "SUWANEE": ("Suwanee", "스와니", "Gwinnett"),
    "SUGAR HILL": ("Sugar Hill", "슈가힐", "Gwinnett"),
    "BUFORD": ("Buford", "뷰포드", "Gwinnett"),
    "BRASELTON": ("Braselton", "브래즐턴", "Gwinnett"),
    "HOSCHTON": ("Braselton", "브래즐턴", "Gwinnett"),
    "CUMMING": ("Cumming", "커밍", "Forsyth"),
    "ALPHARETTA": ("Alpharetta", "알파레타", "Fulton"),
}

TARGET_DISTRICTS = ["GWINNETT COUNTY", "FULTON COUNTY", "FORSYTH COUNTY", "BUFORD CITY"]

def find_file(prefix):
    files = glob.glob(os.path.join(RAW_DIR, f"{prefix}*"))
    return files[0] if files else None

def clean_num(val):
    if pd.isna(val):
        return None
    s = str(val).replace("%", "").strip()
    try:
        return round(float(s), 1)
    except:
        return None

HOSPITAL_DICT = {
    "NORTHSIDE HOSPITAL FORSYTH": ("노스사이드 병원 포사이스", "Cumming", "커밍"),
    "EMORY JOHNS CREEK HOSPITAL": ("에모리 존스크릭 병원", "Johns Creek", "존스크릭"),
    "NORTHSIDE HOSPITAL DULUTH": ("노스사이드 병원 둘루스", "Duluth", "둘루스"),
    "NORTHSIDE HOSPITAL GWINNETT": ("노스사이드 병원 귀넷", "Duluth", "둘루스"),
    "WELLSTAR NORTH FULTON MEDICAL CENTER": ("웰스타 노스 풀턴 메디컬 센터", "Alpharetta", "알파레타"),
    "WELLSTAR NORTH FULTON HOSPITAL": ("웰스타 노스 풀턴 병원", "Alpharetta", "알파레타"),
    "NORTHEAST GEORGIA MEDICAL CENTER BRASELTON": ("노스이스트 조지아 병원 브래즐턴", "Braselton", "브래즐턴"),
    "NORTHEAST GEORGIA MEDICAL CENTER GAINESVILLE": ("노스이스트 조지아 병원 게인즈빌", "Braselton", "브래즐턴"),
    "NORTHSIDE HOSPITAL ATLANTA": ("노스사이드 병원 애틀랜타 (본원)", "Alpharetta", "알파레타"),
    "EMORY SAINT JOSEPH'S HOSPITAL": ("에모리 세인트 조셉 병원", "Alpharetta", "알파레타"),
}

EXTENDED_HOSP_CITIES = {
    **TARGET_CITIES,
    "ROSWELL": ("Alpharetta", "알파레타", "Fulton"),
    "LAWRENCEVILLE": ("Duluth", "둘루스", "Gwinnett"),
    "SANDY SPRINGS": ("Alpharetta", "알파레타", "Fulton"),
}

def translate_hosp_ko(name_upper):
    if name_upper in HOSPITAL_DICT:
        return HOSPITAL_DICT[name_upper][0]
    ko = name_upper.title()
    for old, new in [
        ("Northside Hospital", "노스사이드 병원"),
        ("Emory", "에모리"),
        ("Wellstar", "웰스타"),
        ("Northeast Georgia Medical Center", "노스이스트 조지아 병원"),
        ("Medical Center", "메디컬 센터"),
        ("Hospital", "병원"),
    ]:
        ko = ko.replace(old, new)
    return ko

def build_hospitals():
    path = find_file("Hospital_General_Information")
    if not path:
        print("⚠️ 병원 CSV 파일을 찾지 못했습니다.")
        return []
    df = pd.read_csv(path, dtype=str)
    ga = df[df["State"].str.upper() == "GA"].copy()
    results = []
    for _, row in ga.iterrows():
        city_raw = str(row.get("City/Town", row.get("City", ""))).strip().upper()
        name_raw = str(row.get("Facility Name", row.get("Hospital Name", ""))).strip()
        name_upper = name_raw.upper()

        if name_upper in HOSPITAL_DICT:
            ko_name, city_en, city_ko = HOSPITAL_DICT[name_upper]
            default_county = "Fulton" if city_en in ["Johns Creek", "Alpharetta"] else ("Forsyth" if city_en == "Cumming" else "Gwinnett")
        elif city_raw in EXTENDED_HOSP_CITIES:
            city_en, city_ko, default_county = EXTENDED_HOSP_CITIES[city_raw]
            ko_name = translate_hosp_ko(name_upper)
        else:
            continue

        county = str(row.get("County/Parish", row.get("County Name", default_county))).title()
        name_en = name_raw.title()
        addr = f"{str(row.get('Address', '')).title()}, {str(row.get('City/Town', city_en)).title()}, GA {str(row.get('ZIP Code', ''))[:5]}"
        rating = str(row.get("Hospital overall rating", "Not Available")).strip()
        er = str(row.get("Emergency Services", "Yes")).strip()
        hosp_type_en = str(row.get("Hospital Type", "Acute Care Hospitals")).strip()
        hosp_type_ko = "급성기 종합병원" if "ACUTE" in hosp_type_en.upper() else ("재활·전문병원" if "REHAB" in hosp_type_en.upper() else "종합 의료기관")

        star_ko = f"CMS 별 {rating}개" if rating.isdigit() else "종합병원"
        star_en = f"CMS {rating}-Star" if rating.isdigit() else "General Hospital"
        er_ko = "24시간 응급실(ER)" if er.lower() == "yes" else "외래/전문병원"
        er_en = "24/7 ER" if er.lower() == "yes" else "Specialty Care"

        results.append({
            "id": f"hosp-{city_en.lower().replace(' ', '')}-{re.sub(r'[^a-z0-9]', '', name_en.lower())[:18]}",
            "category": "hospital",
            "category_label": "병원·의료",
            "city": city_en,
            "city_ko": city_ko,
            "county": county,
            "en_name": name_en,
            "ko_name": ko_name,
            "address": addr,
            "score_or_grade": f"{star_ko} / {er_ko}",
            "score_or_grade_en": f"{star_en} / {er_en}",
            "status_color": "purple",
            "updated_date": "2026-12-23",
            "raw_details": f"{hosp_type_en}, Emergency Services: {er}, CMS Rating: {rating}/5.",
            "hospital_metrics": {
                "emergency": f"{er_ko} 운영 ({county} 카운티)",
                "specialties": f"{hosp_type_ko} · 정밀진단/수술",
                "korean_support": "무료 한국어 전화/화상 의료 통역 지원",
                "rating_insurance": f"연방 {star_ko} (5점 만점) · 주요 사보험 적용"
            },
            "hospital_metrics_en": {
                "emergency": f"{er_en} ({county} County)",
                "specialties": f"{hosp_type_en} · Inpatient & Outpatient",
                "korean_support": "Free Korean Medical Interpretation Available",
                "rating_insurance": f"{star_en} (out of 5) · Major PPO/HMO Accepted"
            },
            "ai_summary": {
                "one_line": f"{city_ko} 생활권의 공식 등록 {hosp_type_ko}으로 {er_ko} 서비스를 제공합니다.",
                "detailed_report": f"• 병원 유형: {hosp_type_ko} ({hosp_type_en})\n• 응급실 운영 여부: {er_ko}\n• 연방 메디케어(CMS) 공식 품질 평가: {rating} / 5",
                "tip": "방문 접수 시 'Korean Interpreter'를 요청하시면 무료 통역 지원을 받으실 수 있습니다."
            },
            "ai_summary_en": {
                "one_line": f"CMS-registered {hosp_type_en.lower()} serving the {city_en} community.",
                "detailed_report": f"• Facility Type: {hosp_type_en}\n• Emergency Services: {er}\n• CMS Overall Quality Rating: {rating} / 5",
                "tip": "Complimentary Korean interpretation services are available upon check-in."
            }
        })
    with open(os.path.join(DATA_DIR, "hospitals.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"✅ 병원 데이터 생성 완료: {len(results)}곳 -> data/hospitals.json")
    return results


SCHOOL_DICT = {
    "NORTHVIEW HIGH SCHOOL": ("노스뷰 고등학교", "Johns Creek", "존스크릭", "Fulton"),
    "RIVER TRAIL MIDDLE SCHOOL": ("리버트레일 중학교", "Johns Creek", "존스크릭", "Fulton"),
    "SHAKERAG ELEMENTARY SCHOOL": ("셰이커랙 초등학교", "Johns Creek", "존스크릭", "Fulton"),
    "WILSON CREEK ELEMENTARY SCHOOL": ("윌슨크릭 초등학교", "Johns Creek", "존스크릭", "Fulton"),
    "FINDLEY OAKS ELEMENTARY SCHOOL": ("파인들리오크 초등학교", "Johns Creek", "존스크릭", "Fulton"),
    "JOHNS CREEK HIGH SCHOOL": ("존스크릭 고등학교", "Johns Creek", "존스크릭", "Fulton"),
    "AUTREY MILL MIDDLE SCHOOL": ("오트리밀 중학교", "Johns Creek", "존스크릭", "Fulton"),
    "CHATTAHOOCHEE HIGH SCHOOL": ("채타후치 고등학교", "Johns Creek", "존스크릭", "Fulton"),
    "TAYLOR ROAD MIDDLE SCHOOL": ("테일러로드 중학교", "Johns Creek", "존스크릭", "Fulton"),
    "ALPHARETTA HIGH SCHOOL": ("알파레타 고등학교", "Alpharetta", "알파레타", "Fulton"),
    "WEBB BRIDGE MIDDLE SCHOOL": ("웹브릿지 중학교", "Alpharetta", "알파레타", "Fulton"),
    "LAKE WINDWARD ELEMENTARY SCHOOL": ("레이크윈드워드 초등학교", "Alpharetta", "알파레타", "Fulton"),
    "CREEK VIEW ELEMENTARY SCHOOL": ("크릭뷰 초등학교", "Alpharetta", "알파레타", "Fulton"),
    "MILTON HIGH SCHOOL": ("밀턴 고등학교", "Alpharetta", "알파레타", "Fulton"),
    "NORTH GWINNETT HIGH SCHOOL": ("노스 귀넷 고등학교", "Suwanee", "스와니", "Gwinnett"),
    "NORTH GWINNETT MIDDLE SCHOOL": ("노스 귀넷 중학교", "Suwanee", "스와니", "Gwinnett"),
    "LEVEL CREEK ELEMENTARY SCHOOL": ("레벨크릭 초등학교", "Suwanee", "스와니", "Gwinnett"),
    "ROBERTS ELEMENTARY SCHOOL": ("로버츠 초등학교", "Suwanee", "스와니", "Gwinnett"),
    "SUWANEE ELEMENTARY SCHOOL": ("스와니 초등학교", "Suwanee", "스와니", "Gwinnett"),
    "PEACHTREE RIDGE HIGH SCHOOL": ("피치트리릿지 고등학교", "Suwanee", "스와니", "Gwinnett"),
    "HULL MIDDLE SCHOOL": ("헐 중학교", "Duluth", "둘루스", "Gwinnett"),
    "PARSONS ELEMENTARY SCHOOL": ("파슨스 초등학교", "Suwanee", "스와니", "Gwinnett"),
    "BURNNETTE ELEMENTARY SCHOOL": ("버넷 초등학교", "Suwanee", "스와니", "Gwinnett"),
    "BURNETTE ELEMENTARY SCHOOL": ("버넷 초등학교", "Suwanee", "스와니", "Gwinnett"),
    "COLLINS HILL HIGH SCHOOL": ("콜린스힐 고등학교", "Suwanee", "스와니", "Gwinnett"),
    "LANIER HIGH SCHOOL": ("래니어 고등학교", "Sugar Hill", "슈가힐", "Gwinnett"),
    "LANIER MIDDLE SCHOOL": ("래니어 중학교", "Sugar Hill", "슈가힐", "Gwinnett"),
    "SUGAR HILL ELEMENTARY SCHOOL": ("슈가힐 초등학교", "Sugar Hill", "슈가힐", "Gwinnett"),
    "SYCAMORE ELEMENTARY SCHOOL": ("시카모어 초등학교", "Sugar Hill", "슈가힐", "Gwinnett"),
    "WHITE OAK ELEMENTARY SCHOOL": ("화이트오크 초등학교", "Sugar Hill", "슈가힐", "Gwinnett"),
    "MILL CREEK HIGH SCHOOL": ("밀크릭 고등학교", "Braselton", "브래즐턴", "Gwinnett"),
    "OSBORNE MIDDLE SCHOOL": ("오스본 중학교", "Braselton", "브래즐턴", "Gwinnett"),
    "DUNCAN CREEK ELEMENTARY SCHOOL": ("던컨크릭 초등학교", "Braselton", "브래즐턴", "Gwinnett"),
    "PUCKETT'S MILL ELEMENTARY SCHOOL": ("퍼켓밀 초등학교", "Braselton", "브래즐턴", "Gwinnett"),
    "SECKINGER HIGH SCHOOL": ("세클러 고등학교 (AI특화)", "Braselton", "브래즐턴", "Gwinnett"),
    "GLENN C. JONES MIDDLE SCHOOL": ("글렌 C. 존스 중학교", "Braselton", "브래즐턴", "Gwinnett"),
    "IVY CREEK ELEMENTARY SCHOOL": ("아이비크릭 초등학교", "Braselton", "브래즐턴", "Gwinnett"),
    "CHATTAHOOCHEE ELEMENTARY SCHOOL": ("채타후치 초등학교", "Duluth", "둘루스", "Gwinnett"),
    "DULUTH HIGH SCHOOL": ("둘루스 고등학교", "Duluth", "둘루스", "Gwinnett"),
    "DULUTH MIDDLE SCHOOL": ("둘루스 중학교", "Duluth", "둘루스", "Gwinnett"),
    "MASON ELEMENTARY SCHOOL": ("메이슨 초등학교", "Duluth", "둘루스", "Gwinnett"),
    "GWINNETT SCHOOL OF MATHEMATICS, SCIENCE AND TECHNOLOGY": ("귀넷 과학기술고 (GSMST)", "Duluth", "둘루스", "Gwinnett"),
    "LAMBERT HIGH SCHOOL": ("램버트 고등학교", "Suwanee", "스와니", "Forsyth"),
    "RIVERWATCH MIDDLE SCHOOL": ("리버워치 중학교", "Suwanee", "스와니", "Forsyth"),
    "SETTLES BRIDGE ELEMENTARY SCHOOL": ("세틀스브릿지 초등학교", "Suwanee", "스와니", "Forsyth"),
    "SOUTH FORSYTH HIGH SCHOOL": ("사우스 포사이스 고등학교", "Cumming", "커밍", "Forsyth"),
    "PINEY GROVE MIDDLE SCHOOL": ("파인이그로브 중학교", "Cumming", "커밍", "Forsyth"),
    "SHILOH POINT ELEMENTARY SCHOOL": ("샤일로포인트 초등학교", "Cumming", "커밍", "Forsyth"),
    "WEST FORSYTH HIGH SCHOOL": ("웨스트 포사이스 고등학교", "Cumming", "커밍", "Forsyth"),
    "ALLIANCE ACADEMY FOR INNOVATION": ("얼라이언스 이노베이션 고교", "Cumming", "커밍", "Forsyth"),
    "BUFORD HIGH SCHOOL": ("뷰포드 고등학교", "Buford", "뷰포드", "Gwinnett"),
    "BUFORD MIDDLE SCHOOL": ("뷰포드 중학교", "Buford", "뷰포드", "Gwinnett"),
    "BUFORD ACADEMY": ("뷰포드 아카데미 (초등)", "Buford", "뷰포드", "Gwinnett"),
}

def translate_school_ko(en_upper):
    if en_upper in SCHOOL_DICT:
        return SCHOOL_DICT[en_upper][0]
    ko = en_upper.title()
    replacements = [
        ("Elementary School", "초등학교"),
        ("Middle School", "중학교"),
        ("High School", "고등학교"),
        ("Academy", "아카데미"),
        ("North ", "노스 "),
        ("South ", "사우스 "),
        ("East ", "이스트 "),
        ("West ", "웨스트 "),
        ("Central ", "센트럴 "),
        ("Creek", "크릭"),
        ("Ridge", "릿지"),
        ("Lake", "레이크"),
        ("River", "리버"),
        ("Park", "파크"),
        ("Hill", "힐"),
        ("View", "뷰"),
    ]
    for old, new in replacements:
        ko = ko.replace(old, new)
    return ko
def build_schools():
    fesr_path = find_file("School_FESR")
    grad_path = find_file("Graduation_Rate")
    enroll_path = find_file("Enrollment_by_Subgroup")

    if not fesr_path:
        print("⚠️ School_FESR 엑셀 파일을 찾지 못했습니다.")
        return []

    df_fesr = pd.read_excel(fesr_path)
    df_fesr.columns = [str(c).strip() for c in df_fesr.columns]

    grad_map = {}
    if grad_path:
        df_g = pd.read_csv(grad_path, dtype=str)
        s_c = next((c for c in df_g.columns if "SCHOOL" in c.upper() or "INSTN_NAME" in c.upper()), None)
        v_c = next((c for c in df_g.columns if "RATE" in c.upper() or "PERCENT" in c.upper() or "VALUE" in c.upper()), None)
        sub_c = next((c for c in df_g.columns if "SUBGROUP" in c.upper() or "LABEL" in c.upper()), None)
        if s_c and v_c:
            if sub_c:
                df_g = df_g[df_g[sub_c].str.upper().str.contains("ALL", na=False)]
            for _, r in df_g.iterrows():
                val = clean_num(r.get(v_c))
                if val:
                    grad_map[str(r[s_c]).strip().upper()] = val

    asian_map = {}
    if enroll_path:
        df_e = pd.read_csv(enroll_path, dtype=str)
        s_c = next((c for c in df_e.columns if "SCHOOL" in c.upper() or "INSTN_NAME" in c.upper()), None)
        a_c = next((c for c in df_e.columns if "ASIAN" in c.upper()), None)
        if s_c and a_c:
            for _, r in df_e.iterrows():
                val = clean_num(r.get(a_c))
                if val is not None:
                    asian_map[str(r[s_c]).strip().upper()] = val

    results = []
    for _, row in df_fesr.iterrows():
        dist_raw = str(row.get("SystemName", "")).strip().upper()
        if not any(d in dist_raw for d in TARGET_DISTRICTS):
            continue
        sch_name = str(row.get("SchName", "")).strip()
        sch_upper = sch_name.upper()
        if not sch_name or sch_upper in ["ALL SCHOOLS", "NAN"]:
            continue

        ccrpi = clean_num(row.get("Sch_SingleScore_25")) or clean_num(row.get("SS_Avg"))
        if ccrpi is None:
            continue

        fesr_star = clean_num(row.get("FESR"))

        if sch_upper in SCHOOL_DICT:
            ko_name, city_en, city_ko, county = SCHOOL_DICT[sch_upper]
        else:
            ko_name = translate_school_ko(sch_upper)
            if "FULTON" in dist_raw:
                city_en, city_ko, county = ("Alpharetta", "알파레타", "Fulton") if "ALPHARETTA" in sch_upper or "MILTON" in sch_upper else ("Johns Creek", "존스크릭", "Fulton")
            elif "FORSYTH" in dist_raw:
                city_en, city_ko, county = ("Suwanee", "스와니", "Forsyth") if "LAMBERT" in sch_upper or "RIVERWATCH" in sch_upper else ("Cumming", "커밍", "Forsyth")
            elif "BUFORD" in dist_raw:
                city_en, city_ko, county = "Buford", "뷰포드", "Gwinnett"
            else:
                if "SUWANEE" in sch_upper or "NORTH GWINNETT" in sch_upper or "PEACHTREE RIDGE" in sch_upper or "COLLINS HILL" in sch_upper:
                    city_en, city_ko, county = "Suwanee", "스와니", "Gwinnett"
                elif "SUGAR HILL" in sch_upper or "LANIER" in sch_upper or "SYCAMORE" in sch_upper:
                    city_en, city_ko, county = "Sugar Hill", "슈가힐", "Gwinnett"
                elif "MILL CREEK" in sch_upper or "BRASELTON" in sch_upper or "OSBORNE" in sch_upper or "SECKINGER" in sch_upper:
                    city_en, city_ko, county = "Braselton", "브래즐턴", "Gwinnett"
                elif "BUFORD" in sch_upper:
                    city_en, city_ko, county = "Buford", "뷰포드", "Gwinnett"
                else:
                    city_en, city_ko, county = "Duluth", "둘루스", "Gwinnett"

        grad = grad_map.get(sch_upper)
        asian = asian_map.get(sch_upper)

        grade_ko = f"CCRPI {ccrpi}점"
        grade_en = f"CCRPI {ccrpi}"

        grad_str_ko = f"4년 졸업률 {grad}%" if grad else (f"재정효율 별 {fesr_star}개" if fesr_star else "공립 정규 교육과정")
        grad_str_en = f"{grad}% 4-Yr Grad" if grad else (f"FESR {fesr_star}-Star" if fesr_star else "Public K-12 Curriculum")
        asian_str_ko = f"아시안 학생 {asian}%" if asian is not None else f"{county} 카운티 공립"
        asian_str_en = f"{asian}% Asian Students" if asian is not None else f"{county} County Public"

        dist_ko = dist_raw.replace("COUNTY", "카운티").replace("CITY", "시립").replace("GWINNETT", "귀넷").replace("FULTON", "풀턴").replace("FORSYTH", "포사이스").replace("BUFORD", "뷰포드")

        results.append({
            "id": f"sch-{re.sub(r'[^a-z0-9]', '', sch_name.lower())[:22]}",
            "category": "school",
            "category_label": "학교·학군",
            "city": city_en,
            "city_ko": city_ko,
            "county": county,
            "en_name": sch_name.title(),
            "ko_name": ko_name,
            "address": f"{sch_name.title()}, {city_en}, GA",
            "score_or_grade": grade_ko,
            "score_or_grade_en": grade_en,
            "status_color": "blue",
            "updated_date": "2026-12-23",
            "raw_details": f"District: {dist_raw.title()}, FY25 CCRPI Score: {ccrpi}, Grad Rate: {grad}, Asian: {asian}%.",
            "school_metrics": {
                "cluster": f"{dist_ko} 공립학군 ({city_ko})",
                "academics": f"FY25 종합성취도 CCRPI {ccrpi}점",
                "college_prep": grad_str_ko,
                "demographics": asian_str_ko
            },
            "school_metrics_en": {
                "cluster": f"{dist_raw.title()} District ({city_en})",
                "academics": f"FY25 CCRPI Score: {ccrpi}",
                "college_prep": grad_str_en,
                "demographics": asian_str_en
            },
            "ai_summary": {
                "one_line": f"{dist_ko} 소속 공립학교로 조지아 교육청 FY25 종합평가 {ccrpi}점을 기록했습니다.",
                "detailed_report": f"• 소속 교육청: {dist_ko} ({dist_raw.title()})\n• FY25 주정부 종합점수(CCRPI): {ccrpi}점\n• 주요 지표: {grad_str_ko} · {asian_str_ko}",
                "tip": "정확한 배정 학군(Attendance Zone)은 이사 전 카운티 교육청 공식 사이트의 주소 조회(School Locator)로 확인하세요."
            },
            "ai_summary_en": {
                "one_line": f"Public school in {dist_raw.title()} with an FY25 state CCRPI score of {ccrpi}.",
                "detailed_report": f"• School District: {dist_raw.title()}\n• FY25 State CCRPI Score: {ccrpi}\n• Key Metrics: {grad_str_en} · {asian_str_en}",
                "tip": "Always verify exact street-level attendance zones using the county district's official school locator."
            }
        })

    results.sort(key=lambda x: float(x["score_or_grade_en"].replace("CCRPI ", "")), reverse=True)
    with open(os.path.join(DATA_DIR, "schools.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"✅ 학교 데이터 생성 완료: {len(results)}곳 -> data/schools.json")
    return results

def append_clinics(existing_hospitals):
    path = find_file("clinics_list")
    if not path:
        print("⚠️ clinics_list.csv 파일을 찾지 못했습니다.")
        return existing_hospitals

    df = pd.read_csv(path, dtype=str)
    combined = list(existing_hospitals)

    for _, row in df.iterrows():
        en_name = str(row["en_name"]).strip()
        ko_name = str(row["ko_name"]).strip()
        spec_ko = str(row["specialty_ko"]).strip()
        spec_en = str(row["specialty_en"]).strip()
        city = str(row["city"]).strip()
        city_ko = str(row["city_ko"]).strip()
        county = str(row["county"]).strip()
        address = str(row["address"]).strip()
        phone = str(row.get("phone", "")).strip()

        combined.append({
            "id": f"clinic-{city.lower().replace(' ', '')}-{re.sub(r'[^a-z0-9]', '', en_name.lower())[:18]}",
            "category": "hospital",
            "category_label": "병원·의료",
            "city": city,
            "city_ko": city_ko,
            "county": county,
            "en_name": en_name,
            "ko_name": ko_name,
            "address": address,
            "score_or_grade": "한인전문의 / 한국어",
            "score_or_grade_en": "Korean MD / Bilingual",
            "status_color": "purple",
            "updated_date": "2026-12-24",
            "raw_details": f"{spec_en}, Korean-speaking clinic in {city}, {county} County. Phone: {phone}",
            "hospital_metrics": {
                "emergency": f"예약·외래 진료 ({phone})",
                "specialties": f"{spec_ko}",
                "korean_support": "한국어 원장 직접 진료 · 한국어 데스크",
                "rating_insurance": f"{city_ko} 생활권 · 주요 사보험(PPO) 문의"
            },
            "hospital_metrics_en": {
                "emergency": f"Outpatient / Appt ({phone})",
                "specialties": f"{spec_en}",
                "korean_support": "Bilingual Korean-Speaking Doctor & Staff",
                "rating_insurance": f"{city} Area · Major PPO Plans Accepted"
            },
            "ai_summary": {
                "one_line": f"{city_ko} 지역에서 한국어로 편안하게 진료받을 수 있는 {spec_ko} 전문 클리닉입니다.",
                "detailed_report": f"• 진료 과목: {spec_ko} ({spec_en})\n• 연락처: {phone}\n• 위치: {address}\n• 언어 지원: 한국어 접수 및 의사 직접 한국어 상담 가능",
                "tip": "초진 방문 시 보유하신 미국 건강보험 카드(Insurance Card)와 신분증을 지참하시고 전화로 보험 적용 여부를 미리 확인하세요."
            },
            "ai_summary_en": {
                "one_line": f"Bilingual {spec_en} clinic serving the Korean-American community in {city}.",
                "detailed_report": f"• Specialty: {spec_en}\n• Phone: {phone}\n• Address: {address}\n• Language: Full Korean and English medical consultation available",
                "tip": "Call ahead with your insurance card details to verify in-network coverage before your first visit."
            }
        })

    with open(os.path.join(DATA_DIR, "hospitals.json"), "w", encoding="utf-8") as f:
        json.dump(combined, f, ensure_ascii=False, indent=2)
    print(f"✅ 병원·클리닉 통합 완료: 총 {len(combined)}곳 (종합병원 6곳 + 한인 클리닉 {len(df)}곳) -> data/hospitals.json")
    return combined

def merge_all():
    all_items = []
    for file_path in sorted(glob.glob(os.path.join(DATA_DIR, "*.json"))):
        with open(file_path, "r", encoding="utf-8") as f:
            all_items.extend(json.load(f))
    with open("sample_data.json", "w", encoding="utf-8") as f:
        json.dump(all_items, f, ensure_ascii=False, indent=2)
    print(f"\n🎉 최종 통합 완료! 총 {len(all_items)}개의 데이터가 sample_data.json에 저장되었습니다.")

if __name__ == "__main__":
    hosps = build_hospitals()
    append_clinics(hosps)
    build_schools()
    merge_all()

