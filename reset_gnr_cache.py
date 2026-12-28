import json
import os

CAND_FILE = "raw_data/health_candidates.json"
CACHE_FILE = "raw_data/plaza_cache.json"

def main():
    if os.path.exists(CAND_FILE):
        with open(CAND_FILE, "r", encoding="utf-8") as f:
            candidates = json.load(f)
        before_cand = len(candidates)
        filtered_cand = {
            k: v for k, v in candidates.items()
            if str(v.get("county", "")).strip().lower() != "gwinnett"
        }
        with open(CAND_FILE, "w", encoding="utf-8") as f:
            json.dump(filtered_cand, f, ensure_ascii=False, indent=2)
        print(f"✅ health_candidates.json: {before_cand}곳 -> {len(filtered_cand)}곳 (Gwinnett {before_cand - len(filtered_cand)}곳 제거, GA DPH 보존)")

    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            cache = json.load(f)
        before_cache = len(cache)
        filtered_cache = {
            k: v for k, v in cache.items()
            if not str(k).startswith("GNR:")
        }
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(filtered_cache, f, ensure_ascii=False, indent=2)
        print(f"✅ plaza_cache.json: {before_cache}건 -> {len(filtered_cache)}건 (GNR 캐시 {before_cache - len(filtered_cache)}건 제거)")

if __name__ == "__main__":
    main()
