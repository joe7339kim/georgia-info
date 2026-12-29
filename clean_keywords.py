import json
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
MASTER_PATH = BASE_DIR / "raw_data" / "master_restaurants.json"

# 한글 전용 상호 -> 보건국 검색용 영문 키워드 매핑 사전
KO_TO_EN_MAP = {
    "쉐프 챙스 아시안 그릴": "Chef Chang",
    "씨씨스 플레이스": "CC's Place",
    "오믈렛 하우스": "Omelet House",
    "데이비드 크랩 하우스": "David's Crab House",
    "피터즈 시푸드 앤 크랩 하우스": "Peter's Seafood",
    "체프 리스 페킹 레스토랑": "Chef Lee's Peking",
    "조지아 서브 & 델리": "Georgia Sub",
    "아메리칸 델리": "American Deli",
    "왓슨즈 크랩 하우스": "Watson's Crab House",
    "진 월남국수 & 스시": "Jin",
    "마쮸시제 일식집": "Matsuzushi",
    "미카타": "Mikata",
    "사바나 젠틀맨": "Gentlemen",
    "피콕 라운지": "Peacock Lounge",
    "만다린 카페": "Mandarin Cafe",
}

def clean_search_keyword(item: dict) -> str:
    ko = (item.get("ko_name") or "").strip()
    kw = (item.get("search_keyword") or item.get("en_name") or "").strip()

    # 1. 한글 전용 매핑 사전에 있는 경우 우선 적용
    if ko in KO_TO_EN_MAP:
        return KO_TO_EN_MAP[ko]

    # 2. 괄호 및 내부 텍스트 제거: "Pho & Hibachi (아씨 후드코트)" -> "Pho & Hibachi"
    kw = re.sub(r"\([^)]*\)", "", kw).strip()

    # 3. 대시(-) 뒤의 지점명/도시명 제거: "GOP CHANG ON FIRE – Suwanee" -> "GOP CHANG ON FIRE"
    kw = re.split(r"\s+[-–—]\s+", kw)[0].strip()

    # 4. 남아있는 한글 및 불필요한 특수문자 제거
    kw = re.sub(r"[가-힣]+", "", kw).strip()
    kw = re.sub(r"\s{2,}", " ", kw)

    # 5. 검색 성공률을 높이기 위해 4단어 이상 긴 상호는 앞 2~3단어 핵심어로 축약
    words = kw.split()
    if len(words) >= 4:
        kw = " ".join(words[:2])

    return kw

def main():
    with open(MASTER_PATH, "r", encoding="utf-8") as f:
        records = json.load(f)

    updated_count = 0
    for r in records:
        if r.get("verification_status") != "target":
            continue
        old_kw = r.get("search_keyword", "")
        new_kw = clean_search_keyword(r)
        if new_kw and new_kw != old_kw:
            r["search_keyword"] = new_kw
            updated_count += 1
            print(f"[#{r['master_index']:03d}] {r['ko_name']}: '{old_kw}' -> '{new_kw}'")

    with open(MASTER_PATH, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)

    print(f"\n총 {updated_count}개 업소의 search_keyword 정제 완료!")

if __name__ == "__main__":
    main()
