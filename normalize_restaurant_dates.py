from datetime import datetime
import json
import os
import re

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REST_JSON = os.path.join(BASE_DIR, "data", "restaurants.json")

def to_iso_date(date_str):
    s = str(date_str).strip()
    # 1. 이미 YYYY-MM-DD 형식인 경우
    if re.match(r"^\d{4}-\d{2}-\d{2}$", s):
        return s
    # 2. MM-DD-YYYY 형식 (예: 07-06-2026)
    m_num = re.match(r"^(\d{1,2})-(\d{1,2})-(\d{4})$", s)
    if m_num:
        return f"{m_num.group(3)}-{int(m_num.group(1)):02d}-{int(m_num.group(2)):02d}"
    # 3. 영문 월 일, 연도 형식 (예: October 8, 2026)
    for fmt in ("%B %d, %Y", "%b %d, %Y"):
        try:
            dt = datetime.strptime(s, fmt)
            return dt.strftime("%Y-%m-%d")
        except ValueError:
            pass
    # 4. 미수집 기본값 (December 2026 등)
    return "2026-12"

def main():
    with open(REST_JSON, "r", encoding="utf-8") as f:
        items = json.load(f)

    converted = 0
    for item in items:
        old_date = item.get("updated_date", "")
        new_date = to_iso_date(old_date)
        if old_date != new_date:
            item["updated_date"] = new_date
            converted += 1

        # detailed_report 내부의 검사 일자 표기도 동일하게 표준화
        if "ai_summary" in item and "detailed_report" in item["ai_summary"]:
            item["ai_summary"]["detailed_report"] = re.sub(
                r"(• 검사 일자:\s*)([^\n]+)",
                rf"\g<1>{new_date}",
                item["ai_summary"]["detailed_report"]
            )
        if "ai_summary_en" in item and "detailed_report" in item["ai_summary_en"]:
            item["ai_summary_en"]["detailed_report"] = re.sub(
                r"(• Inspection Date:\s*)([^\n]+)",
                rf"\g<1>{new_date}",
                item["ai_summary_en"]["detailed_report"]
            )

    with open(REST_JSON, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)

    print(f"✅ 2단계 날짜 포맷 표준화 완료! (총 {converted}건 -> YYYY-MM-DD 형식 통일)")

if __name__ == "__main__":
    main()
