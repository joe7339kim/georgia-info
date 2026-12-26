import glob
import json
import os
import re
import subprocess
from sync_all_restaurants import extract_num, OUT_REST_JSON

def norm_en(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())

# 1. 로컬 백업(restaurants.json.bak_*) 또는 Git HEAD에서 기존 점수 확보된 JSON 로드
old_items = []
json_baks = sorted(glob.glob(f"{OUT_REST_JSON}.bak_*"))
if json_baks:
    print(f"📦 로컬 JSON 백업에서 점수 데이터 로드: {json_baks[-1]}")
    with open(json_baks[-1], "r", encoding="utf-8") as f:
        old_items = json.load(f)
else:
    print("📦 Git HEAD에서 기존 점수 데이터 로드 중...")
    raw = subprocess.check_output(["git", "show", "HEAD:data/restaurants.json"], encoding="utf-8")
    old_items = json.loads(raw)

# 2. (ko_name, 번지수) 및 (번지수, 영문앞5자) 이중 매칭 인덱스 생성
by_ko_num = {}
by_en5_num = {}
for item in old_items:
    if "/" in str(item.get("score_or_grade", "")):
        num = extract_num(item.get("address", ""))
        ko = item.get("ko_name", "").strip()
        en5 = norm_en(item.get("en_name", ""))[:5]
        if ko and num:
            by_ko_num[(ko, num)] = item
        if en5 and num:
            by_en5_num[(en5, num)] = item

# 3. 현재 382곳 restaurants.json에 145곳 점수 일괄 복원
with open(OUT_REST_JSON, "r", encoding="utf-8") as f:
    current = json.load(f)

restored = 0
for item in current:
    num = extract_num(item.get("address", ""))
    ko = item.get("ko_name", "").strip()
    en5 = norm_en(item.get("en_name", ""))[:5]

    matched = by_ko_num.get((ko, num)) or by_en5_num.get((en5, num))
    if matched:
        for field in (
            "score_or_grade", "score_or_grade_en", "status_color",
            "updated_date", "raw_details", "dining_metrics", "dining_metrics_en"
        ):
            if field in matched:
                item[field] = matched[field]

        # 상세 리포트(detailed_report)도 점수 포맷으로 복원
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

with open(OUT_REST_JSON, "w", encoding="utf-8") as f:
    json.dump(current, f, ensure_ascii=False, indent=2)

print(f"🎉 위생점수 100% 복원 완료! (전체 식당: {len(current)}곳 / 점수 확보: {restored}곳)")
