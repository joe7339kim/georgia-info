import json
import re
import sys
import urllib.parse
import urllib.request


def normalize_street_address(raw_addr: str) -> str:
    s = str(raw_addr or "").strip()
    s = re.sub(r"\b(?:Ste|Suite|Unit|Bldg|Building|#)\.?\s*[A-Za-z0-9&-]+\b", "", s, flags=re.IGNORECASE)
    s = re.sub(r"#[A-Za-z0-9&-]+", "", s)
    s = re.sub(r"\s+", " ", s).strip(" ,.")
    return s


def extract_address_parts(raw_addr: str):
    s = str(raw_addr or "")
    zip_m = re.search(r"\b(\d{5})(?:-\d{4})?\b", s)
    num_m = re.match(r"^\s*(\d+)\b", s)
    suite_m = re.search(r"(?:\b(?:Ste|Suite|Unit)\.?|#)\s*([A-Za-z0-9-]+)\b", s, flags=re.IGNORECASE)
    return (
        zip_m.group(1) if zip_m else "",
        num_m.group(1) if num_m else "",
        suite_m.group(1) if suite_m else "",
    )


def match_name_tokens(expected_name: str, returned_text: str) -> bool:
    stop_words = {"restaurant", "japanese", "korean", "bbq", "cafe", "bakery", "inc", "llc", "the", "and"}
    tokens = [
        t.lower()
        for t in re.findall(r"[A-Za-z0-9]+", expected_name)
        if len(t) >= 3 and t.lower() not in stop_words
    ]
    if not tokens:
        return True
    ret_lower = returned_text.lower()
    return any(tok in ret_lower for tok in tokens)


def query_nominatim(query: str):
    host = "nominatim." + "openstreetmap.org"
    url = f"https://{host}/search?q={urllib.parse.quote(query)}&format=json&addressdetails=1&limit=5"
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "GeorgiaInfoMatchVerifier/1.0 (contact@georgia-info.local)"},
    )
    with urllib.request.urlopen(req, timeout=12) as resp:
        return json.loads(resp.read().decode("utf-8"))


def run_match_test(target_id: str = "dph-rest-woodstock-085"):
    with open("data/restaurants.json", encoding="utf-8") as f:
        restaurants = json.load(f)

    target = next((r for r in restaurants if r.get("id") == target_id), None)
    if not target:
        print(f"❌ ID '{target_id}' 업소를 찾을 수 없습니다.")
        return

    raw_addr = target.get("address", "")
    clean_addr = normalize_street_address(raw_addr)
    expected_zip, expected_num, expected_suite = extract_address_parts(raw_addr)
    exact_name = target.get("health_exact_name") or target.get("en_name") or ""
    short_name = target.get("en_name") or exact_name

    print("============================================================")
    print(f"🔎 [1단계: 호수 포함 독립 업소 기준 DB] ({target['id']})")
    print(f"  · 한글/영문 상호 : {target.get('ko_name')} / {short_name}")
    print(f"  · 보건국 공식상호: {exact_name}")
    print(f"  · 원본 등록 주소 : {raw_addr}")
    print(f"  · 검증 기준 키   : 번지수='{expected_num}', 호수='{expected_suite or '없음'}', 우편번호='{expected_zip}' (전화번호 제외)")
    print("============================================================")

    # 전략: [1순위] 상호 + 정제주소 -> [2순위] 상호 + 원본주소(호수포함) -> [3순위] 정제주소 단독
    queries = [
        f"{short_name} {clean_addr}",
        f"{exact_name} {raw_addr}",
        clean_addr,
    ]

    results = []
    used_query = ""
    for q in queries:
        try:
            res = query_nominatim(q)
            if res:
                results = res
                used_query = q
                break
        except Exception as e:
            print(f"⚠️ 호출 오류 ({q}): {e}")

    print(f"\n📡 [2단계: 실제 매칭된 검색 쿼리] -> '{used_query}'")
    print(f"   수신된 후보: {len(results)}건")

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
        name_ok = match_name_tokens(exact_name, display_name) or match_name_tokens(short_name, display_name)
        passed = zip_ok and num_ok and name_ok

        print(f"\n  [후보 #{idx}] {'✅ 상호+번지+우편번호 3중 검증 통과' if passed else '⚠️ 주소만 일치 (상호 미포함)'}")
        print(f"  · 반환 장소명 : {display_name}")
        print(f"  · 좌표(Lat/Lon): ({item.get('lat')}, {item.get('lon')})")
        print(f"  · 상호명 일치 : {name_ok} | 번지수 일치: {num_ok} | 우편번호 일치: {zip_ok}")


if __name__ == "__main__":
    rest_id = sys.argv[1] if len(sys.argv) > 1 else "dph-rest-woodstock-085"
    run_match_test(rest_id)
