import json, os, re

BASE_DIR = r"C:\JOE\georgia-info"
DINING_PATH = os.path.join(BASE_DIR, "data", "dining.json")
SAMPLE_PATH = os.path.join(BASE_DIR, "sample_data.json")

with open(DINING_PATH, "r", encoding="utf-8") as f:
    dining = json.load(f)

fixed_restaurants = []
for item in dining:
    # 카테고리를 page.tsx 기준인 "restaurant"로 통일
    item["category"] = "restaurant"
    item["category_label"] = "식당 위생"
    
    # dining_metrics가 문자열이거나 누락된 경우 page.tsx가 읽는 객체 구조로 변환
    if not isinstance(item.get("dining_metrics"), dict):
        item["dining_metrics"] = {
            "history": "조지아 보건부(DPH) 관할 업소",
            "deduction": "공식 위생검사 리포트 조회 가능",
            "cos": "해당 없음",
            "repeat": "해당 없음"
        }
        item["dining_metrics_en"] = {
            "history": "GA DPH Jurisdiction",
            "deduction": "Check official inspection report",
            "cos": "N/A",
            "repeat": "N/A"
        }
    
    # ai_summary가 문자열이거나 누락된 경우 page.tsx가 읽는 객체 구조로 변환
    if not isinstance(item.get("ai_summary"), dict):
        city_ko = item.get("city_ko", item.get("city", ""))
        city_en = item.get("city", "")
        county = item.get("county", "")
        ko_name = item.get("ko_name", "")
        en_name = item.get("en_name", "")
        item["ai_summary"] = {
            "one_line": f"{city_ko}({county}) 소재 한인 업소입니다. 하단 보건국 공식 조회 버튼으로 최신 위생점수를 확인하세요.",
            "detailed_report": f"• 업소명: {ko_name} ({en_name})\n• 위치: {item.get('address', '')}\n• 관할 보건국: Georgia Department of Public Health ({county} County)",
            "tip": "방문 전 하단 '보건국 공식 조회' 버튼을 누르면 최신 위생점수와 감점 내역을 바로 확인할 수 있습니다."
        }
        item["ai_summary_en"] = {
            "one_line": f"Korean dining in {city_en} ({county} County). Click Official Health Report below for the latest score.",
            "detailed_report": f"• Name: {en_name} ({ko_name})\n• Address: {item.get('address', '')}\n• Jurisdiction: Georgia DPH ({county} County)",
            "tip": "Click 'Official Health Report' below to check the latest inspection score and details."
        }
    
    fixed_restaurants.append(item)

with open(DINING_PATH, "w", encoding="utf-8") as f:
    json.dump(fixed_restaurants, f, ensure_ascii=False, indent=2)

# sample_data.json에서 기존 'restaurant'와 잘못 들어간 'dining'을 모두 제거 후 정제본만 결합
with open(SAMPLE_PATH, "r", encoding="utf-8") as f:
    sample = json.load(f)

other_items = [x for x in sample if x.get("category") not in ("restaurant", "dining")]
merged = other_items + fixed_restaurants

with open(SAMPLE_PATH, "w", encoding="utf-8") as f:
    json.dump(merged, f, ensure_ascii=False, indent=2)

print(f"✅ 완벽 동기화 완료! 식당 위생(restaurant) 총 {len(fixed_restaurants)}곳 / 전체 데이터 {len(merged)}건")
