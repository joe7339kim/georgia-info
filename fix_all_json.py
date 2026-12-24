# fix_all_json.py 로 저장 후 실행하거나 터미널에서 바로 실행
import os, json

for root, _, files in os.walk(r"C:\JOE\georgia-info"):
    if "node_modules" in root or ".next" in root:
        continue
    for fname in files:
        if fname in ("dining.json", "sample_data.json"):
            fpath = os.path.join(root, fname)
            with open(fpath, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, list):
                continue
            seen = set()
            counts = {}
            cleaned = []
            for item in data:
                oid = item.get("id", "unknown")
                sig = f"{oid}_{str(item.get('address', '')).strip().lower()}"
                if sig in seen:
                    continue
                seen.add(sig)
                if oid in counts:
                    counts[oid] += 1
                    item["id"] = f"{oid}-{counts[oid]}"
                else:
                    counts[oid] = 1
                cleaned.append(item)
            with open(fpath, "w", encoding="utf-8") as f:
                json.dump(cleaned, f, ensure_ascii=False, indent=2)
            print(f"✅ 정리 완료: {fpath} ({len(data)}건 -> {len(cleaned)}건)")
