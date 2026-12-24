import json
import os
import re
import time
import urllib.parse
import requests
from bs4 import BeautifulSoup

SAMPLE_PATH = r"C:\JOE\georgia-info\sample_data.json"

# 한글 상호에서 영문 검색 키워드 추출용 보조 사전
KO_TO_EN_HINTS = {
    "아리랑": "Arirang", "비비큐": "bb.q", "충만치킨": "Choong Man", "페리카나": "Pelicana",
    "본촌": "Bonchon", "죠스": "Jaws", "장수장": "Jang Su Jang", "서라벌": "Seo Ra Beol",
    "소공동": "So Kong Dong", "뚜레쥬르": "Tous Les Jours", "파리바게뜨": "Paris Baguette",
    "하얀풍차": "White Windmill", "한신포차": "Hanshin", "강호동": "678", "9292": "9292",
    "허니피그": "Honey Pig", "기소야": "Kisoya", "도시스시": "Doshi", "미송": "Misong",
    "하루": "Haru", "강남": "Kang Nam", "홍콩반점": "Paik", "청담": "Chungdam",
    "단무지": "Dan Moo Ji", "무봉리": "Moo Bong Ri", "옛터": "Yet Tuh", "탐앤탐스": "Tom N Toms",
    "카페블루": "Cafe Blue", "카페베네": "Caffebene", "낙원": "Nakwon", "시온": "Zion"
}

def get_search_terms(item):
    en = item.get("en_name", "")
    ko = item.get("ko_name", "")
    terms = []
    # 영문 알파벳이 이미 포함되어 있으면 우선 사용
    en_only = re.sub(r"[^A-Za-z0-9\s&'-]", " ", en).strip()
    if len(en_only) >= 3:
        terms.append(en_only)
    # 한글 키워드 매핑에서 영문 검색어 추출
    for k, v in KO_TO_EN_HINTS.items():
        if k in ko and v not in terms:
            terms.append(v)
    return terms

def query_ga_dph(keyword, city):
    url = "https://healthinspections.us"
    params = {"keyword": keyword, "city": city}
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    try:
        res = requests.get(url, params=params, headers=headers, timeout=10)
        if res.status_code == 200:
            soup = BeautifulSoup(res.text, "html.parser")
            text = soup.get_text(" ", strip=True)
            # 점수 패턴 탐색 (예: Score: 96 또는 96 / A)
            m = re.search(r"Score[:\s]+(\d{2,3})", text, re.IGNORECASE)
            if m:
                score = int(m.group(1))
                grade = "A" if score >= 90 else ("B" if score >= 80 else "C")
                date_m = re.search(r"(\d{2}/\d{2}/\d{4})", text)
                insp_date = date_m.group(1) if date_m else "2026"
                return score, grade, insp_date
    except Exception:
        pass
    return None, None, None

def main():
    with open(SAMPLE_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    updated = 0
    for item in data:
        if item.get("category") != "restaurant":
            continue
        cur_score = str(item.get("score_or_grade", ""))
        if any(c.isdigit() for c in cur_score):
            continue

        city = item.get("city", "")
        terms = get_search_terms(item)
        if not terms:
            continue

        for term in terms:
            score, grade, insp_date = query_ga_dph(term, city)
            if score:
                item["score_or_grade"] = f"{score}점 · {grade}등급"
                item["score_or_grade_en"] = f"Score {score} · Grade {grade}"
                item["status_color"] = "green" if score >= 90 else ("yellow" if score >= 80 else "red")
                item["updated_date"] = insp_date
                if isinstance(item.get("dining_metrics"), dict):
                    item["dining_metrics"]["history"] = f"최근 위생검사 {score}점 ({grade}등급)"
                    item["dining_metrics_en"]["history"] = f"Latest Inspection: {score} (Grade {grade})"
                updated += 1
                print(f"✅ 점수 반영: [{city}] {item['ko_name']} -> {score}점 ({grade}등급)")
                break
            time.sleep(0.8)

    with open(SAMPLE_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"\n🎉 완료! 총 {updated}곳의 실제 보건국 위생점수가 업데이트되었습니다.")

if __name__ == "__main__":
    main()
