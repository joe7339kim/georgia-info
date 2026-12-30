import json
import re
import urllib.request

REST_FILE = "data/restaurants.json"
HIST_FILE = "data/inspection_history.json"
GNR_HOME = "https://" + "inspections.myhealthdepartment" + ".com/gwinnett-ga"

with open(REST_FILE, encoding="utf-8") as f:
    rows = json.load(f)

with open(HIST_FILE, encoding="utf-8") as f:
    history = json.load(f)

UUID_RE = re.compile(r"^[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}$")

mismatched_ids = []
invalid_format_ids = []

for r in rows:
    if r.get("county") != "Gwinnett":
        continue
    pid = str(r.get("permit_number") or "").strip()
    if not pid or pid.startswith("GDA-"):
        continue

    # 1. UUID 형식이 아닌 잘못된 값("129-130", "234-235" 등) 탐지
    if not UUID_RE.match(pid):
        invalid_format_ids.append((r["id"], r["ko_name"], pid))
        r["permit_number"] = ""
        r["report_url"] = GNR_HOME
        continue

    # 2. 실제 귀넷 보건국 URL 호출하여 상호명·번지수 대조
    url = f"{GNR_HOME}/permit/?permitID={pid.lower()}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        html = urllib.request.urlopen(req, timeout=8).read().decode("utf-8", "ignore")
        plain = re.sub(r"<[^>]+>", " ", html).upper()

        addr_num_m = re.match(r"^\d+", str(r.get("address", "")).strip())
        addr_num = addr_num_m.group(0) if addr_num_m else ""
        en_first = re.split(r"[\s&'-]+", str(r.get("health_exact_name") or r.get("en_name") or "").upper())[0]

        addr_ok = (not addr_num) or (addr_num in plain)
        name_ok = (len(en_first) < 3) or (en_first in plain)

        if not (addr_ok and name_ok):
            mismatched_ids.append((r["id"], r["ko_name"], r["en_name"], r["address"], pid))
            print(f"❌ 오매칭 발견: {r['id']} | {r['ko_name']} ({r['address']}) -> {pid}")
            r["permit_number"] = ""
            r["report_url"] = GNR_HOME
            if r["id"] in history and len(history[r["id"]]) <= 1:
                del history[r["id"]]
                r["inspection_count"] = 0
    except Exception as e:
        print(f"⚠️ 조회 오류 ({r['id']}): {e}")

print(f"\n📌 비UUID 잘못된 포맷 초기화: {len(invalid_format_ids)}건 -> {invalid_format_ids}")
print(f"📌 타 업소 UUID 오매칭 초기화: {len(mismatched_ids)}건")

with open(REST_FILE, "w", encoding="utf-8") as f:
    json.dump(rows, f, ensure_ascii=False, indent=2)

with open(HIST_FILE, "w", encoding="utf-8") as f:
    json.dump(history, f, ensure_ascii=False, indent=2)

print("✅ data/restaurants.json 및 data/inspection_history.json 정리 완료!")
