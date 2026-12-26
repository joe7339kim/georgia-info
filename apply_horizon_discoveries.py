import csv
import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MASTER_CSV = os.path.join(BASE_DIR, "raw_data", "master_restaurants.csv")
REST_JSON = os.path.join(BASE_DIR, "data", "restaurants.json")

UPDATES = [
    ("컨펙션 베이커리 & 카페 (스와니점)", "Confection Artisan Bakery", "Confection Artisan", 81, "B", "2026-06-25", "CONFECTION ARTISAN BAKERY | 80 Horizon Dr Suite 501 & 502 Suwanee, GA 30024 | June 25, 2026 | 81 B"),
    ("칠칠공 BBQ", "770 BBQ", "770 BBQ", 90, "A", "2026-12-08", "770 BBQ | 80 Horizon Dr Suite 601 Suwanee, GA 30024 | December 8, 2026 | 90 A"),
    ("하준농원", "Hajuns Farm Restaurant", "Hajuns Farm", 96, "A", "2026-06-12", "HAJUNS FARM RESTAURANT | 80 Horizon Dr Suite 101 Suwanee, GA 30024 | June 12, 2026 | 96 A"),
]

def main():
    with open(REST_JSON, "r", encoding="utf-8") as f:
        items = json.load(f)
    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    # 1. 기존 3곳 업데이트
    for ko, en, kw, sc, gr, dt, raw in UPDATES:
        target = next((x for x in items if x["ko_name"].strip() == ko), None)
        if target:
            spec = target["dining_metrics"]["history"].split("·")[0].strip()
            target.update({
                "en_name": en,
                "search_keyword": kw,
                "score_or_grade": f"{sc} / {gr}",
                "score_or_grade_en": f"{sc} / {gr}",
                "status_color": "green" if sc >= 90 else "yellow",
                "updated_date": dt,
                "raw_details": raw,
            })
            target["dining_metrics"]["history"] = f"정기점검 · 최신 {sc}점 ({gr}등급)"
            target["dining_metrics"]["deduction"] = "Gwinnett 보건국 공식 검증"
            target["dining_metrics_en"]["history"] = f"Latest Inspection: {sc} ({gr})"
            target["dining_metrics_en"]["deduction"] = "Verified by Gwinnett Health Dept"
            phone_line = f"• 전화번호: {target['phone']}\n" if target.get("phone") else ""
            target["ai_summary"]["detailed_report"] = (
                f"• 최신 검사 점수: {sc} / {gr}\n"
                f"• 검사 일자: {dt}\n"
                f"• 업종: {spec}\n"
                f"{phone_line}"
                f"• 등록 주소: {target['address']}"
            )
            target["ai_summary_en"]["detailed_report"] = (
                f"• Latest Score: {sc} / {gr}\n"
                f"• Inspection Date: {dt}\n"
                f"• Category: {spec}\n"
                f"• Address: {target['address']}"
            )
        row = next((r for r in rows if r["ko_name"].strip() == ko), None)
        if row:
            row["en_name"] = en
            row["search_keyword"] = kw

    # 2. 충만치킨(스와니) 신규 추가 (중복 방지)
    cm_ko = "충만치킨(스와니)"
    if not any(x["ko_name"].strip() == cm_ko for x in items):
        cm_addr = "80 Horizon Dr Suite 103 & 104, Suwanee, GA 30024"
        items.append({
            "id": f"dph-rest-suwanee-{len(items)+1:03d}",
            "category": "restaurant",
            "category_label": "식당 위생",
            "city": "Suwanee",
            "city_ko": "스와니",
            "county": "Gwinnett",
            "en_name": "CM Chicken Suwanee",
            "ko_name": cm_ko,
            "search_keyword": "CM Chicken",
            "phone": "",
            "address": cm_addr,
            "score_or_grade": "100 / A",
            "score_or_grade_en": "100 / A",
            "status_color": "green",
            "updated_date": "2026-10-27",
            "raw_details": "CM CHICKEN | 80 Horizon Dr Suite 103 & 104 Suwanee, GA 30024 | October 27, 2026 | 100 A",
            "dining_metrics": {
                "history": "정기점검 · 최신 100점 (A등급)",
                "deduction": "Gwinnett 보건국 공식 검증",
                "cos": "해당 없음",
                "repeat": "해당 없음",
            },
            "dining_metrics_en": {
                "history": "Latest Inspection: 100 (A)",
                "deduction": "Verified by Gwinnett Health Dept",
                "cos": "N/A",
                "repeat": "N/A",
            },
            "ai_summary": {
                "one_line": "스와니(Gwinnett) 소재 한인 업소 · 치킨 · 호프",
                "detailed_report": f"• 최신 검사 점수: 100 / A\n• 검사 일자: 2026-10-27\n• 업종: 치킨 · 호프\n• 등록 주소: {cm_addr}",
                "tip": "하단 보건국 공식 조회 버튼으로 최신 위생점수를 확인하세요.",
            },
            "ai_summary_en": {
                "one_line": "Korean dining in Suwanee (Gwinnett County) · Chicken",
                "detailed_report": f"• Latest Score: 100 / A\n• Inspection Date: 2026-10-27\n• Category: Chicken\n• Address: {cm_addr}",
                "tip": "Click Official Health Report below for the latest inspection score.",
            },
        })
        rows.append({
            "ko_name": cm_ko,
            "en_name": "CM Chicken Suwanee",
            "search_keyword": "CM Chicken",
            "city": "Suwanee",
            "county": "Gwinnett",
            "address": cm_addr,
            "specialty": "치킨 · 호프",
            "phone": "",
        })

    for idx, x in enumerate(items, 1):
        x["id"] = f"dph-rest-{x['city'].lower().replace(' ', '')}-{idx:03d}"

    with open(REST_JSON, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)

    fieldnames = ["ko_name", "en_name", "search_keyword", "city", "county", "address", "specialty", "phone"]
    with open(MASTER_CSV, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)

    scored = sum(1 for x in items if "/" in str(x.get("score_or_grade", "")))
    print(f"✅ Horizon 몰 4곳 공식 데이터 반영 완료! (총 식당: {len(items)}곳 / 공식 위생점수 확보: {scored}곳)")

if __name__ == "__main__":
    main()
