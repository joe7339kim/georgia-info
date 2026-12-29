import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
MASTER_PATH = BASE_DIR / "raw_data" / "master_restaurants.json"
OUT_TXT_PATH = BASE_DIR / "raw_data" / "target_review_list.txt"

MALL_KEYWORDS = ["마트", "h-mart", "hmart", "아씨", "assi", "메가", "mega", "시온", "zion", "푸드코트", "food hall", "boxete"]
GDA_KEYWORDS = ["떡", "방앗간", "베이커리", "bakery", "제과", "도넛", "donut", "반찬", "banchan", "캐더링", "catering", "김치", "kimchi", "수산", "홀세일", "정육"]

def classify_priority(item: dict) -> tuple[int, str]:
    text = f"{item.get('ko_name','')} {item.get('en_name','')} {item.get('specialty','')} {item.get('address','')}".lower()
    if item.get("has_unapproved_candidate"):
        return (1, "1순위_미승인후보_재검증")
    if any(k in text for k in MALL_KEYWORDS):
        return (2, "2순위_마트_푸드코트_입점")
    if any(k in text for k in GDA_KEYWORDS):
        return (3, "3순위_GDA_떡집_베이커리_반찬")
    return (4, "4순위_일반_미확보")

def main():
    with open(MASTER_PATH, "r", encoding="utf-8") as f:
        records = json.load(f)

    targets = [r for r in records if r.get("verification_status") == "target"]
    
    # 귀넷 / 비귀넷 분리 후 우선순위 정렬
    gnr_targets = sorted([r for r in targets if (r.get("county") or "").lower() == "gwinnett"], key=lambda x: (classify_priority(x)[0], x.get("master_index", 0)))
    dph_targets = sorted([r for r in targets if (r.get("county") or "").lower() != "gwinnett"], key=lambda x: (classify_priority(x)[0], x.get("master_index", 0)))

    lines = []
    lines.append(f"=== 재검증 타겟 총 {len(targets)}곳 (귀넷 {len(gnr_targets)}곳 / 비귀넷 {len(dph_targets)}곳) ===\n")

    for region_label, group in [("Gwinnett (귀넷 포털)", gnr_targets), ("Non-Gwinnett (GA DPH 포털)", dph_targets)]:
        lines.append(f"\n==================== [{region_label} : {len(group)}곳] ====================")
        counts = {}
        for r in group:
            _, label = classify_priority(r)
            counts[label] = counts.get(label, 0) + 1
        for k, v in sorted(counts.items()):
            lines.append(f"  • {k}: {v}곳")
        lines.append("-" * 75)

        for r in group:
            _, p_label = classify_priority(r)
            exact = f" | exact:{r['health_exact_name']}" if r.get("health_exact_name") else ""
            permit = f" | permit:{r['permit_number']}" if r.get("permit_number") else ""
            lines.append(
                f"[#{r['master_index']:03d}] [{p_label.split('_')[0]}] {r['ko_name']} ({r['en_name']}) "
                f"| kw: {r['search_keyword']} | {r['city']} | {r['address']}{exact}{permit}"
            )

    report_text = "\n".join(lines)
    with open(OUT_TXT_PATH, "w", encoding="utf-8") as f:
        f.write(report_text)

    # 터미널에는 요약 통계와 상위 40건 미리보기 출력
    for line in lines[:45]:
        print(line)
    print(f"\n... 전체 {len(targets)}곳 상세 목록 저장 완료: {OUT_TXT_PATH}")

if __name__ == "__main__":
    main()
