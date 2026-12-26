import csv
import json
import os
import re
import shutil
from datetime import datetime
from sync_all_restaurants import load_or_sync_restaurants, MASTER_CSV, OUT_REST_JSON

RAW_DIR_CSV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "raw_data", "new_candidates_kr_dir.csv")

def infer_specialty(ko, en):
    t = f"{ko} {en}".lower()
    if any(k in t for k in ("bakery", "베이커리", "cafe", "카페")): return "제과 · 베이커리 카페"
    if any(k in t for k in ("sushi", "스시", "횟집", "katsu", "카츠", "umaido", "우마이도")): return "일식 · 스시/돈카츠"
    if any(k in t for k in ("bbq", "고기", "갈비", "곱창", "삼겹", "steak")): return "한식 · 고기구이"
    if any(k in t for k in ("chicken", "치킨", "wing")): return "한식 · 치킨"
    if any(k in t for k in ("짜장", "짬뽕", "왕서방")): return "중식 · 요리"
    if any(k in t for k in ("떡볶이", "topokki", "국시", "냉면", "순대", "분식")): return "한식 · 분식/면요리"
    return "한식 · 일반"

def extract_num(addr):
    m = re.match(r"^\s*(\d+)", str(addr))
    return m.group(1) if m else ""

def norm_en(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())

def main():
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    shutil.copy2(MASTER_CSV, f"{MASTER_CSV}.bak_krdir_{ts}")
    shutil.copy2(OUT_REST_JSON, f"{OUT_REST_JSON}.bak_krdir_{ts}")

    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fieldnames = [fn for fn in reader.fieldnames if fn]
        m_rows = list(reader)

    # 기존 restaurants.json의 위생점수 보존용 맵 (번지수 + 영문앞5자 기준)
    with open(OUT_REST_JSON, "r", encoding="utf-8") as f:
        old_json = json.load(f)
    score_preserve = {}
    for item in old_json:
        num = extract_num(item.get("address", ""))
        en5 = norm_en(item.get("en_name", ""))[:5]
        if num and en5 and "/" in str(item.get("score_or_grade", "")):
            score_preserve[(num, en5)] = item

    # 마스터 CSV 인덱스: (번지수, 영문앞5자) -> row 참조
    existing_map = {}
    for r in m_rows:
        num = extract_num(r.get("address", ""))
        en5 = norm_en(r.get("en_name", ""))[:5]
        if num and en5:
            existing_map[(num, en5)] = r

    with open(RAW_DIR_CSV, "r", encoding="utf-8-sig") as f:
        cand_rows = list(csv.DictReader(f))

    added, enriched = 0, 0
    for c in cand_rows:
        if c.get("source") != "atlantakoreatown":
            continue
        addr = c.get("address", "").strip()
        if any(x in addr.lower() for x in ("doraville", "sandy springs")):
            continue
        ko = c.get("ko_name", "").strip()
        en = c.get("en_name", "").strip()
        phone = c.get("phone", "").strip()
        if ko in ("식당", "한신포차 USA"):
            continue

        num = extract_num(addr)
        if not num:
            continue
        key = (num, norm_en(en)[:5])

        city, county = c["city"].strip(), c["county"].strip()
        if "mcginnis ferry" in addr.lower() or ("peachtree pkwy" in addr.lower() and "3651" in addr):
            city, county = "Johns Creek", "Fulton"
        elif "lawrenceville-suwanee" in addr.lower() and "830" in addr:
            city, county = "Lawrenceville", "Gwinnett"

        # 1) 이미 같은 번지수+상호로 등록된 기존 업소 -> 한인 업소록 기준 한글명/전화/상세주소 보강
        if key in existing_map:
            target = existing_map[key]
            old_ko = target.get("ko_name", "")
            # 영문만 있거나 어색한 한글명인 경우 한인 업소록 한글명으로 교체
            if re.search(r"[가-힣]", ko) and (not re.search(r"[가-힣]", old_ko) or len(ko) >= 2):
                target["ko_name"] = ko
            if phone and not target.get("phone", "").strip():
                target["phone"] = phone
            if ("#" in addr or "ste" in addr.lower() or "suite" in addr.lower()) and "#" not in target.get("address", "") and "ste" not in target.get("address", "").lower():
                target["address"] = addr
            enriched += 1
            print(f"✨ 기존 업소 보강: '{old_ko}' -> '{target['ko_name']}' (전화: {target['phone']})")
            continue

        # 2) 완전 신규 업소 추가
        existing_map[key] = True
        kw = re.sub(r"-(Duluth|Suwanee|Johns Creek|Alpharetta|Buford|Norcross)$", "", en, flags=re.I).strip()
        new_row = {fn: "" for fn in fieldnames}
        new_row.update({
            "ko_name": ko,
            "en_name": en,
            "search_keyword": kw,
            "city": city,
            "county": county,
            "address": addr,
            "phone": phone,
            "specialty": infer_specialty(ko, en),
        })
        m_rows.append(new_row)
        added += 1
        print(f"➕ 신규 추가: {ko} ({en} / {city})")

    with open(MASTER_CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(m_rows)

    # JSON 동기화 시 이름이 바뀐 기존 업소의 위생점수 100% 복원
    restaurants = load_or_sync_restaurants()
    for item in restaurants:
        if "/" not in str(item.get("score_or_grade", "")):
            key = (extract_num(item.get("address", "")), norm_en(item.get("en_name", ""))[:5])
            if key in score_preserve:
                old_scored = score_preserve[key]
                for field in ("score_or_grade", "score_or_grade_en", "status_color", "updated_date", "raw_details", "dining_metrics", "dining_metrics_en"):
                    item[field] = old_scored[field]

    with open(OUT_REST_JSON, "w", encoding="utf-8") as f:
        json.dump(restaurants, f, ensure_ascii=False, indent=2)

    total_scored = sum(1 for r in restaurants if "/" in str(r.get("score_or_grade", "")))
    print(f"\n🎉 완료! 신규 추가 {added}곳 / 기존 업소 보강 {enriched}곳 (전체 식당: {len(restaurants)}곳 / 점수 유지: {total_scored}곳)")

if __name__ == "__main__":
    main()
