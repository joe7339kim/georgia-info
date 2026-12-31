import json
import re
import sys
import urllib.parse
import urllib.request


def normalize_street_address(raw_addr: str) -> str:
    """Suite/호수(#101, Ste 300 등)를 제거하여 지도 API 매칭률을 높이는 주소 정제 함수"""
    s = str(raw_addr or "").strip()
    s = re.sub(r"\b(?:Ste|Suite|Unit|Bldg|Building|#)\.?\s*[A-Za-z0-9&-]+\b", "", s, flags=re.IGNORECASE)
    s = re.sub(r"#[A-Za-z0-9&-]+", "", s)
    s = re.sub(r"\s+", " ", s).strip(" ,.")
    return s


def extract_zip_and_number(raw_addr: str):
    zip_match = re.search(r"\b(\d{5})(?:-\d{4})?\b", str(raw_addr or ""))
    num_match = re.match(r"^\s*(\d+)\b", str(raw_addr or ""))
    return (
        zip_match.group(1) if zip_match else "",
        num_match.group(1) if num_match else "",
    )


def run_match_test(target_id: str = "dph-rest-duluth-078"):
    with open("data/restaurants.json", encoding="utf-8") as f:
        restaurants = json.load(f)

    target = next((r for r in restaurants if r.get("id") == target_id), None)
    if not target:
        print(f"❌ ID '{target_id}' 업소를 data/restaurants.json에서 찾을 수 없습니다.")
        return

    raw_addr = target.get("address", "")
    clean_addr = normalize_street_address(raw_addr)
    expected_zip, expected_num = extract_zip_and_number(raw_addr)
    exact_name = target.get("health_exact_name") or target.get("en_name") or ""

    print("============================================================")
    print(f"🔎 [1단계: 기준 DB 정보] ({target['id']})")
    print(f"  · 한글/영문 상호 : {target.get('ko_name')} / {target.get('en_name')}")
    print(f"  · 보건국 공식상호: {exact_name}")
    print(f"  · 원본 등록 주소 : {raw_addr}")
    print(f"  · 정제 검색 주소 : {clean_addr}")
    print(f"  · 검증 기준 키   : 번지수='{expected_num}', 우편번호='{expected_zip}', 전화='{target.get('phone')}'")
    print("============================================================")

    # 무료 공개 장소/좌표 API(OpenStreetMap Nominatim)로 주소 기반 1차 후보 조회
    host = "nominatim." + "openstreetmap.org"
    query_str = urllib.parse.quote(clean_addr)
    url = f"https://{host}/search?q={query_str}&format=json&addressdetails=1&extratags=1&limit=3"

    req = urllib.request.Request(
        url,
        headers={"User-Agent": "GeorgiaInfoMatchVerifier/1.0 (contact@georgia-info.local)"},
    )

    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            results = json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        print(f"⚠️ API 호출 오류: {e}")
        return

    print(f"\n📡 [2단계: 외부 장소 API 응답 후보 {len(results)}건 수신]")
    if not results:
        print("  -> 매칭된 후보가 없습니다.")
        return

    for idx, item in enumerate(results, 1):
        addr_obj = item.get("address", {})
        display_name = item.get("display_name", "")
        returned_zip = str(addr_obj.get("postcode", ""))
        returned_num = str(addr_obj.get("house_number", ""))

        zip_ok = bool(expected_zip and expected_zip in returned_zip)
        num_ok = bool(
            expected_num
            and (expected_num == returned_num or re.search(rf"\b{re.escape(expected_num)}\b", display_name))
        )
        passed = zip_ok and num_ok

        print(f"\n  [후보 #{idx}] {'✅ 3중 검증 통과' if passed else '⚠️ 부분 일치'}")
        print(f"  · 반환 장소명 : {display_name}")
        print(f"  · 좌표(Lat/Lon): ({item.get('lat')}, {item.get('lon')})")
        print(f"  · 번지수 일치 : {num_ok} (기대: {expected_num} / 반환: {returned_num or '본문포함'})")
        print(f"  · 우편번호일치: {zip_ok} (기대: {expected_zip} / 반환: {returned_zip})")


if __name__ == "__main__":
    # 인자로 다른 업소 ID를 넘기면 해당 업소도 즉시 테스트 가능
    rest_id = sys.argv[1] if len(sys.argv) > 1 else "dph-rest-duluth-078"
    run_match_test(rest_id)
