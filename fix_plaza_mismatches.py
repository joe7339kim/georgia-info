import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REST_JSON = os.path.join(BASE_DIR, "data", "restaurants.json")

REVERT_NAMES = {
    "왕대포": "Wang Daepo",
    "반찬집": "Banchan",
    "하얀풍차(뉴코아 단지 내)": "White Windmill",
    "강남 불고기": "Kangnam",
}

def main():
    with open(REST_JSON, "r", encoding="utf-8") as f:
        items = json.load(f)

    reverted = 0
    for item in items:
        ko = item.get("ko_name", "").strip()
        # 1. 오매핑 4건 원상복구
        if ko in REVERT_NAMES:
            orig_kw = REVERT_NAMES[ko]
            item["en_name"] = orig_kw
            item["search_keyword"] = orig_kw
            item["score_or_grade"] = "귀넷 보건국 조회"
            item["score_or_grade_en"] = "Gwinnett Health"
            item["status_color"] = "green"
            item["updated_date"] = "2026-12"
            item.pop("raw_details", None)

            spec = "한식 · 고기구이" if "불고기" in ko or "대포" in ko else ("제과점 · 카페" if "하얀풍차" in ko else "반찬 · 캐더링")
            item["dining_metrics"]["history"] = f"{spec} · 귀넷 보건국 관할"
            item["dining_metrics"]["deduction"] = "하단 보건국 공식 조회 링크 확인"
            item["dining_metrics_en"]["history"] = f"{spec} · GNR Health"
            item["dining_metrics_en"]["deduction"] = "Check official health report below"

            phone_line = f"• 전화번호: {item['phone']}\n" if item.get("phone") else ""
            item["ai_summary"]["detailed_report"] = (
                f"• 업소명: {ko}\n"
                f"• 업종: {spec}\n"
                f"{phone_line}"
                f"• 등록 주소: {item['address']}"
            )
            item["ai_summary_en"]["detailed_report"] = (
                f"• Name: {orig_kw}\n"
                f"• Category: {spec}\n"
                f"• Address: {item['address']}"
            )
            reverted += 1

        # 2. 비비면 둘루스 <-> BBMYUN (91 / A) 정확 매칭 반영
        if ko == "비비면 둘루스":
            item["en_name"] = "BBMYUN"
            item["search_keyword"] = "BBMYUN"
            item["score_or_grade"] = "91 / A"
            item["score_or_grade_en"] = "91 / A"
            item["status_color"] = "green"
            item["updated_date"] = "2026-05-19"
            item["raw_details"] = "BBMYUN | 2180 Pleasant Hill Rd Suite B14 & B15 Duluth, GA 30096 | May 19, 2026 | 91 A"
            item["dining_metrics"]["history"] = "정기점검 · 최신 91점 (A등급)"
            item["dining_metrics"]["deduction"] = "Gwinnett 보건국 공식 검증"
            item["dining_metrics_en"]["history"] = "Latest Inspection: 91 (A)"
            item["dining_metrics_en"]["deduction"] = "Verified by Gwinnett Health Dept"
            phone_line = f"• 전화번호: {item['phone']}\n" if item.get("phone") else ""
            item["ai_summary"]["detailed_report"] = (
                f"• 최신 검사 점수: 91 / A\n"
                f"• 검사 일자: 2026-05-19\n"
                f"• 업종: 분식\n"
                f"{phone_line}"
                f"• 등록 주소: {item['address']}"
            )
            item["ai_summary_en"]["detailed_report"] = (
                f"• Latest Score: 91 / A\n"
                f"• Inspection Date: 2026-05-19\n"
                f"• Category: Korean Snack / Noodles\n"
                f"• Address: {item['address']}"
            )

    with open(REST_JSON, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)

    scored = sum(1 for x in items if "/" in str(x.get("score_or_grade", "")))
    print(f"✅ 오매핑 4건 원상복구 + 비비면 둘루스(BBMYUN) 반영 완료! (점수 공개: {scored}곳 / 300곳)")

if __name__ == "__main__":
    main()
