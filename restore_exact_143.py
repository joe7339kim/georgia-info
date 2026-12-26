import json
import re
import subprocess
from sync_all_restaurants import extract_num, OUT_REST_JSON

def norm_en(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())

# Git HEAD(오늘 작업 시작 시점 원본 133곳 점수) 로드
raw_git = subprocess.check_output(["git", "show", "HEAD:data/restaurants.json"], encoding="utf-8")
git_items = json.loads(raw_git)

# 번지수 + 영문 앞4자 기준 인덱스
git_by_num_en4 = {}
for g in git_items:
    if "/" in str(g.get("score_or_grade", "")):
        num = extract_num(g.get("address", ""))
        en4 = norm_en(g.get("en_name", ""))[:4]
        if num and en4:
            git_by_num_en4[(num, en4)] = g

with open(OUT_REST_JSON, "r", encoding="utf-8") as f:
    current = json.load(f)

recovered = 0
for item in current:
    if "/" in str(item.get("score_or_grade", "")):
        continue
    num = extract_num(item.get("address", ""))
    en4 = norm_en(item.get("en_name", ""))[:4]
    matched = git_by_num_en4.get((num, en4))
    if matched:
        for k in (
            "score_or_grade", "score_or_grade_en", "status_color",
            "updated_date", "raw_details", "dining_metrics", "dining_metrics_en"
        ):
            if k in matched:
                item[k] = matched[k]
        recovered += 1
        print(f"✅ 추가 복구: {item['ko_name']} ({item['en_name']}) -> {item['score_or_grade']}")

with open(OUT_REST_JSON, "w", encoding="utf-8") as f:
    json.dump(current, f, ensure_ascii=False, indent=2)

total_scored = sum(1 for x in current if "/" in str(x.get("score_or_grade", "")))
print(f"\n🎉 최종 확인 완료! (전체 식당: {len(current)}곳 / 공식 위생점수 확보: {total_scored}곳)")
