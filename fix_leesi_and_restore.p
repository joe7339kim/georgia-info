import csv
import glob
import json
import shutil
from sync_all_restaurants import load_or_sync_restaurants, extract_num, MASTER_CSV, OUT_REST_JSON

# 1. 직전 백업에서 401곳 CSV 및 140곳 점수 JSON 복원
csv_baks = sorted(glob.glob(f"{MASTER_CSV}.bak_mart11_*")) or sorted(glob.glob(f"{MASTER_CSV}.bak_*"))
json_baks = sorted(glob.glob(f"{OUT_REST_JSON}.bak_mart_*")) or sorted(glob.glob(f"{OUT_REST_JSON}.bak_*"))

shutil.copy2(csv_baks[-1], MASTER_CSV)
print(f"🔄 CSV 백업 복원: {csv_baks[-1]}")

old_scores = {}
if json_baks:
    with open(json_baks[-1], "r", encoding="utf-8") as f:
        for x in json.load(f):
            if "/" in str(x.get("score_or_grade", "")):
                old_scores[(x["ko_name"].strip(), extract_num(x["address"]))] = x
    print(f"🔄 JSON 점수 백업 로드: {json_baks[-1]} ({len(old_scores)}곳)")

# 2. CSV 읽어서 '이씨명가' 필드 밀림 교정 후 저장
with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    fieldnames = [fn for fn in reader.fieldnames if fn]
    rows = list(reader)

for r in rows:
    r.pop(None, None)
    if r.get("ko_name", "").strip() == "이씨명가":
        r["address"] = "1960 Day Dr NW Ste 100, Duluth, GA 30096"
        r["specialty"] = "한식 · 일반"
        r["phone"] = ""
        print("🔧 이씨명가 주소·업종·전화번호 교정 완료")

with open(MASTER_CSV, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)

# 3. JSON 재생성 및 140곳 위생점수 복원
restaurants = load_or_sync_restaurants()
for item in restaurants:
    key = (item["ko_name"].strip(), extract_num(item["address"]))
    if key in old_scores:
        src = old_scores[key]
        for k in (
            "score_or_grade", "score_or_grade_en", "status_color",
            "updated_date", "raw_details", "dining_metrics", "dining_metrics_en"
        ):
            if k in src:
                item[k] = src[k]

with open(OUT_REST_JSON, "w", encoding="utf-8") as f:
    json.dump(restaurants, f, ensure_ascii=False, indent=2)

scored = sum(1 for x in restaurants if "/" in str(x.get("score_or_grade", "")))
print(f"\n✅ 복구 완료! (전체 식당: {len(restaurants)}곳 / 공식 위생점수 확보: {scored}곳)")
