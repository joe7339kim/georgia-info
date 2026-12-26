import csv
import json
import os
import re
from collections import defaultdict
from difflib import SequenceMatcher

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MASTER_CSV = os.path.join(BASE_DIR, "raw_data", "master_restaurants.csv")
REST_JSON = os.path.join(BASE_DIR, "data", "restaurants.json")

def norm_ko(s):
    return re.sub(r"[^가-힣a-z0-9]", "", str(s).lower())

def norm_en(s):
    s = re.sub(r"\(.*?\)", "", str(s).lower())
    s = re.sub(r"-(duluth|suwanee|johns creek|alpharetta|buford|norcross|doraville|atlanta)$", "", s, flags=re.I)
    return re.sub(r"[^a-z0-9]", "", s)

def main():
    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    with open(REST_JSON, "r", encoding="utf-8") as f:
        json_items = json.load(f)

    scored_cnt = sum(1 for x in json_items if "/" in str(x.get("score_or_grade", "")))
    print(f"📊 [동기화 상태] CSV: {len(rows)}행 | JSON: {len(json_items)}건 | 위생점수 확보: {scored_cnt}곳\n")

    by_num = defaultdict(list)
    by_phone = defaultdict(list)

    for idx, r in enumerate(rows, 2):
        m = re.match(r"^\s*(\d+)", str(r.get("address", "")))
        if m:
            by_num[m.group(1)].append((idx, r))
        digits = re.sub(r"\D", "", str(r.get("phone", "")))
        if len(digits) >= 7:
            by_phone[digits[-7:]].append((idx, r))

    print("=== [1] 동일 전화번호(끝 7자리) 중복 의심 ===")
    p_dups = 0
    for p7, grp in by_phone.items():
        if len(grp) > 1:
            p_dups += 1
            print(f"📞 {p7}: " + " | ".join(f"Row {i}: {x['ko_name']} ({x['address']})" for i, x in grp))
    if p_dups == 0:
        print("✅ 동일 전화번호 중복 0건")

    print("\n=== [2] 동일 번지수 내 유사 상호 중복 의심 ===")
    a_dups = 0
    for num, grp in by_num.items():
        if len(grp) > 1:
            for a in range(len(grp)):
                for b in range(a + 1, len(grp)):
                    i1, r1 = grp[a]
                    i2, r2 = grp[b]
                    k1, k2 = norm_ko(r1["ko_name"])[:3], norm_ko(r2["ko_name"])[:3]
                    e1, e2 = norm_en(r1["en_name"])[:4], norm_en(r2["en_name"])[:4]
                    if (k1 and k1 == k2) or (e1 and e1 == e2):
                        a_dups += 1
                        print(f"🏠 번지 {num}: Row {i1} [{r1['ko_name']} / {r1['en_name']}] <-> Row {i2} [{r2['ko_name']} / {r2['en_name']}]")
    if a_dups == 0:
        print("✅ 동일 번지수 중복 0건")

    print("\n=== [3] 같은 도시 내 상호명 고도 유사(85% 이상) 중복 의심 ===")
    n_dups = 0
    for a in range(len(rows)):
        for b in range(a + 1, len(rows)):
            r1, r2 = rows[a], rows[b]
            if r1.get("city", "").strip().lower() != r2.get("city", "").strip().lower():
                continue
            ne1, ne2 = norm_en(r1["en_name"]), norm_en(r2["en_name"])
            if len(ne1) >= 5 and len(ne2) >= 5:
                sim = SequenceMatcher(None, ne1, ne2).ratio()
                if sim >= 0.85:
                    n_dups += 1
                    print(f"🔤 유사도 {sim*100:.0f}% ({r1['city']}): Row {a+2} [{r1['ko_name']} / {r1['address']}] <-> Row {b+2} [{r2['ko_name']} / {r2['address']}]")
    if n_dups == 0:
        print("✅ 동일 도시 내 상호 중복 0건")

if __name__ == "__main__":
    main()
