import csv
import json
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

def normalize_phone(phone: str) -> str:
    return re.sub(r"\D", "", phone or "")[-10:]

def normalize_addr_num(addr: str) -> str:
    m = re.match(r"^\s*(\d+)", addr or "")
    return m.group(1) if m else ""

def is_real_score(score_str: str) -> bool:
    if not score_str:
        return False
    return bool(re.match(r"^\d{1,3}\s*/\s*[ABCU]$", score_str.strip()))

def main():
    csv_path = BASE_DIR / "raw_data" / "master_restaurants.csv"
    json_path = BASE_DIR / "data" / "restaurants.json"
    cand_path = BASE_DIR / "raw_data" / "health_candidates.json"
    out_path = BASE_DIR / "raw_data" / "master_restaurants.json"

    with open(json_path, "r", encoding="utf-8") as f:
        live_restaurants = json.load(f)

    # 기존 추출된 후보(health_candidates.json)도 참조용으로 로드
    candidates_by_id = {}
    if cand_path.exists():
        with open(cand_path, "r", encoding="utf-8") as f:
            cand_data = json.load(f)
            if isinstance(cand_data, list):
                for c in cand_data:
                    if c.get("id"):
                        candidates_by_id[c["id"]] = c
            elif isinstance(cand_data, dict):
                candidates_by_id = cand_data

    # restaurants.json 인덱싱
    live_by_key = {}
    for item in live_restaurants:
        num = normalize_addr_num(item.get("address", ""))
        phone = normalize_phone(item.get("phone", ""))
        ko = (item.get("ko_name") or "").strip()
        en = (item.get("en_name") or "").strip().lower()
        live_by_key[(ko, num)] = item
        if phone:
            live_by_key[(phone, num)] = item
        live_by_key[(en, num)] = item

    master_records = []
    stats = {
        "total": 0,
        "verified": 0,
        "gda_verified": 0,
        "deleted": 0,
        "target_gwinnett": 0,
        "target_non_gwinnett": 0,
    }

    with open(csv_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for idx, row in enumerate(reader, start=1):
            stats["total"] += 1
            ko_name = (row.get("ko_name") or "").strip()
            en_name = (row.get("en_name") or "").strip()
            search_keyword = (row.get("search_keyword") or "").strip()
            city = (row.get("city") or "").strip()
            county = (row.get("county") or "").strip()
            address = (row.get("address") or "").strip()
            specialty = (row.get("specialty") or "").strip()
            phone = (row.get("phone") or "").strip()
            regulator = (row.get("regulator") or "").strip().upper()
            health_exact_name = (row.get("health_exact_name") or "").strip()
            permit_number = (row.get("permit_number") or "").strip()

            num = normalize_addr_num(address)
            p_norm = normalize_phone(phone)
            matched_live = (
                live_by_key.get((ko_name, num))
                or (live_by_key.get((p_norm, num)) if p_norm else None)
                or live_by_key.get((en_name.lower(), num))
            )

            live_id = matched_live.get("id", f"master-{idx:03d}") if matched_live else f"master-{idx:03d}"
            live_score = (matched_live.get("score_or_grade") or "").strip() if matched_live else ""
            live_date = (matched_live.get("updated_date") or "").strip() if matched_live else ""
            live_permit = (matched_live.get("permit_number") or "").strip() if matched_live else ""
            live_exact = (matched_live.get("health_exact_name") or "").strip() if matched_live else ""

            final_permit = permit_number or live_permit
            final_exact = health_exact_name or live_exact

            gda_license = None
            if final_permit.startswith("GDA-"):
                parts = final_permit.split("|")
                gda_license = {
                    "permit_number": parts[0].replace("GDA-", "").strip(),
                    "expiration_date": parts[1].strip() if len(parts) > 1 else ""
                }

            # 확정 조건: DELETE / GDA / (실제 숫자 점수 + 퍼밋번호 모두 보유)
            # 그 외(미추출, 점수만 있고 퍼밋 누락, 후보 추출 상태 등)는 모두 target으로 분류
            if regulator == "DELETE":
                status = "deleted"
                stats["deleted"] += 1
            elif regulator == "GDA" or gda_license is not None:
                status = "gda_verified"
                stats["gda_verified"] += 1
            elif is_real_score(live_score) and final_permit:
                status = "verified"
                stats["verified"] += 1
            else:
                status = "target"
                if county.lower() == "gwinnett":
                    stats["target_gwinnett"] += 1
                else:
                    stats["target_non_gwinnett"] += 1

            has_candidate = live_id in candidates_by_id

            record = {
                "id": live_id,
                "master_index": idx,
                "verification_status": status,  # verified | gda_verified | target | deleted
                "has_unapproved_candidate": has_candidate,
                "ko_name": ko_name,
                "en_name": en_name,
                "search_keyword": search_keyword or en_name,
                "health_exact_name": final_exact,
                "permit_number": final_permit,
                "gda_license": gda_license,
                "city": city,
                "county": county,
                "address": address,
                "phone": phone,
                "specialty": specialty,
                "regulator": regulator or ("GNR" if county.lower() == "gwinnett" else "DPH"),
                "verified_score": live_score if is_real_score(live_score) else "",
                "verified_date": live_date if is_real_score(live_score) else "",
                "notes": ""
            }
            master_records.append(record)

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(master_records, f, ensure_ascii=False, indent=2)

    print("=== 마이그레이션 완료 ===")
    print(f"저장 위치: {out_path}")
    print(f"전체 업소 수: {stats['total']}곳")
    print(f"  - [확정 완료] 보건국 점수+퍼밋 검증됨 (verified): {stats['verified']}곳")
    print(f"  - [확정 완료] 농무부 라이선스 검증됨 (gda_verified): {stats['gda_verified']}곳")
    print(f"  - [제외 대상] 폐업/삭제 처리됨 (deleted): {stats['deleted']}곳")
    print(f"  - [재검증 타겟] 귀넷(Gwinnett) 미확정 (target): {stats['target_gwinnett']}곳")
    print(f"  - [재검증 타겟] 비귀넷(DPH) 미확정 (target): {stats['target_non_gwinnett']}곳")

if __name__ == "__main__":
    main()
