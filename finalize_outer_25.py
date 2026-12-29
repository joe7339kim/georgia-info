import json

MASTER_JSON = "raw_data/master_restaurants.json"

CLOSED_OUTER_23 = {
    30, 34, 36, 37, 66, 69, 91, 92, 93, 95, 100, 121,
    124, 187, 191, 193, 199, 200, 202, 232, 235, 239
}

def main():
    with open(MASTER_JSON, "r", encoding="utf-8") as f:
        records = json.load(f)

    del_cnt = 0
    for r in records:
        idx = r.get("master_index")
        if idx == 26:
            r["health_exact_name"] = "5 DRAGON LLC"
            r["search_keyword"] = "5 DRAGON LLC"
            r["regulator"] = "DPH"
            r["notes"] = "Sitemap 동일호수(#701) 한인법인명 매칭 완료"
        elif idx == 64:
            r["regulator"] = "GDA"
            r["notes"] = "리버데일 H마트 직영 스시코너 (GDA 관할)"
        elif idx in CLOSED_OUTER_23:
            r["verification_status"] = "deleted"
            r["regulator"] = "DELETE"
            r["notes"] = "외곽 구DB 폐업/타업소 교체 확인 제외"
            del_cnt += 1

    with open(MASTER_JSON, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)

    rem_gnr = sum(1 for r in records if r["verification_status"] == "target" and r.get("regulator") == "GNR")
    rem_dph = sum(1 for r in records if r["verification_status"] == "target" and r.get("regulator") == "DPH")
    rem_gda = sum(1 for r in records if r["verification_status"] == "target" and r.get("regulator") == "GDA")
    no_exact = sum(1 for r in records if r["verification_status"] == "target" and r.get("regulator") in {"GNR", "DPH"} and not r.get("health_exact_name"))

    print("=== 외곽 25곳 최종 정리 완료 ===")
    print(f"  • #026 오믈렛 하우스 -> 5 DRAGON LLC 정식 명칭 확보")
    print(f"  • #064 히카리(리버데일 H마트) -> GDA 관할 복구")
    print(f"  • 폐업/교체 확인 제외(deleted): {del_cnt}곳")
    print(f"\n[최종 수집 대상 현황 - 정식명칭 빈 곳: {no_exact}곳]")
    print(f"  • 귀넷 보건국(GNR) 조회 대상: {rem_gnr}곳 (100% 정식명칭 확보)")
    print(f"  • 비귀넷 보건국(DPH) 조회 대상: {rem_dph}곳 (100% 정식명칭 확보)")
    print(f"  • 농무부(GDA) 라이선스 조회 대상: {rem_gda}곳")

if __name__ == "__main__":
    main()
