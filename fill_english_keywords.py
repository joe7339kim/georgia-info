import csv
import os
import re

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MASTER_CSV = os.path.join(BASE_DIR, "raw_data", "master_restaurants.csv")

KO_TO_EN_HINTS = {
    "아리랑": "Arirang", "비비큐": "bb.q", "충만치킨": "Choong Man", "페리카나": "Pelicana",
    "본촌": "Bonchon", "죠스": "Jaws", "장수장": "Jang Su Jang", "서라벌": "Seo Ra Beol",
    "소공동": "So Kong Dong", "뚜레쥬르": "Tous Les Jours", "파리바게뜨": "Paris Baguette",
    "파리바게트": "Paris Baguette", "하얀풍차": "White Windmill", "한신포차": "Hanshin",
    "강호동": "678", "9292": "9292", "허니피그": "Honey Pig", "기소야": "Kisoya",
    "도시스시": "Doshi", "미송": "Misong", "하루": "Haru", "강남": "Kang Nam",
    "홍콩반점": "Paik", "청담": "Chungdam", "단무지": "Dan Moo Ji", "무봉리": "Moo Bong Ri",
    "옛터": "Yet Tuh", "탐앤탐스": "Tom N Toms", "카페블루": "Cafe Blue", "카페베네": "Caffebene",
    "낙원": "Nakwon", "시온": "Zion", "스톤볼": "Stone Bowl", "컵밥": "Cupbop",
    "우마이도": "Umaido", "조선옥": "Cho Sun", "차르": "Char", "보글보글": "Bogle",
    "피노키오": "Pinocchio", "타이거": "Tiger", "국가대표": "Kukga", "맛나": "Matna",
    "장터": "Jangteo", "쉼플": "Shimple", "라꾸": "Raku", "유카": "Yuka", "이규": "Lee Kyu",
    "아지카츠": "Ajikatsu", "쿠라": "Kura", "오주리": "O Zuri", "이자가야": "O Zuri",
    "오이스트라": "Oystra", "스시모모": "Sushi Momo", "오대양": "Odaeyang", "키쿠": "Kiku",
    "사카에": "Saka-E", "코코스": "Coco", "카니하우스": "Kani House", "아오미": "Aomi",
    "스시카시": "Sushi Kashi", "모모야": "Momoya", "요시노": "Yoshino", "미토": "Mito",
    "감빠이": "Kampai", "나루": "Naru", "기린": "Kirin", "유키": "Yuki", "영차우루": "Young Chow",
    "이스트펄": "East Pearl", "만천홍": "Man Chun Hong", "옥짜장": "Ok Jjajang",
    "차이홍": "Chai Hong", "취성루": "Chui Sung Ru", "소림마라": "Sorim", "연경": "Yun Kyung",
    "베이징": "Beijing", "꼬끼오": "Kkokkio", "본본": "Bonbon", "신촌포차": "Shinchon",
    "돈돼지": "Don Dwaeji", "삼봉냉면": "Sambong", "투다리": "Tudari", "엄마밥상": "Umma",
    "동네방네": "Dongne", "두부공방": "Tofu", "이씨명가": "Lee", "나주면옥": "Naju",
    "88순두부": "88 Tofu", "원미찬방": "Wonmi", "강스테이블": "Kang", "강식당": "Kang",
    "담온": "Damon", "만두랑": "Mandurang", "카우와우": "Cow Wow", "곱창쌀롱": "Gopchang",
    "애향": "Ae Hyang", "부대찌게": "Bally", "두부마을": "Tofu", "족과의동침": "Jok",
    "이엠밥": "Em Bap", "하준농원": "Hajun", "소반": "Soban", "칠칠공": "770",
    "토푸키친": "Tofu Kitchen", "불타는곱창": "Bultaneun", "해운대": "Haeundae",
    "부뚜막": "Buttumat", "철기시대": "Iron Age", "한일관": "Han Il Kwan", "장원정": "Jang Won",
    "한밭": "Hanbat", "본가": "Bonga", "소들녘": "Sodulnyuk", "새벽집": "Saebyuk",
    "강서설렁탕": "Kangseo", "장충동": "Jangchungdong", "운암정": "Unamjung",
    "서울순두부": "Seoul Tofu", "컨펙션": "Confection", "명가원": "Myung Ga",
    "장독대": "Jang Dok", "초당": "Cho Dang", "아이언에이지": "Iron Age",
    "뚝배기": "Dduk Bae Gi", "트리스토리": "Tree Story", "엽기떡볶이": "Yup Dduk",
    "국수이야기": "Noodle Story", "헨젤": "Hansel", "서울치킨": "Seoul Chikin",
    "비빔밥": "Bibimbab", "땡큐치킨": "Thank U Chicken", "브레이커스": "Breakers",
    "모짜르트": "Mozart", "모차르트": "Mozart", "황소곱창": "Hwangso", "오뚜기": "Ottogi",
    "오라오라": "Ora Ora", "도쿄베이": "Tokyo Bay", "그랜드부페": "Grand Buffet",
    "히바치": "Hibachi", "비비면": "Bibimyeon", "포에트리": "Poetry", "돈키호테": "Don Quixote",
    "만두아저씨": "Mandu", "파라곤": "Paragon", "윙앤버거": "Wing & Burger",
    "사라도넛": "Sara Donut", "마마스": "Mama", "캡틴루이": "Captain Loui",
    "포하우스": "Pho House", "왓더포": "What The Pho", "롤앤포": "Roll & Pho",
    "히카리": "Hikari", "해피스모": "Happy Sumo", "스시요코": "Sushi Yoko",
    "스시매니아": "Sushi Mania", "와사비": "Wasabi", "쇼건": "Shogun", "아사히": "Asahi",
    "니코니코": "Niko Niko", "랍스터": "Lobster", "중국집": "Chinese", "금불": "Golden Buddha",
    "골든부다": "Golden Buddha", "밍스": "Ming", "루비차이나": "Ruby China",
    "양념치킨": "Chicken", "99치킨": "99 Chicken", "빅시스터즈": "Big Sisters",
    "케이팩토리": "K Factory", "k팩토리": "K Factory", "부산돼지국밥": "Busan",
    "곰샤브": "Gom Shabu", "한국관": "Korea House", "고등어구이": "Mackerel",
    "쉐프제이케이": "Chef JK", "금수강산": "Geumsu", "토담골": "Todamgol",
    "수원갈비": "Suwon", "영스가든": "Young", "별미집": "Byulmi", "황금정": "Hwanggeum",
    "서울식당": "Seoul", "서울하우스": "Seoul House", "옥선식당": "Oksun",
    "신라회관": "Shilla", "일미식당": "Ilmi", "크레페": "Crepe", "코너카페": "Corner Cafe",
    "글램": "Glam", "카루젤": "Carousel", "카페리도": "Cafe Lido", "쎄시봉": "Cest Si Bon",
    "왕대포": "Wang Daepo", "서울의달": "Seoul", "탑클라우드": "Top Cloud",
    "해와달": "Sun & Moon", "더베이크": "The Bake", "덕아웃": "Dugout",
    "별대포": "Byul Daepo", "미사리": "Misari", "레드트레인": "Red Train",
    "도레미": "Doremi", "단성사": "Dansungsa", "아르테": "Arte 3", "오렌지커피": "Orange Coffee",
    "커피바이핸드": "Coffee By Hand", "세븐커피": "Seven Coffee", "디바인커피": "Divine Coffee",
    "풍년떡집": "Poongnyun", "종로떡": "Jongro", "참사랑": "Chamsarang",
    "js키친": "JS Kitchen", "반찬집": "Banchan", "더파티": "The Party",
    "엄마찬스": "Umma Chance", "진고개": "Jingogae", "쉐프장": "Chef Jang",
    "청기와": "Chung Gi Wa", "스위트헛": "Sweet Hut", "빈센트": "Vincent",
    "치즈케익": "Cheesecake"
}

def main():
    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    filled = 0
    for r in rows:
        if r["search_keyword"].strip():
            continue

        ko = r["ko_name"].strip()
        en = r["en_name"].strip()

        # 1. en_name이 이미 영문이면 그대로 활용
        if en and not re.search(r"[가-힣]", en):
            clean_en = re.sub(r"\([^)]*\)", "", en).strip()
            if len(clean_en) >= 3:
                r["search_keyword"] = clean_en
                filled += 1
                continue

        # 2. 한영 힌트 사전 매칭
        compact = re.sub(r"\s+", "", ko.lower())
        for k, v in KO_TO_EN_HINTS.items():
            if k in compact:
                r["search_keyword"] = v
                if r["en_name"] == ko:
                    r["en_name"] = v
                filled += 1
                break

    fieldnames = ["ko_name", "en_name", "search_keyword", "city", "county", "address", "specialty", "phone"]
    with open(MASTER_CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    total_kw = sum(1 for r in rows if r["search_keyword"].strip())
    print(f"✅ 영문 검색어 보강 완료! 신규 채움: {filled}건 (전체 {len(rows)}곳 중 {total_kw}곳 검색어 보유)")

if __name__ == "__main__":
    main()
