import glob
import json
import re
from sync_all_restaurants import extract_num, apply_score_update, OUT_REST_JSON

def norm_en(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())

# 1. 모든 JSON 백업 파일에서 점수가 있는 레코드 전부 수집
by_ko_num = {}
by_en5_num = {}
for bak_path in sorted(glob.glob(f"{OUT_REST_JSON}.bak_*")):
    try:
        with open(bak_path, "r", encoding="utf-8") as f:
            items = json.load(f)
        for item in items:
            if "/" in str(item.get("score_or_grade", "")):
                num = extract_num(item.get("address", ""))
                ko = item.get("ko_name", "").strip()
                en5 = norm_en(item.get("en_name", ""))[:5]
                if ko and num:
                    by_ko_num[(ko, num)] = item
                if en5 and num:
                    by_en5_num[(en5, num)] = item
    except Exception:
        pass

# 2. 오늘 발굴·교체된 11개 공식 점수 명시적 보장
TODAY_11 = {
    ("Mama's Pho", "1950"): (84, "B", "2026-10-16", "MAMAS PHO 1950 Buford Mill Dr Suite B Buford, GA 30519 | 84 B"),
    ("Dai- Saki 스시", "2725"): (94, "A", "2026-10-28", "DAI SAKI SUSHI 2725 Hamilton Mill Rd Suite B2200 Buford, GA 30519 | 94 A"),
    ("슈퍼 히바치 부페", "1630"): (81, "B", "2026-07-27", "SUPER HIBACHI BUFFET 1630 Pleasant Hill Rd Suite 300 Duluth, GA 30096 | 81 B"),
    ("I Hop", "2178"): (90, "A", "2026-10-28", "IHOP 2178 Pleasant Hill Rd Duluth, GA 30096 | 90 A"),
    ("싱싱한 회 센타(To Go 전문)", "2476"): (100, "A", "2026-11-09", "SING SING SUSHI 2476 Pleasant Hill Rd Suite 103 Duluth, GA 30096 | 100 A"),
    ("두부공방 둘루스", "2180"): (91, "A", "2026-12-11", "DUBU GONG BANG 2180 Pleasant Hill Rd Unit D Duluth, GA 30096 | 91 A"),
    ("무봉리 순대국(둘루스)", "2550"): (81, "B", "2026-12-10", "MOOBONGRI 2550 Pleasant Hill Rd Suite 111 Duluth, GA 30096 | 81 B"),
    ("이엠밥 (둘루스)", "2442"): (88, "B", "2026-09-30", "E.M. BOP 2442 Pleasant Hill Rd Suite 2 Duluth, GA 30096 | 88 B"),
    ("테이스트 오브 민", "3360"): (100, "A", "2026-03-23", "TASTE OF MIN 3360 Satellite Blvd Suite B1 Duluth, GA 30096 | 100 A"),
    ("제이드 누들 하우스", "2550"): (84, "B", "2026-11-23", "JADE NOODLE HOUSE 2550 Pleasant Hill Rd Suite 408 Duluth, GA 30096 | 84 B"),
    ("도시스시", "3473"): (96, "A", "2026-10-09", "Doshi Sushi 3473 Old Norcross Rd Suite 308 Duluth, GA 30096 | 96 A"),
}

with open(OUT_REST_JSON, "r", encoding="utf-8") as f:
    current = json.load(f)

for item in current:
    num = extract_num(item.get("address", ""))
    ko = item.get("ko_name", "").strip()
    en5 = norm_en(item.get("en_name", ""))[:5]

    if (ko, num) in TODAY_11:
        sc, gr, dt, raw = TODAY_11[(ko, num)]
        apply_score_update(item, sc, gr, dt, raw)
        continue

    if "/" not in str(item.get("score_or_grade", "")):
        matched = by_ko_num.get((ko, num)) or by_en5_num.get((en5, num))
        if matched:
            for field in (
                "score_or_grade", "score_or_grade_en", "status_color",
                "updated_date", "raw_details", "dining_metrics", "dining_metrics_en"
            ):
                if field in matched:
                    item[field] = matched[field]

with open(OUT_REST_JSON, "w", encoding="utf-8") as f:
    json.dump(current, f, ensure_ascii=False, indent=2)

total_scored = sum(1 for x in current if "/" in str(x.get("score_or_grade", "")))
print(f"🎉 전체 위생점수 복구 완료! (전체 식당: {len(current)}곳 / 공식 위생점수 확보: {total_scored}곳)")
