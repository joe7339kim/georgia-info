import csv
import json
import os
import re
import shutil
from datetime import datetime
from sync_all_restaurants import (
    load_or_sync_restaurants,
    extract_num,
    MASTER_CSV,
    OUT_REST_JSON,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CURATED_CSV = os.path.join(BASE_DIR, "raw_data", "yelp_curated_52.csv")

def norm_en(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())

def main():
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    shutil.copy2(MASTER_CSV, f"{MASTER_CSV}.bak_yelp_{ts}")

    # 1. 기존 JSON 위생점수(140곳) 보존 맵 (번지수+영문앞4자 및 번지수+전화뒤7자리 이중 키)
    with open(OUT_REST_JSON, "r", encoding="utf-8") as f:
        old_json = json.load(f)

    score_by_num_en4 = {}
    score_by_num_p7 = {}
    for item in old_json:
        if "/" in str(item.get("score_or_grade", "")):
            num = extract_num(item.get("address", ""))
            en4 = norm_en(item.get("en_name", ""))[:4]
            p7 = re.sub(r"\D", "", str(item.get("phone", "")))[-7:]
            if num and en4:
                score_by_num_en4[(num, en4)] = item
            if num and len(p7) == 7:
                score_by_num_p7[(num, p7)] = item

    # 2. 마스터 CSV 로드 및 기존 행 참조 맵 구축
    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fieldnames = [fn for fn in reader.fieldnames if fn]
        rows = list(reader)

    row_by_num_en4 = {}
    row_by_num_p7 = {}
    for r in rows:
        r.pop(None, None)
        num = extract_num(r.get("address", ""))
        en4 = norm_en(r.get("en_name", ""))[:4]
        p7 = re.sub(r"\D", "", str(r.get("phone", "")))[-7:]
        if num and en4:
            row_by_num_en4[(num, en4)] = r
        if num and len(p7) == 7:
            row_by_num_p7[(num, p7)] = r

    # 3. 검수된 Yelp CSV 읽어서 기존 매칭 행은 상호명/전화번호 최신화, 신규 행은 추가
    with open(CURATED_CSV, "r", encoding="utf-8-sig") as f:
        cand_rows = list(csv.DictReader(f))

    added = 0
    updated = 0
    for c in cand_rows:
        num = extract_num(c.get("address", ""))
        en4 = norm_en(c.get("en_name", ""))[:4]
        p7 = re.sub(r"\D", "", str(c.get("phone", "")))[-7:]

        matched_row = None
        if num and en4 and (num, en4) in row_by_num_en4:
            matched_row = row_by_num_en4[(num, en4)]
        elif num and len(p7) == 7 and (num, p7) in row_by_num_p7:
            matched_row = row_by_num_p7[(num, p7)]

        if matched_row is not None:
            # search_keyword는 절대 변경하지 않고 보존!
            old_ko = matched_row.get("ko_name", "")
            old_en = matched_row.get("en_name", "")
            matched_row["ko_name"] = c["ko_name"].strip()
            matched_row["en_name"] = c["en_name"].strip()
            if c.get("phone", "").strip() and not matched_row.get("phone", "").strip():
                matched_row["phone"] = c["phone"].strip()
            updated += 1
            print(
                f"✨ 기존 업소 최신화 (키워드 '{matched_row.get('search_keyword')}' 보존): "
                f"'{old_ko}/{old_en}' -> '{matched_row['ko_name']}/{matched_row['en_name']}'"
            )
            continue

        # 신규 업소 추가
        new_row = {fn: "" for fn in fieldnames}
        new_row.update({k: v.strip() for k, v in c.items() if k in fieldnames})
        rows.append(new_row)
        if num and en4:
            row_by_num_en4[(num, en4)] = new_row
        if num and len(p7) == 7:
            row_by_num_p7[(num, p7)] = new_row
        added += 1

    with open(MASTER_CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

    # 4. JSON 1:1 동기화 및 기존 140곳 위생점수 100% 복원
    restaurants = load_or_sync_restaurants()
    for item in restaurants:
        if "/" not in str(item.get("score_or_grade", "")):
            num = extract_num(item.get("address", ""))
            en4 = norm_en(item.get("en_name", ""))[:4]
            p7 = re.sub(r"\D", "", str(item.get("phone", "")))[-7:]
            matched = score_by_num_en4.get((num, en4)) or (
                score_by_num_p7.get((num, p7)) if len(p7) == 7 else None
            )
            if matched:
                for k in (
                    "score_or_grade",
                    "score_or_grade_en",
                    "status_color",
                    "updated_date",
                    "raw_details",
                    "dining_metrics",
                    "dining_metrics_en",
                ):
                    if k in matched:
                        item[k] = matched[k]

                sc_str = item["score_or_grade"]
                dt = item["updated_date"]
                spec = (
                    matched.get("dining_metrics", {}).get("history", "").split("·")[0].strip()
                    or "한식 · 외식"
                )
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
    print(
        f"\n🎉 Yelp 병합 완료! (신규 추가: {added}곳 / 기존 상호 최신화: {updated}곳)"
    )
    print(f"📌 최종 상태: 전체 식당 {len(restaurants)}곳 / 공식 위생점수 확보 {scored}곳")

if __name__ == "__main__":
    main()
