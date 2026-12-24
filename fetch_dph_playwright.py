import json
import os
import re
from playwright.sync_api import sync_playwright

SAMPLE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sample_data.json")

KO_TO_EN_HINTS = {
    "아리랑": "Arirang", "비비큐": "bb.q", "충만치킨": "Choong Man", "페리카나": "Pelicana",
    "본촌": "Bonchon", "죠스": "Jaws", "장수장": "Jang Su Jang", "서라벌": "Seo Ra Beol",
    "소공동": "So Kong Dong", "뚜레쥬르": "Tous Les Jours", "파리바게뜨": "Paris Baguette",
    "하얀풍차": "White Windmill", "한신포차": "Hanshin", "강호동": "678", "9292": "9292",
    "허니피그": "Honey Pig", "기소야": "Kisoya", "도시스시": "Doshi", "미송": "Misong",
    "하루": "Haru", "강남": "Kang Nam", "홍콩반점": "Paik", "청담": "Chungdam",
    "단무지": "Dan Moo Ji", "무봉리": "Moo Bong Ri", "옛터": "Yet Tuh", "탐앤탐스": "Tom N Toms",
    "카페블루": "Cafe Blue", "카페베네": "Caffebene", "낙원": "Nakwon", "시온": "Zion",
    "스톤볼": "Stone Bowl", "컵밥": "Cupbop", "우마이도": "Umaido", "조선옥": "Cho Sun",
    "만나": "Manna", "차르": "Char", "보글보글": "Bogle", "피노키오": "Pinocchio",
    "타이거": "Tiger", "국가대표": "Kukga", "맛나": "Matna", "장터": "Jangteo",
    "쉼플": "Shimple", "라꾸": "Raku", "유카": "Yuka", "이규": "Lee Kyu",
    "아지카츠": "Ajikatsu", "쿠라": "Kura", "오주리": "O Zuri", "오이스트라": "Oystra",
    "스시모모": "Sushi Momo", "오대양": "Odaeyang", "키쿠": "Kiku", "사카에": "Saka-E",
    "코코스": "Coco", "카니하우스": "Kani House", "아오미": "Aomi", "스시카시": "Sushi Kashi",
    "모모야": "Momoya", "요시노": "Yoshino", "미토": "Mito", "감빠이": "Kampai",
    "나루": "Naru", "기린": "Kirin", "유키": "Yuki", "영차우루": "Young Chow",
    "이스트펄": "East Pearl", "만천홍": "Man Chun Hong", "옥짜장": "Ok Jjajang",
    "차이홍": "Chai Hong", "취성루": "Chui Sung Ru", "소림마라": "Sorim",
    "연경": "Yun Kyung", "베이징": "Beijing", "꼬끼오": "Kkokkio", "본본": "Bonbon",
    "신촌포차": "Shinchon", "돈돼지": "Don Dwaeji", "삼봉냉면": "Sambong", "투다리": "Tudari",
    "엄마밥상": "Umma", "동네방네": "Dongne", "두부공방": "Tofu", "이씨명가": "Lee",
    "나주면옥": "Naju", "88순두부": "88 Tofu", "원미찬방": "Wonmi", "오장동": "Ojangdong",
    "강스테이블": "Kang", "강식당": "Kang", "담온": "Damon", "만두랑": "Mandurang",
    "카우와우": "Cow Wow", "곱창쌀롱": "Gopchang", "애향": "Ae Hyang", "부대찌게": "Bally",
    "두부마을": "Tofu", "족과의동침": "Jok", "이엠밥": "Em Bap", "하준농원": "Hajun",
    "소반": "Soban", "칠칠공": "770", "토푸키친": "Tofu Kitchen", "불타는곱창": "Bultaneun",
    "해운대": "Haeundae", "부뚜막": "Buttumat", "철기시대": "Iron Age", "한일관": "Han Il Kwan",
    "장원정": "Jang Won", "한밭": "Hanbat", "본가": "Bonga", "소들녘": "Sodulnyuk",
    "새벽집": "Saebyuk", "강서설렁탕": "Kangseo", "장충동": "Jangchungdong",
    "운암정": "Unamjung", "서울순두부": "Seoul Tofu", "컨펙션": "Confection",
    "명가원": "Myung Ga", "장독대": "Jang Dok", "초당": "Cho Dang", "대박": "Dae Bak",
    "아이언에이지": "Iron Age", "뚝배기": "Dduk Bae Gi", "트리스토리": "Tree Story",
    "엽기떡볶이": "Yup Dduk", "국수이야기": "Noodle Story", "헨젤": "Hansel",
    "서울치킨": "Seoul Chikin", "골목대장": "Golmok", "비빔밥": "Bibimbab",
    "땡큐치킨": "Thank U Chicken", "브레이커스": "Breakers", "설빙": "Sulbing",
    "공차": "Gong Cha", "타이거슈가": "Tiger Sugar", "모짜르트": "Mozart",
    "신라": "Shilla", "백정": "678", "불고기": "Bulgogi", "갈비": "Galbi",
    "순두부": "Tofu", "설렁탕": "Sul Lung Tang", "감자탕": "Gamjatang",
    "보쌈": "Bossam", "족발": "Jokbal", "냉면": "Naengmyeon", "칼국수": "Kalguksu",
    "김밥": "Kimbap", "떡볶이": "Tteokbokki", "분식": "Bunsik", "포차": "Pocha",
    "삼겹살": "BBQ", "막창": "Makchang", "곱창": "Gopchang", "치킨": "Chicken"
}

CHO = ["g","kk","n","d","tt","r","m","b","pp","s","ss","","j","jj","ch","k","t","p","h"]
JUNG = ["a","ae","ya","yae","eo","e","yeo","ye","o","wa","wae","oe","yo","u","wo","we","wi","yu","eu","ui","i"]
JONG = ["","k","k","k","n","n","n","t","l","l","l","l","l","l","l","l","m","p","p","t","t","ng","t","t","k","t","p","h"]

def romanize_korean(text):
    res = []
    for ch in text:
        code = ord(ch)
        if 0xAC00 <= code <= 0xD7A3:
            idx = code - 0xAC00
            c = idx // 588
            j = (idx % 588) // 28
            t = idx % 28
            res.append(CHO[c] + JUNG[j] + JONG[t])
        elif ch.isalnum() or ch == " ":
            res.append(ch)
    return "".join(res).strip()

def get_search_terms(item):
    en = item.get("en_name", "")
    ko = item.get("ko_name", "")
    ko_clean = re.sub(r"\(.*?\)", "", ko).strip()
    terms = []

    en_only = re.sub(r"[^A-Za-z0-9\s&'-]", " ", en).strip()
    if len(en_only) >= 3:
        terms.append(en_only)

    for k, v in KO_TO_EN_HINTS.items():
        if k in ko_clean and v not in terms:
            terms.append(v)

    if not terms and ko_clean:
        first_word = ko_clean.split()[0]
        rom = romanize_korean(first_word)
        if len(rom) >= 3:
            terms.append(rom.capitalize())

    return terms[:2]

import sys
from datetime import datetime, timedelta

def has_numeric_score(item):
    return bool(re.search(r"\d{2,3}", str(item.get("score_or_grade", ""))))

def parse_item_date(date_str):
    s = str(date_str or "").strip()
    for fmt in ("%B %d, %Y", "%m-%d-%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return None

def main():
    only_new = "--only-new" in sys.argv
    only_today = "--today" in sys.argv
    only_week = "--week" in sys.argv

    now = datetime.now()
    today_str = now.strftime("%B %d, %Y")
    week_cutoff = now - timedelta(days=7)

    with open(SAMPLE_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    restaurants = [item for item in data if item.get("category") == "restaurant"]

    if only_today:
        targets = [item for item in restaurants if item.get("updated_date") == today_str]
        mode_label = f"오늘({today_str}) 등록·수정된 식당"
    elif only_week:
        targets = [
            item for item in restaurants
            if (dt := parse_item_date(item.get("updated_date"))) and dt >= week_cutoff
        ]
        mode_label = "이번 주(최근 7일) 등록·수정된 식당"
    elif only_new:
        targets = [item for item in restaurants if not has_numeric_score(item)]
        mode_label = "위생점수 미등록(DPH 조회) 식당"
    else:
        targets = restaurants
        mode_label = "전체 식당"

    print(f"🔍 {mode_label} {len(targets)}곳 조지아 보건부(GA DPH) 최신 위생점수 갱신 시작...")
    if not targets:
        print("✅ 조회할 대상 식당이 없습니다.")
        return

    updated = 0
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(ignore_https_errors=True)
        page = context.new_page()

        url = "https://" + "ga.healthinspections" + ".us/stateofgeorgia/"
        page.goto(url, timeout=30000, wait_until="networkidle")
        page.wait_for_timeout(1500)

        for idx, item in enumerate(targets, 1):
            city = item.get("city", "")
            terms = get_search_terms(item)
            if not terms:
                continue

            matched_in_turn = False
            for term in terms:
                try:
                    search_input = page.get_by_placeholder("Name or zip code of establishment")
                    search_input.fill("")
                    search_input.fill(term)
                    search_input.press("Enter")
                    page.wait_for_timeout(2000)

                    body_text = page.inner_text("body")
                    blocks = body_text.split("Last Inspection Score:")
                    for b_idx in range(len(blocks) - 1):
                        header_part = blocks[b_idx][-300:]
                        score_part = blocks[b_idx + 1][:120]

                        if city.lower() in header_part.lower():
                            m_score = re.search(r"^\s*(\d{2,3})", score_part)
                            if m_score:
                                score = int(m_score.group(1))
                                if 50 <= score <= 100:
                                    grade = "A" if score >= 90 else ("B" if score >= 80 else "C")
                                    m_date = re.search(r"Last Inspection Date:\s*([\d-]+)", score_part)
                                    insp_date = m_date.group(1) if m_date else "2026"

                                    item["score_or_grade"] = f"{score}점 · {grade}등급"
                                    item["score_or_grade_en"] = f"Score {score} · Grade {grade}"
                                    item["status_color"] = "green" if score >= 90 else ("yellow" if score >= 80 else "red")
                                    item["updated_date"] = insp_date
                                    if isinstance(item.get("dining_metrics"), dict):
                                        item["dining_metrics"]["history"] = f"최근 위생검사 {score}점 ({grade}등급)"
                                        item["dining_metrics_en"]["history"] = f"Latest Inspection: {score} (Grade {grade})"
                                    updated += 1
                                    matched_in_turn = True

                                    # 매 건 매칭 즉시 실시간 저장
                                    with open(SAMPLE_PATH, "w", encoding="utf-8") as f:
                                        json.dump(data, f, ensure_ascii=False, indent=2)

                                    print(f"[{idx}/{len(targets)}] ✅ {item['ko_name']} ({city}) -> {score}점 ({grade}등급) [{insp_date}] (저장됨)")
                                    break
                    if matched_in_turn:
                        break
                except Exception as e:
                    if idx == 1:
                        print(f"⚠️ 조회 참고: {e}")

        browser.close()

    print(f"\n🎉 완료! 총 {updated}곳의 최신 보건국 위생점수가 갱신되었습니다.")

if __name__ == "__main__":
    main()

