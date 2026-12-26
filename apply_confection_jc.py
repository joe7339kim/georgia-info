import csv
import json

with open("data/restaurants.json", encoding="utf-8") as f:
    d = json.load(f)

for x in d:
    if x["ko_name"] == "컨펙션 베이커리 & 카페 (존스크릭점)":
        x.update({
            "en_name": "Confection Artisan Bakery",
            "search_keyword": "Confection",
            "county": "Forsyth",
            "phone": "716-228-7514",
            "address": "8020 McGinnis Ferry Rd Ste 109, 110, Suwanee, GA 30024",
            "score_or_grade": "96 / A",
            "score_or_grade_en": "96 / A",
            "status_color": "green",
            "updated_date": "2026-02-06",
            "raw_details": "CONFECTION ARTISAN BAKERY | 8020 MCGINNIS FERRY RD STE 109,110 SUWANEE, GA 30024 | FSP-058-000441 | Score: 96 | Last Inspection Date: 02-06-2026"
        })
        x["dining_metrics"]["history"] = "정기점검 · 최신 96점 (A등급)"
        x["dining_metrics"]["deduction"] = "Forsyth 보건국 공식 검증"
        x["dining_metrics_en"]["history"] = "Latest Inspection: 96 (A)"
        x["dining_metrics_en"]["deduction"] = "Verified by Forsyth Health Dept"
        x["ai_summary"]["one_line"] = "스와니(Forsyth) 소재 한인 업소 · 제과점 · 카페"
        x["ai_summary"]["detailed_report"] = (
            "• 최신 검사 점수: 96 / A\n"
            "• 검사 일자: 2026-02-06\n"
            "• 업종: 제과점 · 카페\n"
            "• 전화번호: 716-228-7514\n"
            "• 등록 주소: 8020 McGinnis Ferry Rd Ste 109, 110, Suwanee, GA 30024"
        )
        x["ai_summary_en"]["one_line"] = "Korean bakery & cafe in Suwanee (Forsyth County) · Bakery & Cafe"
        x["ai_summary_en"]["detailed_report"] = (
            "• Latest Score: 96 / A\n"
            "• Inspection Date: 2026-02-06\n"
            "• Category: Bakery & Cafe\n"
            "• Address: 8020 McGinnis Ferry Rd Ste 109, 110, Suwanee, GA 30024"
        )

with open("data/restaurants.json", "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)

with open("raw_data/master_restaurants.csv", encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))

for r in rows:
    if r["ko_name"] == "컨펙션 베이커리 & 카페 (존스크릭점)":
        r.update({
            "en_name": "Confection Artisan Bakery",
            "search_keyword": "Confection",
            "county": "Forsyth",
            "phone": "716-228-7514",
            "address": "8020 McGinnis Ferry Rd Ste 109, 110, Suwanee, GA 30024"
        })

fieldnames = ["ko_name", "en_name", "search_keyword", "city", "county", "address", "specialty", "phone"]
with open("raw_data/master_restaurants.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fieldnames)
    w.writeheader()
    w.writerows(rows)

scored = sum(1 for r in d if "/" in str(r.get("score_or_grade", "")))
print(f"✅ 존스크릭점 반영 완료! 공식 위생점수 확보: {scored}곳 / 총 {len(d)}곳")
