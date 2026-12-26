import json, re
from collections import defaultdict

with open("sample_data.json", "r", encoding="utf-8") as f:
    data = json.load(f)

rests = [x for x in data if x.get("category") == "restaurant"]

fake_scores = [
    x for x in rests
    if not x.get("raw_details") and ("점" in str(x.get("score_or_grade")) or "/" in str(x.get("score_or_grade")))
]

by_street_num = defaultdict(list)
for x in rests:
    m = re.match(r"^\d+", x.get("address", "").strip())
    if m:
        by_street_num[m.group(0)].append(x)

lines = []
lines.append(f"총 식당 데이터: {len(rests)}건")
lines.append(f"\n[1] 보건국 원문(raw_details) 없는 수동/가짜 점수 의심 항목: {len(fake_scores)}건")
for x in fake_scores:
    lines.append(f"  - {x['id']} | {x['ko_name']} ({x['en_name']}) | {x['score_or_grade']} | {x['updated_date']} | {x['address']}")

lines.append(f"\n[2] 동일 번지 내 복수 등록된 식당 그룹 (중복 확인용):")
for num, items in by_street_num.items():
    if len(items) > 1:
        lines.append(f"  * 번지 {num} ({len(items)}건):")
        for x in items:
            tag = "실제크롤링" if x.get("raw_details") else "원문없음"
            lines.append(f"    -> [{tag}] {x['id']} | {x['ko_name']} ({x['en_name']}) | {x['score_or_grade']}")

with open("fake_check_report.txt", "w", encoding="utf-8-sig") as out:
    out.write("\n".join(lines))

print("저장 완료: fake_check_report.txt")
