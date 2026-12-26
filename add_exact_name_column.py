import csv
import os
import shutil

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(BASE_DIR, "raw_data", "master_restaurants.csv")
TMP_PATH = os.path.join(BASE_DIR, "raw_data", "master_restaurants.csv.tmp")
BAK_PATH = os.path.join(BASE_DIR, "raw_data", "master_restaurants.csv.bak")

NEW_COLS = ["regulator", "health_exact_name"]

def main():
    if not os.path.exists(CSV_PATH):
        raise FileNotFoundError(f"❌ 파일을 찾을 수 없습니다: {CSV_PATH}")

    with open(CSV_PATH, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        base_fields = [c.strip() for c in (reader.fieldnames or []) if c and c.strip()]
        rows = []
        for r in reader:
            r.pop(None, None)
            rows.append(r)

    if not rows:
        raise ValueError("❌ 원본 CSV가 비어 있습니다. 중단합니다.")

    shutil.copy2(CSV_PATH, BAK_PATH)

    fieldnames = list(base_fields)
    for col in NEW_COLS:
        if col not in fieldnames:
            fieldnames.append(col)

    cleaned_rows = [{col: (r.get(col) or "").strip() for col in fieldnames} for r in rows]

    with open(TMP_PATH, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(cleaned_rows)

    with open(TMP_PATH, "r", encoding="utf-8-sig") as f:
        verified_count = len(list(csv.DictReader(f)))

    if verified_count != len(rows):
        raise RuntimeError(f"❌ 검증 실패: 원본 {len(rows)}건 != 기록 {verified_count}건")

    os.replace(TMP_PATH, CSV_PATH)
    print(f"✅ 완료! {NEW_COLS} 컬럼 준비 완료 (총 {verified_count}건)")

if __name__ == "__main__":
    main()
