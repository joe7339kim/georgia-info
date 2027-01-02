import argparse
import datetime
import json
import os
from safe_io import safe_write_json

MASTER_FILE = "raw_data/master_restaurants.json"
REST_FILE = "data/restaurants.json"
HISTORY_FILE = "data/inspection_history.json"
CANDIDATE_FILE = "raw_data/tmp_google_candidates.json"


def mark_closed(target_ids: list[str], reason: str):
    id_set = {tid.strip() for tid in target_ids if tid.strip()}
    if not id_set:
        print("❌ 처리할 업소 ID를 입력해 주세요. (예: --id dph-rest-doraville-116)")
        return

    today_str = datetime.date.today().isoformat()
    note_text = f"{reason} ({today_str})"

    # 1. raw_data/master_restaurants.json: 삭제하지 않고 verification_status="deleted" 잠금
    matched_names = []
    if os.path.exists(MASTER_FILE):
        with open(MASTER_FILE, encoding="utf-8") as f:
            master_list = json.load(f)
        updated_m = 0
        for row in master_list:
            if row.get("id") in id_set:
                row["verification_status"] = "deleted"
                row["regulator"] = "DELETE"
                prev_notes = str(row.get("notes") or "").strip()
                row["notes"] = f"{note_text} | {prev_notes}" if prev_notes else note_text
                matched_names.append(f"{row.get('ko_name')} ({row.get('id')})")
                updated_m += 1
        if updated_m > 0:
            safe_write_json(MASTER_FILE, master_list)
        print(f"1) {MASTER_FILE}: {updated_m}건 'deleted' 상태 잠금 완료")

    # 2. data/restaurants.json: 노출 목록에서 제거
    if os.path.exists(REST_FILE):
        with open(REST_FILE, encoding="utf-8") as f:
            rest_list = json.load(f)
        before_len = len(rest_list)
        rest_list = [r for r in rest_list if r.get("id") not in id_set]
        removed_r = before_len - len(rest_list)
        if removed_r > 0:
            safe_write_json(REST_FILE, rest_list)
        print(f"2) {REST_FILE}: {removed_r}건 제거 완료 (잔여 {len(rest_list)}곳)")

    # 3. data/inspection_history.json: 상세 점검 이력 제거
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, encoding="utf-8") as f:
            history = json.load(f)
        removed_h = sum(1 for tid in id_set if history.pop(tid, None) is not None)
        if removed_h > 0:
            safe_write_json(HISTORY_FILE, history)
        print(f"3) {HISTORY_FILE}: {removed_h}건 이력 제거 완료")

    # 4. raw_data/tmp_google_candidates.json: 진단 후보 목록에서 제거
    if os.path.exists(CANDIDATE_FILE):
        with open(CANDIDATE_FILE, encoding="utf-8") as f:
            cand = json.load(f)
        removed_c = 0
        for grp in ("group_a", "group_b", "group_c"):
            items = cand.get(grp, [])
            new_items = [it for it in items if it.get("id") not in id_set]
            removed_c += len(items) - len(new_items)
            cand[grp] = new_items
        if removed_c > 0:
            cand["summary"] = {
                "total_scored": len(cand.get("group_a", [])) + len(cand.get("group_b", [])) + len(cand.get("group_c", [])),
                "group_a_count": len(cand.get("group_a", [])),
                "group_b_count": len(cand.get("group_b", [])),
                "group_c_count": len(cand.get("group_c", [])),
            }
            safe_write_json(CANDIDATE_FILE, cand)
        print(f"4) {CANDIDATE_FILE}: {removed_c}건 후보 제거 완료")

    if matched_names:
        print("\n✅ 폐업 정리 완료 대상:")
        for name in matched_names:
            print(f"   - {name}")
    else:
        print("\n⚠️ 마스터 DB에서 일치하는 ID를 찾지 못했습니다. ID 철자를 확인해 주세요.")


def main():
    parser = argparse.ArgumentParser(description="Mark closed restaurants as deleted across all JSON files")
    parser.add_argument(
        "--id",
        nargs="+",
        required=True,
        help="폐업 처리할 업소 ID (여러 개 공백 구분 가능, 예: --id dph-rest-doraville-116 dph-rest-duluth-042)",
    )
    parser.add_argument(
        "--reason",
        default="폐업 확인(Permanently Closed)",
        help="마스터 DB notes에 기록할 사유",
    )
    args = parser.parse_args()
    mark_closed(args.id, args.reason)


if __name__ == "__main__":
    main()
