import csv
import json
import os
import re
from difflib import SequenceMatcher
from sync_all_restaurants import (
    load_or_sync_restaurants,
    extract_num,
    MASTER_CSV,
    OUT_REST_JSON,
)

def norm_ko(s):
    return re.sub(r"\(.*?\)", "", str(s))
    
def clean_ko(s):
    return re.sub(r"[^가-힣a-z0-9]", "", re.sub(r"\(.*?\)", "", str(s)).lower())

def clean_en(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())

def main():
    # 1. 기존 140곳 점수 백업
    with open(OUT_REST_JSON, "r", encoding="utf-8") as f:
        old_json = json.load(f)

    score_map = {}
    for item in old_json:
        if "/" in str(item.get("score_or_grade", "")):
            num = extract_num(item.get("address", ""))
            kw = item.get("search_keyword", "").strip().lower()
            if num and kw:
                score_map[(num, kw)] = item

    # 2. CSV 로드 후 앞쪽 기존 행(0..400)과 뒤쪽 신규 55행(401..455) 비교
    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fieldnames = [fn for fn in reader.fieldnames if fn]
        rows = list(reader)

    old_rows = rows[:401]
    new_rows = rows[401:]
    kept_new = []
    merged_cnt = 0

    for nr in new_rows:
        n_num = extract_num(nr.get("address", ""))
        n_ko = clean_ko(nr.get("ko_name", ""))
        n_en = clean_en(nr.get("en_name", ""))

        matched_old = None
        for orow in old_rows:
            o_num = extract_num(orow.get("address", ""))
            if not n_num or n_num != o_num:
                continue
            o_ko = clean_ko(orow.get("ko_name", ""))
            o_en = clean_en(orow.get("en_name", ""))

            ko_sim = SequenceMatcher(None, n_ko, o_ko).ratio() if (n_ko and o_ko) else 0
            en_sim = SequenceMatcher(None, n_en, o_en).ratio() if (n_en and o_en) else 0

            if ko_sim >= 0.65 or en_sim >= 0.70 or (n_ko and n_ko in o_ko) or (o_ko and o_ko in n_ko):
                matched_old = orow
                break

        if matched_old is not None:
            old_ko_disp = matched_old["ko_name"]
            old_en_disp = matched_old["en_name"]
            # search_keyword는 보존, ko_name / en_name / 빈 phone만 Yelp 최신값으로 업데이트
            matched_old["ko_name"] = nr["ko_name"].strip()
            matched_old["en_name"] = nr["en_name"].strip()
            if nr.get("phone", "").strip() and not matched_old.get("phone", "").strip():
                matched_old["phone"] = nr["phone"].strip()
            merged_cnt += 1
            print(
                f"🔄 중복 병합 (키워드 '{matched_old.get('search_keyword')}' 보존): "
                f"'{old_ko_disp}/{old_en_disp}' -> '{matched_old['ko_name']}/{matched_old['en_name']}'"
            )
        else:
            kept_new.append(nr)

    final_rows = old_rows + kept_new
    with open(MASTER_CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(final_rows)

    # 3. JSON 재생성 및 140곳 위생점수 복원
    restaurants = load_or_sync_restaurants()
    for item in restaurants:
        num = extract_num(item.get("address", ""))
        kw = item.get("search_keyword", "").strip().lower()
        if (num, kw) in score_map:
            src = score_map[(num, kw)]
            for k in (
                "score_or_grade", "score_or_grade_en", "status_color",
                "updated_date", "raw_details", "dining_metrics", "dining_metrics_en"
            ):
                if k in src:
                    item[k] = src[k]

            sc_str = item["score_or_grade"]
            dt = item["updated_date"]
            spec = src.get("dining_metrics", {}).get("history", "").split("·")[0].strip() or "한식 · 외식"
            phone_line = f"• 전화번호: {item['phone']}\n" if item.get("phone") else ""
            item["ai_summary"]["detailed_report"] = (
                f"• 최신 검사 점수: {sc_str}\n"
                f"• 검사 일자: {dt}\n"
                f"• 업종: {spec}\n"
                f"{phone_line}"
                f"• 등록 주소: {item['address']}"
            )
            item["ai_summary_en"]["detailed_report"] = (
                f"• Latest Score: {sc_str}\n"
                f"• Inspection Date: {dt}\n"
                f"• Category: {spec}\n"
                f"• Address: {item['address']}"
            )

    with open(OUT_REST_JSON, "w", encoding="utf-8") as f:
        json.dump(restaurants, f, ensure_ascii=False, indent=2)

    scored = sum(1 for x in restaurants if "/" in str(x.get("score_or_grade", "")))
    print(f"\n✅ 중복 {merged_cnt}건 병합 완료! -> 최종 식당: {len(restaurants)}곳 / 공식 위생점수 확보: {scored}곳")

if __name__ == "__main__":
    main()
