import json
import re

with open("data/restaurants.json", encoding="utf-8") as f:
    restaurants = json.load(f)

def has_numeric_score(item):
    return bool(re.search(r"\b\d{2,3}\b", str(item.get("score_or_grade") or "")))

mall_keywords = [
    "h mart", "hmart", "mega mart", "asssi", "assi",
    "nam dae mun", "food court", "마트 내", "푸드코트"
]

group_a = []  # [A등급] 번지수 + 우편번호 + 영문상호 완비 (즉시 일괄 수집 가능)
group_b = []  # [B등급] 마트 내부 입점 또는 주소 보완 필요 (개별 확인/custom_query 권장)
group_c = []  # [C등급] 주소 또는 영문 상호 누락

for r in restaurants:
    if r.get("category") != "restaurant" or not has_numeric_score(r):
        continue

    addr = str(r.get("address") or "").strip()
    en_name = str(r.get("en_name") or "").strip()
    ko_name = str(r.get("ko_name") or "").strip()
    exact_name = str(r.get("health_exact_name") or "").strip()

    has_zip = bool(re.search(r"\b\d{5}\b", addr))
    has_num = bool(re.match(r"^\s*\d+\b", addr))
    is_in_mart = any(
        k in ko_name.lower() or k in en_name.lower() or k in addr.lower()
        for k in mall_keywords
    )

    has_rating = r.get("google_rating") is not None or bool(r.get("google_place_id"))
    status_val = "matched" if has_rating else ("skipped" if r.get("google_checked_date") else "pending")

    entry = {
        "id": r["id"],
        "ko_name": ko_name,
        "en_name": en_name,
        "health_exact_name": exact_name,
        "address": addr,
        "default_query": f"{en_name} {addr}".strip(),
        "custom_query": "",  # 구글 지도에서 직접 확인한 검색어가 있을 때 여기에 입력
        "status": status_val,
    }
    if r.get("google_place_id"):
        entry["google_place_id"] = r["google_place_id"]
    if r.get("google_rating") is not None:
        entry["google_rating"] = r["google_rating"]
    if r.get("google_review_count") is not None:
        entry["google_review_count"] = r["google_review_count"]
    if r.get("google_checked_date"):
        entry["google_checked_date"] = r["google_checked_date"]


    if not addr or not en_name:
        group_c.append(entry)
    elif is_in_mart or not (has_zip and has_num):
        group_b.append(entry)
    else:
        group_a.append(entry)

output = {
    "summary": {
        "total_scored": len(group_a) + len(group_b) + len(group_c),
        "group_a_count": len(group_a),
        "group_b_count": len(group_b),
        "group_c_count": len(group_c),
    },
    "group_a": group_a,
    "group_b": group_b,
    "group_c": group_c,
}

import os
if os.path.exists("raw_data/tmp_google_candidates.json"):
    try:
        old_data = json.load(open("raw_data/tmp_google_candidates.json", encoding="utf-8"))
        saved_items = {
            item["id"]: item
            for grp in ("group_a", "group_b", "group_c")
            for item in old_data.get(grp, [])
            if item.get("id")
        }
        for grp in ("group_a", "group_b", "group_c"):
            for item in output.get(grp, []):
                old_it = saved_items.get(item["id"])
                if not old_it:
                    continue
                if old_it.get("custom_query"):
                    item["custom_query"] = old_it["custom_query"]
                if item["status"] == "pending" and old_it.get("status") in ("matched", "skipped"):
                    item["status"] = old_it["status"]
                    if old_it.get("google_checked_date"):
                        item["google_checked_date"] = old_it["google_checked_date"]
    except Exception:
        pass


with open("raw_data/tmp_google_candidates.json", "w", encoding="utf-8") as out_f:
    json.dump(output, out_f, ensure_ascii=False, indent=2)


print("📊 사전 진단 완료 -> raw_data/tmp_google_candidates.json 저장됨 (API 소모: 0건)")

print(f"  ✅ group_a (즉시 일괄 수집 가능): {len(group_a)}곳")
print(f"  ⚠️ group_b (마트 입점/검토 필요): {len(group_b)}곳")
print(f"  ❌ group_c (필수 정보 누락)     : {len(group_c)}곳")
