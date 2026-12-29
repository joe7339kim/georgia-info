import json
import re

with open("raw_data/krud_sitemap_index.json", encoding="utf-8") as f:
    s = json.load(f)
with open("raw_data/master_restaurants.json", encoding="utf-8") as f:
    d = json.load(f)

all_s = [it["slug"] for v in s.values() for it in v]
n4 = {"gwinnett", "fulton", "dekalb", "forsyth"}

STREET_SUFFIXES = {
    "rd", "road", "st", "street", "blvd", "boulevard", "ave", "avenue",
    "hwy", "highway", "pkwy", "parkway", "dr", "drive", "ln", "lane", "way", "cir", "ct", "pl",
    "nw", "ne", "sw", "se", "n", "s", "e", "w"
}

def extract_num_street(addr):
    m = re.match(r"^\s*(\d+)\s+([A-Za-z0-9\s.-]+)", str(addr or ""))
    if not m:
        return "", ""
    num = m.group(1)
    words = [w.lower() for w in re.findall(r"[A-Za-z]+", m.group(2)) if w.lower() not in STREET_SUFFIXES and len(w) >= 3]
    return num, (words[0] if words else "")

targets = [
    r for r in d
    if r.get("verification_status") == "target"
    and not r.get("health_exact_name")
    and r.get("regulator") != "GDA"
    and r.get("county", "").lower() not in n4
]

print(f"=== 외곽 지역(DPH) 미매칭 {len(targets)}곳 Sitemap 동일건물 스캔 ===\n")
for r in targets:
    num, street = extract_num_street(r.get("address", ""))
    hits = [x for x in all_s if num and street and re.search(rf"(?:^|-){num}(?:-|$)", x) and street in x]
    if hits:
        print(f"#{r['master_index']:03d} | {r['ko_name']} ({r['en_name']}) | {r['address']} =>")
        for h in hits[:8]:
            print("   -", h)
    else:
        print(f"#{r['master_index']:03d} | {r['ko_name']} ({r['en_name']}) | {r['address']} => (Sitemap 0건)")
