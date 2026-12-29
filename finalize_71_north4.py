import json

MASTER_JSON = "raw_data/master_restaurants.json"

# 1. 실제 영업 및 정식 등록명 확보 (8곳)
ACTIVE_UPDATES = {
    165: ("OJANGDONG", "GNR", ""),
    327: ("AGING KATSU", "GNR", ""),
    366: ("985 KOREAN BBQ", "GNR", ""),
    369: ("BULL GOGI", "GNR", ""),
    419: ("K RAMEN CAFE", "GNR", "2400 Satellite Blvd, Duluth, GA 30096"),
    430: ("BA BUTCHER & GRILL", "GNR", ""),
    116: ("YUN KYUNG", "DPH", ""),
    145: ("TUDARI", "GNR", ""),
}

# 2. 마트 직영 스시코너 -> GDA 관할 복구 (2곳)
GDA_RESTORE = {389, 397}

# 3. 중복(#166) 및 폐업·타업소 교체 확인 (61곳) -> deleted 처리
CLOSED_OR_DUP = {
    5, 20, 22, 38, 43, 45, 65, 71, 72, 80, 81, 86, 98, 101, 102, 123,
    131, 140, 146, 148, 159, 166, 170, 179, 188, 204, 208, 214, 216,
    225, 227, 228, 229, 230, 237, 238, 243, 246, 248, 251, 253, 331,
    338, 339, 341, 351, 352, 354, 357, 362, 398, 400, 405, 409, 410,
    411, 412, 414, 417, 418, 485
}

def main():
    with open(MASTER_JSON, "r", encoding="utf-8") as f:
        records = json.load(f)

    act_cnt, gda_cnt, del_cnt = 0, 0, 0
    for r in records:
        idx = r.get("master_index")
        if idx in ACTIVE_UPDATES:
            exact, reg, new_addr = ACTIVE_UPDATES[idx]
            r["health_exact_name"] = exact
            r["search_keyword"] = exact
            r["regulator"] = reg
            if new_addr:
                r["address"] = new_addr
                r["city"] = "Duluth"
            r["notes"] = "영업확인 및 정식명칭 보강 완료"
            act_cnt += 1
        elif idx in GDA_RESTORE:
            r["regulator"] = "GDA"
            r["notes"] = "마트 직영 스시코너 (GDA 관할)"
            gda_cnt += 1
        elif idx in CLOSED_OR_DUP:
            r["verification_status"] = "deleted"
            r["regulator"] = "DELETE"
            r["notes"] = "중복(#166) 또는 폐업/타업소 입점 확인 제외"
            del_cnt += 1

    with open(MASTER_JSON, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)

    rem_gnr = sum(1 for r in records if r["verification_status"] == "target" and r.get("regulator") == "GNR")
    rem_dph = sum(1 for r in records if r["verification_status"] == "target" and r.get("regulator") == "DPH")
    rem_gda = sum(1 for r in records if r["verification_status"] == "target" and r.get("regulator") == "GDA")

    print("=== 북부 4개 카운티 71곳 정밀 판별 반영 완료 ===")
    print(f"  • 정식 영문명 보강 완료: {act_cnt}곳")
    print(f"  • 마트 직영 GDA 복구: {gda_cnt}곳")
    print(f"  • 폐업/중복 제외(deleted): {del_cnt}곳")
    print(f"\n[최종 수집 대상 현황]")
    print(f"  • 귀넷 보건국(GNR) 조회 대상: {rem_gnr}곳")
    print(f"  • 비귀넷 보건국(DPH) 조회 대상: {rem_dph}곳")
    print(f"  • 농무부(GDA) 라이선스 조회 대상: {rem_gda}곳")

if __name__ == "__main__":
    main()
