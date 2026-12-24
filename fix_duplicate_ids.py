import json
import os

BASE_DIR = r"C:\JOE\georgia-info"
FILES = [
    os.path.join(BASE_DIR, "data", "dining.json"),
    os.path.join(BASE_DIR, "data", "sample_data.json"),
]

def clean_duplicates(filepath):
    if not os.path.exists(filepath):
        return
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)

    seen_exact = set()
    id_counts = {}
    cleaned = []

    for item in data:
        orig_id = item.get("id", "unknown")
        # 주소나 위생점수까지 완전히 똑같은 중복 수집 건은 제거
        address = str(item.get("address", "")).strip().lower()
        exact_sig = f"{orig_id}_{address}"
        
        if exact_sig in seen_exact:
            continue
        seen_exact.add(exact_sig)

        # ID는 같지만 다른 지점(주소가 다름)인 경우 고유 번호 부여
        if orig_id in id_counts:
            id_counts[orig_id] += 1
            item["id"] = f"{orig_id}-{id_counts[orig_id]}"
        else:
            id_counts[orig_id] = 1

        cleaned.append(item)

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(cleaned, f, ensure_ascii=False, indent=2)

    print(f"✅ {os.path.basename(filepath)} 정리 완료: {len(data)}건 -> {len(cleaned)}건")

if __name__ == "__main__":
    for path in FILES:
        clean_duplicates(path)
