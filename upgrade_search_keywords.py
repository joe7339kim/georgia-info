import csv
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MASTER_CSV = os.path.join(BASE_DIR, "raw_data", "master_restaurants.csv")

# 실제 보건국 등록명 기반 정밀 키워드 교정 맵
KEYWORD_OVERRIDES = {
    "죠스떡볶이 (스와니점)": "Jaws Topokki",
    "죠스 떡볶이": "Jaws Topokki",
    "비비면 둘루스": "Bibim",
    "포에트리 분식": "Poetry",
    "돈키호테(도라빌)": "Don Quixote",
    "만두아저씨(스와니 H-Mart 내)": "Mandu",
    "파라곤 골프 연습장 푸드코트": "Paragon",
    "히바치 그릴 & 뷔페": "Hibachi Grill",
    "마마스 크로우피쉬 앤드 윙": "Mama's Crawfish",
    "랍스터 하우스 스시 & 히바치": "Lobster House",
    "중국집": "Chinese",
    "중국집 2호점(스와니 아씨몰 내)": "Chinese",
    "스와니 양념치킨(구 처갓집)": "Yangnyeom",
    "서울 식당": "Seoul Restaurant",
    "영스가든": "Young's Garden",
    "풍년 떡집": "Poong Nyun",
    "종로 떡 방앗간": "Jong Ro",
    "참사랑 떡 잔치집": "Cham Sarang",
    "토담골": "To Dam Gol",
    "수원갈비": "Suwon Galbi",
    "금수강산": "Geum Su Kang San",
    "황금정 식당": "Hwang Geum Jung",
    "별미집": "Byul Mi Jip",
    "옥선식당": "Ok Sun",
    "신라 회관": "Shilla",
    "일미 식당": "Il Mi",
    "고등어 구이": "Mackerel",
    "부산 돼지국밥": "Busan",
}

def main():
    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    updated = 0
    for r in rows:
        ko = r["ko_name"].strip()
        if ko in KEYWORD_OVERRIDES:
            new_kw = KEYWORD_OVERRIDES[ko]
            if r["search_keyword"] != new_kw:
                r["search_keyword"] = new_kw
                if r["en_name"] == ko:
                    r["en_name"] = new_kw
                updated += 1

    fieldnames = ["ko_name", "en_name", "search_keyword", "city", "county", "address", "specialty", "phone"]
    with open(MASTER_CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"✅ 검색 키워드 정밀 업그레이드 완료: {updated}건 개선됨 -> {MASTER_CSV}")

if __name__ == "__main__":
    main()

