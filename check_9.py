import json
import re

with open("raw_data/krud_sitemap_index.json", encoding="utf-8") as f:
    s = json.load(f)
with open("raw_data/master_restaurants.json", encoding="utf-8") as f:
    d = json.load(f)

ids = {170, 253, 351, 352, 354, 360, 389, 397, 441}
all_s = [it["slug"] for v in s.values() for it in v]

for r in d:
    if r["master_index"] in ids:
        m = re.match(r"^\d+", r["address"])
        num = m.group(0) if m else ""
        hits = [x for x in all_s if num and re.search(rf"(?:^|-){num}(?:-|$)", x)]
        print(f"#{r['master_index']} {r['ko_name']} ({r['address']}) =>")
        for h in hits[:15]:
            print("   -", h)
