import json
import os
import sys
from safe_io import safe_write_json
from sync_all_restaurants import (
    MASTER_JSON,
    OUT_REST_JSON,
    apply_score_update,
    extract_num,
    load_inspection_history,
    load_or_sync_restaurants,
    save_inspection_history,
)


def main():
    row_idx = int(sys.argv[1])
    score_str = sys.argv[2].strip()
    grade = sys.argv[3].strip()
    insp_date = sys.argv[4].strip()
    raw_snippet = sys.argv[5].strip()

    m_id = ""
    m_ko = ""
    m_num = ""
    m_permit = ""
    m_exact_name = ""
    if os.path.exists(MASTER_JSON):
        with open(MASTER_JSON, "r", encoding="utf-8") as f:
            records = json.load(f)
            for idx, r in enumerate(records, 1):
                if int(r.get("master_index") or idx) == row_idx:
                    m_id = str(r.get("id") or "").strip()
                    m_ko = str(r.get("ko_name") or "").strip()
                    m_num = extract_num(r.get("address") or "")
                    m_permit = str(r.get("permit_number") or "").strip()
                    m_exact_name = str(r.get("health_exact_name") or "").strip()
                    break

    restaurants = load_or_sync_restaurants()
    history = load_inspection_history()

    target = None
    for item in restaurants:
        if (m_id and item.get("id") == m_id) or (
            (item.get("ko_name") or "").strip() == m_ko and extract_num(item.get("address") or "") == m_num
        ):
            target = item
            break

    if target is not None:
        if m_permit:
            target["permit_number"] = m_permit
        if m_exact_name:
            target["health_exact_name"] = m_exact_name
        if score_str.isdigit() and grade:
            apply_score_update(target, int(score_str), grade, insp_date, raw_snippet, history=history)

    safe_write_json(OUT_REST_JSON, restaurants)
    save_inspection_history(history)

    print(f"✅ #{row_idx} ({m_ko}) master_restaurants.json 및 restaurants.json 즉시 반영 완료 (permit: {m_permit or '없음'})")


if __name__ == "__main__":
    main()
