import csv
import json
import os
import re

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MASTER_CSV = os.path.join(BASE_DIR, "raw_data", "master_restaurants.csv")
REST_JSON = os.path.join(BASE_DIR, "data", "restaurants.json")

def clean_phone(p):
    digits = re.sub(r"\D", "", str(p))
    return digits[-10:] if len(digits) >= 10 else ""

def extract_num(addr):
    m = re.match(r"^\s*(\d+)", str(addr))
    return m.group(1) if m else ""

def norm_ko(name):
    s = re.sub(r"\([^)]*\)", "", str(name))
    return re.sub(r"[^가-힣a-zA-Z0-9]", "", s).lower()

def main():
    with open(REST_JSON, "r", encoding="utf-8") as f:
        json_items = json.load(f)

    # 점수 공개된 항목을 먼저 처리하여, 중복 제거 시 점수 있는 항목이 살아남도록 정렬
    json_items.sort(key=lambda x: 0 if "/" in str(x.get("score_or_grade", "")) else 1)

    seen_phones = set()
    seen_num_kw = set()
    seen_num_ko = set()
    kept_json = []
    removed_logs = []

    for item in json_items:
        ph = clean_phone(item.get("phone", ""))
        num = extract_num(item.get("address", ""))
        city = item.get("city", "").lower().strip()
        kw = re.sub(r"[^a-z0-9]", "", item.get("search_keyword", "").lower())
        ko_n = norm_ko(item.get("ko_name", ""))

        dup_reason = None
        if ph and ph in seen_phones:
            dup_reason = f"전화번호 중복 ({item.get('phone')})"
        elif num and len(kw) >= 4 and (city, num, kw) in seen_num_kw:
            dup_reason = f"도시+번지+영문명 중복 ({city} {num} / {item.get('search_keyword')})"
        elif num and len(ko_n) >= 2 and (city, num, ko_n) in seen_num_ko:
            dup_reason = f"도시+번지+한글명 중복 ({city} {num} / {item.get('ko_name')})"

        if dup_reason:
            removed_logs.append(f"  - 제거: {item['ko_name']} [{item.get('score_or_grade')}] -> 사유: {dup_reason}")
            continue

        if ph:
            seen_phones.add(ph)
        if num and len(kw) >= 4:
            seen_num_kw.add((city, num, kw))
        if num and len(ko_n) >= 2:
            seen_num_ko.add((city, num, ko_n))
        kept_json.append(item)

    # 원래 순서(도시/ID 기준) 복원 및 ID 재정렬
    kept_json.sort(key=lambda x: x.get("id", ""))
    for idx, item in enumerate(kept_json, 1):
        city_slug = item["city"].lower().replace(" ", "")
        item["id"] = f"dph-rest-{city_slug}-{idx:03d}"

    with open(REST_JSON, "w", encoding="utf-8") as f:
        json.dump(kept_json, f, ensure_ascii=False, indent=2)

    # master_restaurants.csv도 살아남은 JSON 기준으로 1:1 동기화
    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        csv_rows = list(csv.DictReader(f))

    kept_keys = {(x["ko_name"].strip(), x["address"].strip()) for x in kept_json}
    kept_csv = [r for r in csv_rows if (r["ko_name"].strip(), r["address"].strip()) in kept_keys]

    fieldnames = ["ko_name", "en_name", "search_keyword", "city", "county", "address", "specialty", "phone"]
    with open(MASTER_CSV, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(kept_csv)

    scored_cnt = sum(1 for x in kept_json if "/" in str(x.get("score_or_grade", "")))
    print(f"✅ 1단계 교차 중복 제거 완료! (제거: {len(removed_logs)}건)")
    print(f"📊 최종 순수 식당 수: {len(kept_json)}곳 (점수 공개: {scored_cnt}곳) | CSV 행 수: {len(kept_csv)}행")
    for log in removed_logs:
        print(log)

if __name__ == "__main__":
    main()
