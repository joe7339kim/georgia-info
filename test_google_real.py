import json
import os
import re
import sys
import urllib.parse
import urllib.request

# SerpApi 대시보드에서 복사한 무료 API 키 입력
API_KEY = os.environ.get("SERPAPI_KEY", "9e11fce4d7b5c9332b78a961ea50dc67e13fefd57c78907fb9e6cd6aa691fa33")


def extract_address_parts(raw_addr: str):
    s = str(raw_addr or "")
    zip_m = re.search(r"\b(\d{5})(?:-\d{4})?\b", s)
    num_m = re.match(r"^\s*(\d+)\b", s)
    return (
        zip_m.group(1) if zip_m else "",
        num_m.group(1) if num_m else "",
    )


def search_serpapi_maps(query: str, api_key: str):
    host = "serpapi" + ".com"
    params = urllib.parse.urlencode({
        "engine": "google_maps",
        "q": query,
        "type": "search",
        "hl": "en",
        "gl": "us",
        "api_key": api_key,
    })
    url = f"https://{host}/search.json?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": "GeorgiaInfoTest/1.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def run_google_test(target_id: str = "dph-rest-suwanee-016"):
    if not API_KEY or "여기에_" in API_KEY:
        print("❌ 먼저 SerpApi에서 받은 무료 API 키를 입력해 주세요.")
        return

    with open("data/restaurants.json", encoding="utf-8") as f:
        restaurants = json.load(f)

    target = next((r for r in restaurants if r.get("id") == target_id), None)
    if not target:
        print(f"❌ ID '{target_id}' 업소를 찾을 수 없습니다.")
        return

    raw_addr = target.get("address", "")
    expected_zip, expected_num = extract_address_parts(raw_addr)
    ko_name = target.get("ko_name", "")
    en_name = target.get("en_name", "")
    exact_name = target.get("health_exact_name") or en_name

    query = f"{en_name} {raw_addr}"

    print("============================================================")
    print(f"🔎 [실제 Google Maps 데이터 테스트] ({target['id']})")
    print(f"  · 기준 상호 : {ko_name} / {en_name} (공식: {exact_name})")
    print(f"  · 기준 주소 : {raw_addr}")
    print(f"  · 전송 쿼리 : {query}")
    print("============================================================")

    data = search_serpapi_maps(query, API_KEY)

    # 단일 장소로 바로 매칭된 경우(place_results)와 목록(local_results) 모두 처리
    candidates = []
    if isinstance(data.get("place_results"), dict):
        candidates.append(data["place_results"])
    if isinstance(data.get("local_results"), list):
        candidates.extend(data["local_results"])

    if not candidates:
        print("⚠️ 검색 결과가 없습니다.")
        return

    for idx, p in enumerate(candidates[:3], 1):
        title = p.get("title", "")
        address = p.get("address", "")
        rating = p.get("rating")
        reviews = p.get("reviews")
        place_id = p.get("place_id", "")

        zip_ok = bool(expected_zip and expected_zip in address)
        num_ok = bool(expected_num and re.search(rf"\b{re.escape(expected_num)}\b", address))
        passed = zip_ok and num_ok

        print(f"\n  [구글 결과 #{idx}] {'✅ 주소·우편번호 정밀 매칭 성공!' if passed else '⚠️ 후보 위치'}")
        print(f"  · 구글 상호명 : {title}")
        print(f"  · 구글 주소   : {address}")
        print(f"  · 구글 평점   : ★ {rating} (리뷰 {reviews}개)")
        print(f"  · Place ID    : {place_id}")
        print(f"  · 검증 상세   : 번지수({expected_num}) 일치={num_ok} | 우편번호({expected_zip}) 일치={zip_ok}")


if __name__ == "__main__":
    rest_id = sys.argv[1] if len(sys.argv) > 1 else "dph-rest-suwanee-016"
    run_google_test(rest_id)
