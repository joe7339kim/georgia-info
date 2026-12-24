import csv
import json
import os
import re
import shutil
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(BASE_DIR, "raw_data", "korean_reference.csv")
JSON_PATH = os.path.join(BASE_DIR, "sample_data.json")
BACKUP_DIR = os.path.join(BASE_DIR, "backup")

CITY_KO_MAP = {
    "Duluth": ("둘루스", "Gwinnett"),
    "Suwanee": ("스와니", "Gwinnett"),
    "Johns Creek": ("존스크릭", "Fulton"),
    "Buford": ("뷰포드", "Gwinnett"),
    "Lawrenceville": ("로렌스빌", "Gwinnett"),
    "Norcross": ("노크로스", "Gwinnett"),
    "Doraville": ("도라빌", "DeKalb"),
    "Chamblee": ("챔블리", "DeKalb"),
    "Alpharetta": ("알파레타", "Fulton"),
    "Cumming": ("커밍", "Forsyth"),
    "Sugar Hill": ("슈가힐", "Gwinnett"),
    "Braselton": ("브래즐턴", "Gwinnett"),
    "Dunwoody": ("던우디", "DeKalb"),
    "Lilburn": ("릴번", "Gwinnett"),
    "Snellville": ("스넬빌", "Gwinnett"),
    "Atlanta": ("애틀랜타", "Fulton"),
    "Marietta": ("마리에타", "Cobb"),
    "Roswell": ("로즈웰", "Fulton"),
    "Decatur": ("디케이터", "DeKalb"),
}

def backup_files():
    os.makedirs(BACKUP_DIR, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    if os.path.exists(CSV_PATH):
        shutil.copy2(CSV_PATH, os.path.join(BACKUP_DIR, f"korean_reference_{ts}.csv"))
    if os.path.exists(JSON_PATH):
        shutil.copy2(JSON_PATH, os.path.join(BACKUP_DIR, f"sample_data_{ts}.json"))
    print(f"📦 자동 백업 완료 (backup/*_{ts})")

def load_csv():
    with open(CSV_PATH, "r", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

def save_csv(rows):
    fieldnames = ["category", "ko_name", "search_keyword", "city", "county", "address", "specialty"]
    with open(CSV_PATH, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

def load_json():
    with open(JSON_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

def save_json(data):
    with open(JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def make_slug(text):
    return re.sub(r"[^a-z0-9]", "", text.lower()) or "item"

def add_new_place():
    print("\n--- [1. 신규 업소·병원 등록] ---")
    cat = input("카테고리 (1: 식당 restaurant / 2: 병원 hospital): ").strip()
    category = "hospital" if cat == "2" else "restaurant"
    ko_name = input("한글 상호명 (예: 원도 순두부): ").strip()
    en_name = input("영문 상호명 (예: Won Do Tofu): ").strip() or ko_name
    city = input("영문 도시명 (예: Duluth, Suwanee, Johns Creek): ").strip().title()
    city_ko, default_county = CITY_KO_MAP.get(city, (city, "Gwinnett"))
    county = input(f"카운티 (엔터 시 기본값 '{default_county}'): ").strip().title() or default_county
    address = input("전체 주소 (예: 3040 Steve Reynolds Blvd Duluth GA 30096): ").strip()
    specialty = input("세부 업종/진료과 (예: 한식 · 고기구이 / 내과 · 가정의학): ").strip() or (
        "한식 · 음식점" if category == "restaurant" else "한인 클리닉"
    )

    backup_files()

    rows = load_csv()
    rows.append({
        "category": category,
        "ko_name": ko_name,
        "search_keyword": en_name,
        "city": city,
        "county": county,
        "address": address,
        "specialty": specialty,
    })
    save_csv(rows)

    data = load_json()
    today_str = datetime.now().strftime("%B %d, %Y")
    prefix = "rest" if category == "restaurant" else "hosp"
    new_id = f"{prefix}-{make_slug(city)}-{make_slug(en_name)}"

    if category == "restaurant":
        new_item = {
            "id": new_id,
            "category": "restaurant",
            "category_label": "식당 위생",
            "city": city,
            "city_ko": city_ko,
            "county": county,
            "en_name": en_name,
            "ko_name": ko_name,
            "address": address,
            "score_or_grade": "DPH 조회",
            "score_or_grade_en": "Check DPH",
            "status_color": "gray",
            "updated_date": today_str,
            "dining_metrics": {
                "history": "신규 등록 · 위생점수 연동 대기",
                "deduction": "보건국 공식 리포트 기준",
                "cos": "주간 자동 업데이트 연동",
                "repeat": "제보 반영 완료",
            },
            "dining_metrics_en": {
                "history": "Newly added · Pending DPH sync",
                "deduction": "Per official health report",
                "cos": "Weekly auto-sync enabled",
                "repeat": "User report verified",
            },
            "ai_summary": {
                "one_line": f"{city_ko}({county}) 소재 한인 업소입니다. 하단 보건국 조회 버튼으로 최신 위생점수를 확인하세요.",
                "detailed_report": f"• 업소명: {ko_name} ({en_name})\n• 분류: {specialty}\n• 등록 주소: {address}",
                "tip": "주간 자동 업데이트 시 조지아 보건부 최신 위생점수가 자동으로 연동됩니다.",
            },
            "ai_summary_en": {
                "one_line": f"Korean dining venue in {city} ({county} County). Click Health Report below for inspection records.",
                "detailed_report": f"• Name: {en_name} ({ko_name})\n• Category: {specialty}\n• Address: {address}",
                "tip": "Official inspection scores sync automatically during weekly updates.",
            },
        }
    else:
        new_item = {
            "id": new_id,
            "category": "hospital",
            "category_label": "병원·의료",
            "city": city,
            "city_ko": city_ko,
            "county": county,
            "en_name": en_name,
            "ko_name": ko_name,
            "address": address,
            "score_or_grade": specialty,
            "score_or_grade_en": specialty,
            "status_color": "purple",
            "updated_date": today_str,
            "hospital_metrics": {
                "emergency": specialty,
                "specialties": specialty,
                "korean_support": "한인 의료진 · 한국어 상담",
                "rating_insurance": "방문 전 보험 적용 여부 문의 권장",
            },
            "hospital_metrics_en": {
                "emergency": specialty,
                "specialties": specialty,
                "korean_support": "Korean-speaking staff available",
                "rating_insurance": "Call ahead to verify insurance",
            },
            "ai_summary": {
                "one_line": f"{city_ko}({county}) 소재 {specialty} 전문 한인 의료기관입니다.",
                "detailed_report": f"• 의료기관명: {ko_name} ({en_name})\n• 진료과목: {specialty}\n• 위치: {address}",
                "tip": "초진 예약 시 가입하신 보험(PPO/HMO) 적용 여부를 미리 확인하시기 바랍니다.",
            },
            "ai_summary_en": {
                "one_line": f"Korean medical clinic specializing in {specialty} in {city} ({county}).",
                "detailed_report": f"• Clinic: {en_name} ({ko_name})\n• Specialty: {specialty}\n• Address: {address}",
                "tip": "Please call ahead to confirm insurance coverage before your visit.",
            },
        }

    data.insert(0, new_item)
    save_json(data)
    print(f"\n✅ 신규 등록 완료: {ko_name} ({en_name}) -> CSV 및 sample_data.json 반영됨!")
def search_and_modify(mode="edit"):
    title = "2. 기존 업소 정보 수정" if mode == "edit" else "3. 폐업·영업종료 업소 삭제"
    print(f"\n--- [{title}] ---")
    keyword = input("검색할 업소명 (한글 또는 영문 일부): ").strip().lower()
    if not keyword:
        return

    data = load_json()
    matches = [
        (idx, item)
        for idx, item in enumerate(data)
        if keyword in str(item.get("ko_name", "")).lower()
        or keyword in str(item.get("en_name", "")).lower()
    ]

    if not matches:
        print("❌ 일치하는 업소를 찾지 못했습니다.")
        return

    for i, (_, item) in enumerate(matches, 1):
        print(f"  [{i}] {item.get('ko_name')} ({item.get('en_name')}) | {item.get('city')} | {item.get('address')}")

    sel = input("\n처리할 번호 선택 (취소: 엔터): ").strip()
    if not sel.isdigit() or not (1 <= int(sel) <= len(matches)):
        return

    target_idx, target = matches[int(sel) - 1]
    old_ko = target.get("ko_name", "")
    old_en = target.get("en_name", "")

    backup_files()
    rows = load_csv()

    if mode == "delete":
        data.pop(target_idx)
        save_json(data)
        new_rows = [
            r for r in rows
            if r.get("ko_name") != old_ko and r.get("search_keyword") != old_en
        ]
        save_csv(new_rows)
        print(f"\n🗑️ 삭제 완료: '{old_ko} ({old_en})' 항목이 CSV와 JSON에서 모두 제거되었습니다.")
    else:
        print("\n변경할 값만 입력하세요 (그대로 두려면 그냥 엔터):")
        new_ko = input(f"한글명 [{old_ko}]: ").strip() or old_ko
        new_en = input(f"영문명 [{old_en}]: ").strip() or old_en
        new_addr = input(f"주소 [{target.get('address')}]: ").strip() or target.get("address")
        new_score = input(f"점수/등급 [{target.get('score_or_grade')}]: ").strip() or target.get("score_or_grade")

        target["ko_name"] = new_ko
        target["en_name"] = new_en
        target["address"] = new_addr
        target["score_or_grade"] = new_score
        target["score_or_grade_en"] = new_score
        target["updated_date"] = datetime.now().strftime("%B %d, %Y")
        data[target_idx] = target
        save_json(data)

        for r in rows:
            if r.get("ko_name") == old_ko or r.get("search_keyword") == old_en:
                r["ko_name"] = new_ko
                r["search_keyword"] = new_en
                r["address"] = new_addr
        save_csv(rows)
        print(f"\n✏️ 수정 완료: '{new_ko} ({new_en})' 정보가 CSV와 JSON에 모두 반영되었습니다.")

def clean_csv_noise():
    print("\n--- [4. korean_reference.csv 파싱 노이즈 일괄 정리] ---")
    backup_files()
    rows = load_csv()
    invalid_exact = {
        "ga", "100세 시대를 함께 열어갑니다", "healing one at a time",
        "다정하고 친숙한 환경으로 아이들을 편안하게~",
        "한인전문물리치료사가 상주하고 있습ㄴ디ㅏ.",
        "매일 신선한 재료 맛깔나는 음식!", "단체 예약 받습니다", "100% real wagyu",
    }
    addr_re = re.compile(r"^\d+\s+[A-Za-z0-9\s\.,#-]+(?:AL|GA|NC|SC|TN|FL|VA|TX|CA|NY)\s+\d{5}$", re.I)

    cleaned = []
    removed = 0
    for r in rows:
        name = r.get("ko_name", "").strip()
        if name.lower() in invalid_exact or addr_re.match(name):
            removed += 1
            print(f"  🗑️ CSV 노이즈 제거: {name}")
            continue
        cleaned.append(r)

    save_csv(cleaned)
    print(f"\n✅ CSV 정리 완료! (제거: {removed}건 / 남은 레퍼런스: {len(cleaned)}건)")

def main():
    while True:
        print("\n==========================================")
        print("  조지아 한인 생활정보 - 제보 반영 도우미")
        print("==========================================")
        print("  1. 신규 업소·병원 등록 (CSV + JSON 동시 추가)")
        print("  2. 기존 업소 정보 수정 (상호·주소·점수)")
        print("  3. 폐업·영업종료 삭제 (CSV + JSON 동시 제거)")
        print("  4. 마스터 CSV 파싱 노이즈 일괄 청소")
        print("  0. 종료")
        choice = input("\n원하는 작업 번호를 입력하세요: ").strip()

        if choice == "1":
            add_new_place()
        elif choice == "2":
            search_and_modify("edit")
        elif choice == "3":
            search_and_modify("delete")
        elif choice == "4":
            clean_csv_noise()
        elif choice == "0":
            print("종료합니다. 변경사항 배포를 위해 git push를 실행해 주세요!")
            break

if __name__ == "__main__":
    main()
