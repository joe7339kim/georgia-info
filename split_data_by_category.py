import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SAMPLE_PATH = os.path.join(BASE_DIR, "sample_data.json")
DATA_DIR = os.path.join(BASE_DIR, "data")

def main():
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(SAMPLE_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    buckets = {
        "restaurant": [],
        "hospital": [],
        "school": [],
    }

    for item in data:
        cat = item.get("category", "")
        if cat in buckets:
            buckets[cat].append(item)

    with open(os.path.join(DATA_DIR, "restaurants.json"), "w", encoding="utf-8") as f:
        json.dump(buckets["restaurant"], f, ensure_ascii=False, indent=2)
    with open(os.path.join(DATA_DIR, "hospitals.json"), "w", encoding="utf-8") as f:
        json.dump(buckets["hospital"], f, ensure_ascii=False, indent=2)
    with open(os.path.join(DATA_DIR, "schools.json"), "w", encoding="utf-8") as f:
        json.dump(buckets["school"], f, ensure_ascii=False, indent=2)

    print("✅ 카테고리별 JSON 분리 완료:")
    print(f"  - data/restaurants.json : {len(buckets['restaurant'])}건")
    print(f"  - data/hospitals.json   : {len(buckets['hospital'])}건")
    print(f"  - data/schools.json     : {len(buckets['school'])}건")

if __name__ == "__main__":
    main()
