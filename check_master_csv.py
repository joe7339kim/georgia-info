import csv
import re

MASTER_CSV = "raw_data/master_restaurants.csv"

def check_csv():
    with open(MASTER_CSV, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        rows = list(reader)

    headers = [h.strip() for h in rows[0]]
    expected_cols = len(headers)
    print(f"📋 헤더 ({expected_cols}컬럼): {headers}\n")

    issues = []
    seen_keys = {}

    for idx, row in enumerate(rows[1:], start=2):
        # 1) 컬럼 개수 불일치 (따옴표 없는 쉼표로 밀린 경우)
        if len(row) != expected_cols:
            issues.append(f"[행 {idx}] 컬럼 수 불일치 ({len(row)}/{expected_cols}): {row[:6]}")
            continue

        data = dict(zip(headers, [c.strip() for c in row]))
        ko = data.get("ko_name", "")
        addr = data.get("address", "")
        spec = data.get("specialty", "")
        phone = data.get("phone", "")
        reg = data.get("regulator", "")
        permit = data.get("permit_number", "")

        # 2) 주소가 뒤 컬럼(specialty, phone)으로 밀려 들어간 흔적 탐지
        if re.search(r"\bGA\s*\d{5}\b", spec) or re.search(r"\bGA\s*\d{5}\b", phone):
            issues.append(f"[행 {idx}] 주소 쉼표로 인한 컬럼 밀림 의심 ({ko}): spec='{spec}', phone='{phone}'")

        # 3) 전화번호 자리에 문자가 섞인 경우
        if phone and re.search(r"[A-Za-z]{2,}", phone):
            issues.append(f"[행 {idx}] 전화번호 포맷 이상 ({ko}): phone='{phone}'")

        # 4) regulator 허용값 검증
        if reg and reg.upper() not in {"DPH", "GDA", "DELETE"}:
            issues.append(f"[행 {idx}] 알 수 없는 regulator 값 ({ko}): '{reg}'")

        # 5) 중복 업소 탐지 (상호 + 번지수 기준)
        num_m = re.match(r"^\s*(\d+)", addr)
        dup_key = f"{ko}|{num_m.group(1) if num_m else addr}"
        if dup_key in seen_keys:
            issues.append(f"[행 {idx}] 중복 업소 의심 ({ko}): 기존 [행 {seen_keys[dup_key]}]와 동일")
        else:
            seen_keys[dup_key] = idx

    if not issues:
        print("✅ 모든 행(총 {0}개)의 CSV 구조와 컬럼 정합성이 완벽합니다!".format(len(rows) - 1))
    else:
        print(f"⚠️ 총 {len(issues)}건의 이상 항목이 발견되었습니다:\n")
        for msg in issues:
            print(" -", msg)

if __name__ == "__main__":
    check_csv()
