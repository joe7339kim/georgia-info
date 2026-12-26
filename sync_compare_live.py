import csv
import json
import os
import re
import subprocess
from sync_all_restaurants import extract_num, MASTER_CSV, OUT_REST_JSON

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LIVE_JSON_SAVE = os.path.join(BASE_DIR, "data", "live_restaurants.json")
LIVE_CSV_SAVE = os.path.join(BASE_DIR, "raw_data", "live_master_restaurants.csv")

def norm_en(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())

def download_live_files():
    print("📡 원격 저장소(origin/main)에서 라이브 원본 파일 추출 중...")
    subprocess.run(["git", "fetch", "origin", "main"], check=True)

    live_json_text = subprocess.check_output(
        ["git", "show", "origin/main:data/restaurants.json"], encoding="utf-8"
    )
    with open(LIVE_JSON_SAVE, "w", encoding="utf-8") as f:
        f.write(live_json_text)

    live_csv_text = subprocess.check_output(
        ["git", "show", "origin/main:raw_data/master_restaurants.csv"], encoding="utf-8-sig"
    )
    with open(LIVE_CSV_SAVE, "w", encoding="utf-8-sig", newline="") as f:
        f.write(live_csv_text)

    print(f"💾 라이브 JSON 저장 완료: {LIVE_JSON_SAVE}")
    print(f"💾 라이브 CSV  저장 완료: {LIVE_CSV_SAVE}\n")

def main():
    download_live_files()

    with open(LIVE_JSON_SAVE, "r", encoding="utf-8") as f:
        live_json = json.load(f)
    with open(LIVE_CSV_SAVE, "r", encoding="utf-8-sig") as f:
        live_csv = list(csv.DictReader(f))

    with open(OUT_REST_JSON, "r", encoding="utf-8") as f:
        local_json = json.load(f)
    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        csv_fieldnames = [fn for fn in reader.fieldnames if fn]
        local_csv = list(reader)

    live_scored_cnt = sum(1 for x in live_json if "/" in str(x.get("score_or_grade", "")))
    local_scored_cnt = sum(1 for x in local_json if "/" in str(x.get("score_or_grade", "")))
    print(f"📊 비교 현황:")
    print(f"   • 라이브 원본: CSV {len(live_csv)}행 / JSON {len(live_json)}건 / 점수 공개 {live_scored_cnt}곳")
    print(f"   • 현재 로컬:   CSV {len(local_csv)}행 / JSON {len(local_json)}건 / 점수 공개 {local_scored_cnt}곳\n")

    live_by_ko_num = {}
    live_by_en5_num = {}
    live_csv_kw_map = {}

    for r in live_csv:
        num = extract_num(r.get("address", ""))
        ko = r.get("ko_name", "").strip()
        en5 = norm_en(r.get("en_name", ""))[:5]
        if ko and num:
            live_csv_kw_map[(ko, num)] = r
        if en5 and num:
            live_csv_kw_map[(en5, num)] = r

    for item in live_json:
        if "/" in str(item.get("score_or_grade", "")):
            num = extract_num(item.get("address", ""))
            ko = item.get("ko_name", "").strip()
            en5 = norm_en(item.get("en_name", ""))[:5]
            if ko and num:
                live_by_ko_num[(ko, num)] = item
            if en5 and num:
                live_by_en5_num[(en5, num)] = item

    restored = 0
    for item in local_json:
        if "/" in str(item.get("score_or_grade", "")):
            continue
        num = extract_num(item.get("address", ""))
        ko = item.get("ko_name", "").strip()
        en5 = norm_en(item.get("en_name", ""))[:5]

        matched = live_by_ko_num.get((ko, num)) or live_by_en5_num.get((en5, num))
        if matched:
            for k in (
                "score_or_grade", "score_or_grade_en", "status_color",
                "updated_date", "raw_details", "dining_metrics", "dining_metrics_en"
            ):
                if k in matched:
                    item[k] = matched[k]

            sc_str = item["score_or_grade"]
            dt = item["updated_date"]
            spec = matched.get("dining_metrics", {}).get("history", "").split("·")[0].strip() or "한식 · 외식"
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
            restored += 1
            print(f"✅ 누락 점수 복원: {ko} ({item['en_name']}) -> {sc_str} [{dt}]")

    csv_synced = 0
    for r in local_csv:
        r.pop(None, None)
        num = extract_num(r.get("address", ""))
        ko = r.get("ko_name", "").strip()
        en5 = norm_en(r.get("en_name", ""))[:5]
        l_row = live_csv_kw_map.get((ko, num)) or live_csv_kw_map.get((en5, num))
        if l_row:
            if l_row.get("search_keyword") and r.get("search_keyword") != l_row.get("search_keyword"):
                r["search_keyword"] = l_row["search_keyword"]
                csv_synced += 1

    with open(OUT_REST_JSON, "w", encoding="utf-8") as f:
        json.dump(local_json, f, ensure_ascii=False, indent=2)

    with open(MASTER_CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=csv_fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(local_csv)

    final_scored = sum(1 for x in local_json if "/" in str(x.get("score_or_grade", "")))
    print(f"\n🎉 비교·복원 완료! (추가 복원: {restored}곳 / CSV 키워드 동기화: {csv_synced}건)")
    print(f"📌 최종 로컬 상태: 전체 식당 {len(local_json)}곳 / 공식 위생점수 확보 {final_scored}곳")

if __name__ == "__main__":
    main()
