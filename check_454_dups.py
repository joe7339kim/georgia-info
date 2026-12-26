import csv
import re
from sync_all_restaurants import extract_num, MASTER_CSV

with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))

old_rows = rows[:401]
new_rows = rows[401:]

phones = {}
for i, r in enumerate(rows):
    digits = re.sub(r"\D", "", r.get("phone", ""))
    if len(digits) >= 7:
        p7 = digits[-7:]
        phones.setdefault(p7, []).append((i + 2, r["ko_name"], r["en_name"], r["address"]))

print("=== [1] 전화번호(끝 7자리) 중복 목록 ===")
p_dups = 0
for p7, items in phones.items():
    if len(items) > 1:
        p_dups += 1
        print(f"📞 {p7}: {items}")
if p_dups == 0:
    print("✅ 전화번호 중복 0건")

print("\n=== [2] 신규 53곳과 기존 401곳 동일 번지수 목록 ===")
for nr in new_rows:
    n_num = extract_num(nr.get("address", ""))
    if not n_num:
        continue
    same_old = [
        f"{o['ko_name']} ({o['en_name']})"
        for o in old_rows
        if extract_num(o.get("address", "")) == n_num
    ]
    if same_old:
        print(f"🏠 번지 {n_num} | 신규 [{nr['ko_name']} / {nr['en_name']}] <-> 기존: {same_old}")
