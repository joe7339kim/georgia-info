import csv
import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MASTER_CSV = os.path.join(BASE_DIR, "raw_data", "master_restaurants.csv")
REST_JSON = os.path.join(BASE_DIR, "data", "restaurants.json")

DISCOVERIES = [
    ("새벽집 코리안 바베큐", "Morning House", "Morning House", 89, "B", "2026-10-08", "MORNING HOUSE | 3635 Satellite Blvd Duluth, GA 30096 | October 8, 2026 | 89 B"),
    ("소들녘", "Sodeulnyuk", "Sodeulnyuk", 95, "A", "2026-12-17", "SODEULNYUK | 2790 Lawrenceville-Suwanee Rd #165 Suwanee, GA 30024 | December 17, 2026 | 95 A"),
    ("카페베네", "Caffe Bean", "Caffe Bean", 92, "A", "2026-10-29", "CAFFE BEAN | 3131 Lawrenceville-Suwanee Rd Suite C4 Suwanee, GA 30024 | October 29, 2026 | 92 A"),
    ("소공동 순두부(스와니 111)", "SGD Tofu House", "SGD Tofu", 92, "A", "2026-11-12", "SGD TOFU HOUSE | 3131 Lawrenceville-Suwanee Rd Suite B1 Suwanee, GA 30024 | November 12, 2026 | 92 A"),
    ("소공동 순두부(둘루스104)", "So Gong Dong Tofu & BBQ", "So Gong Dong", 86, "B", "2026-07-14", "SO GONG DONG TOFU & BBQ | 2645 N Berkeley Lake Rd NW #136 Duluth, GA 30096 | July 14, 2026 | 86 B"),
    ("소공동 순두부 (아씨 109)", "So Gong Dong Tofu", "So Gong Dong", 83, "B", "2026-07-14", "So Gong Dong Tofu | 1291 Old Peachtree Rd NW Suite 403 & 404 Suwanee, GA 30024 | July 14, 2026 | 83 B"),
    ("본본치킨", "Bon Bon", "Bon Bon", 91, "A", "2026-12-07", "BON BON | 3131 Lawrenceville-Suwanee Rd Suite A-6 Suwanee, GA 30024 | December 7, 2026 | 91 A"),
    ("한국관", "Korea Garden", "Korea Garden", 85, "B", "2026-12-02", "KOREA GARDEN | 525 Peachtree Industrial Blvd Suite I Suwanee, GA 30024 | December 2, 2026 | 85 B"),
    ("장독대", "Jang Dok Dae", "Jang Dok Dae", 91, "A", "2026-12-10", "JANG DOK DAE | 2550 Pleasant Hill Rd Suite 204 Duluth, GA 30096 | December 10, 2026 | 91 A"),
    ("장터분식(순대,김밥)", "Jang Tuh Boon Sik", "Jang Tuh", 90, "A", "2026-07-15", "JANG TUH BOON SIK AT SUPER H | 2550 Pleasant Hill Rd Suite 300 Duluth, GA 30096 | July 15, 2026 | 90 A"),
    ("엄마 찬스", "Eomma Chans Catering", "Eomma Chans", 95, "A", "2026-11-13", "EOMMA CHANS CATERING | 1291 Old Peachtree Rd NW Suite 400B Suwanee, GA 30024 | November 13, 2026 | 95 A"),
    ("애향", "A-Hyang", "A-Hyang", 96, "A", "2026-01-06", "A-HYANG | 3230 Steve Reynolds Blvd Suite 102, 103 Duluth, GA 30096 | January 6, 2026 | 96 A"),
    ("족과의 동침", "Jok Ga A Dong Chim", "Jok Ga", 92, "A", "2026-12-17", "Jok Ga A Dong Chim | 1291 Old Peachtree Rd NW Ste 202 Suwanee, GA 30024 | December 17, 2026 | 92 A"),
    ("아르테 3", "Arte", "Arte", 81, "B", "2026-12-18", "ARTE | 1291 Old Peachtree Rd NW Suite 210 Suwanee, GA 30024 | December 18, 2026 | 81 B"),
    ("Bally 부대찌게", "Bally Budaejjigae", "Bally", 93, "A", "2026-10-29", "BALLY BUDAEJJIGAE | 1291 Old Peachtree Rd NW suite 201 Suwanee, GA 30024 | October 29, 2026 | 93 A"),
]

def main():
    with open(REST_JSON, "r", encoding="utf-8") as f:
        items = json.load(f)

    updated = 0
    for ko, en_new, kw_new, sc, gr, dt, raw in DISCOVERIES:
        target = next((x for x in items if x["ko_name"].strip() == ko), None)
        if not target:
            continue
        target["en_name"] = en_new
        target["search_keyword"] = kw_new
        target["score_or_grade"] = f"{sc} / {gr}"
        target["score_or_grade_en"] = f"{sc} / {gr}"
        target["status_color"] = "green" if sc >= 90 else ("yellow" if sc >= 80 else "red")
        target["updated_date"] = dt
        target["raw_details"] = raw

        spec = target["dining_metrics"]["history"].split("·")[0].strip()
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
        updated += 1

    with open(REST_JSON, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)

    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    disc_map = {d[0]: (d[1], d[2]) for d in DISCOVERIES}
    for r in rows:
        if r["ko_name"].strip() in disc_map:
            r["en_name"], r["search_keyword"] = disc_map[r["ko_name"].strip()]

    fieldnames = ["ko_name", "en_name", "search_keyword", "city", "county", "address", "specialty", "phone"]
    with open(MASTER_CSV, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)

    total_scored = sum(1 for x in items if "/" in str(x.get("score_or_grade", "")))
    print(f"✅ 번지 역검색 발굴 15곳 반영 완료! (총 식당: {len(items)}곳 / 점수 공개: {total_scored}곳)")

if __name__ == "__main__":
    main()
