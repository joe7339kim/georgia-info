import argparse
import datetime
import json
import os
import re
import time
import urllib.parse
import urllib.request


def save_json_safe(path, data):
    tmp_path = f"{path}.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    for attempt in range(5):
        try:
            os.replace(tmp_path, path)
            return
        except PermissionError:
            if attempt == 4:
                raise
            time.sleep(0.3)

def sync_google_fields_to_master(restaurants: list):
    if not os.path.exists(MASTER_FILE):
        return
    with open(MASTER_FILE, encoding="utf-8") as mf:
        master_list = json.load(mf)
    g_map = {
        r["id"]: r
        for r in restaurants
        if r.get("google_rating") is not None or r.get("google_place_id")
    }
    updated = 0
    for m in master_list:
        src = g_map.get(m.get("id"))
        if not src:
            continue
        for key in ("google_rating", "google_review_count", "google_place_id", "google_checked_date"):
            if key in src:
                m[key] = src[key]
        updated += 1
    if updated > 0:
        save_json_safe(MASTER_FILE, master_list)

def sync_google_fields_to_candidates(restaurants: list):
    if not os.path.exists(CANDIDATE_FILE):
        return
    with open(CANDIDATE_FILE, encoding="utf-8") as cf:
        cand_data = json.load(cf)
    r_map = {r["id"]: r for r in restaurants if r.get("id")}
    updated = 0
    for grp_key in ("group_a", "group_b", "group_c"):
        for entry in cand_data.get(grp_key, []):
            src = r_map.get(entry.get("id"))
            if not src:
                entry.setdefault("status", "pending")
                continue
            if src.get("google_place_id"):
                entry["google_place_id"] = src["google_place_id"]
            if src.get("google_rating") is not None:
                entry["google_rating"] = src["google_rating"]
            if src.get("google_review_count") is not None:
                entry["google_review_count"] = src["google_review_count"]
            if src.get("google_checked_date"):
                entry["google_checked_date"] = src["google_checked_date"]
            if src.get("google_rating") is not None or src.get("google_place_id"):
                entry["status"] = "matched"
            elif src.get("google_checked_date"):
                entry["status"] = "skipped"
            else:
                entry["status"] = "pending"
            updated += 1
    if updated > 0:
        save_json_safe(CANDIDATE_FILE, cand_data)

def load_local_env():
    for env_file in (".env.local", ".env"):
        if not os.path.exists(env_file):
            continue
        with open(env_file, encoding="utf-8") as ef:
            for line in ef:
                s = line.strip()
                if not s or s.startswith("#") or "=" not in s:
                    continue
                k, v = s.split("=", 1)
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if k and k not in os.environ:
                    os.environ[k] = v


load_local_env()

DATA_FILE = "data/restaurants.json"
MASTER_FILE = "raw_data/master_restaurants.json"
CANDIDATE_FILE = "raw_data/tmp_google_candidates.json"
DEFAULT_API_KEY = os.environ.get("SERPAPI_KEY", "")


def extract_address_parts(raw_addr: str):
    s = str(raw_addr or "")
    zip_m = re.search(r"\b(\d{5})(?:-\d{4})?\b", s)
    num_m = re.match(r"^\s*(\d+)\b", s)
    return (
        zip_m.group(1) if zip_m else "",
        num_m.group(1) if num_m else "",
    )


def query_serpapi_maps(query: str, api_key: str) -> dict:
    host = "serpapi" + ".com"
    params = urllib.parse.urlencode(
        {
            "engine": "google_maps",
            "q": query,
            "type": "search",
            "hl": "en",
            "gl": "us",
            "api_key": api_key,
        }
    )
    url = f"https://{host}/search.json?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": "GeorgiaInfoRatingsSync/1.0"})
    with urllib.request.urlopen(req, timeout=18) as resp:
        return json.loads(resp.read().decode("utf-8"))


def query_serpapi_place_id(place_id: str, api_key: str) -> dict:
    host = "serpapi" + ".com"
    params = urllib.parse.urlencode(
        {
            "engine": "google_maps",
            "place_id": place_id,
            "hl": "en",
            "gl": "us",
            "api_key": api_key,
        }
    )
    url = f"https://{host}/search.json?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": "GeorgiaInfoRatingsSync/1.0"})
    with urllib.request.urlopen(req, timeout=18) as resp:
        return json.loads(resp.read().decode("utf-8"))


def find_verified_place(
    item: dict,
    api_key: str,
    cand_entry: dict | None = None,
    verbose: bool = False,
):
    # 1. 이미 google_place_id가 등록된 업소는 주소 재검색 없이 place_id로 1:1 직통 갱신
    existing_pid = str(item.get("google_place_id") or "").strip()
    if existing_pid:
        if verbose:
            print(f"  -> [Place ID 직통 갱신] '{existing_pid}'")
        try:
            data = query_serpapi_place_id(existing_pid, api_key)
        except Exception as e:
            return None, f"Place ID API 오류: {e}"

        if "error" in data:
            return None, f"SerpApi 응답 오류: {data['error']}"

        p = data.get("place_results")
        if isinstance(p, dict) and p.get("rating") is not None:
            return {
                "google_rating": float(p["rating"]),
                "google_review_count": int(p["reviews"]) if p.get("reviews") is not None else 0,
                "google_place_id": existing_pid,
                "google_title": str(p.get("title") or ""),
                "google_address": str(p.get("address") or ""),
            }, "Place ID 직통 갱신 성공"

    # 2. 신규 매핑: 주소/상호 기반 검색 후 번지+우편번호 3중 검증
    raw_addr = str(item.get("address") or "").strip()
    custom_query = str((cand_entry or {}).get("custom_query") or "").strip()
    default_query = str((cand_entry or {}).get("default_query") or "").strip()

    if not raw_addr and not custom_query and not default_query:
        return None, "주소 없음"

    expected_zip, expected_num = extract_address_parts(raw_addr)
    en_name = str(item.get("en_name") or "").strip()
    exact_name = str(item.get("health_exact_name") or "").strip()

    queries = []
    for candidate_q in [
        custom_query,
        default_query,
        f"{en_name} {raw_addr}".strip() if (en_name and raw_addr) else "",
        f"{exact_name} {raw_addr}".strip() if (exact_name and raw_addr) else "",
    ]:
        if candidate_q and candidate_q not in queries:
            queries.append(candidate_q)

    for q_idx, q in enumerate(queries[:2]):
        if verbose:
            print(f"  -> [쿼리 #{q_idx + 1}] '{q}'")

        try:
            data = query_serpapi_maps(q, api_key)
        except Exception as e:
            return None, f"API 오류: {e}"

        if "error" in data:
            return None, f"SerpApi 응답 오류: {data['error']}"

        candidates = []
        if isinstance(data.get("place_results"), dict):
            candidates.append(data["place_results"])
        if isinstance(data.get("local_results"), list):
            candidates.extend(data["local_results"])

        for p in candidates[:5]:
            g_title = str(p.get("title") or "")
            g_addr = str(p.get("address") or "")
            rating = p.get("rating")
            reviews = p.get("reviews")

            if verbose:
                print(f"     · 후보: {g_title} | {g_addr} | ★ {rating} ({reviews})")

            if rating is None:
                continue

            zip_ok = bool(expected_zip and expected_zip in g_addr)
            num_ok = bool(
                expected_num and re.search(rf"\b{re.escape(expected_num)}\b", g_addr)
            )

            name_tokens = [
                w for w in re.findall(r"[a-z0-9]+", f"{en_name} {exact_name}".lower())
                if len(w) >= 3 and w not in {"the", "and", "inc", "llc", "restaurant", "korean", "bbq", "cafe"}
            ]
            g_title_low = g_title.lower()
            name_ok = (not name_tokens) or any(t in g_title_low for t in name_tokens)

            if ((zip_ok and num_ok and name_ok) or (custom_query and q == custom_query and zip_ok)):
                return {
                    "google_rating": float(rating),
                    "google_review_count": int(reviews) if reviews is not None else 0,
                    "google_place_id": str(p.get("place_id") or ""),
                    "google_title": g_title,
                    "google_address": g_addr,
                }, "매칭 성공"

        if q_idx < len(queries) - 1:
            time.sleep(0.5)

    return None, "번지/우편번호 일치 결과 없음"

def main():
    parser = argparse.ArgumentParser(description="Fetch verified Google Maps ratings via SerpApi")
    parser.add_argument("--api-key", default=DEFAULT_API_KEY, help="SerpApi private API key")
    parser.add_argument("--group", choices=["A", "B", "C"], help="tmp_google_candidates.json의 특정 그룹 실행")
    parser.add_argument("--id", default="", help="특정 업소 ID 1건만 지정 실행 (예: dph-rest-duluth-017)")
    parser.add_argument("--missing-only", action="store_true", help="google_place_id 미등록 업소만 대상")
    parser.add_argument("--refresh-oldest", type=int, default=0, help="google_place_id 보유 업소 중 확인일이 가장 오래된 N곳 순환 갱신")
    parser.add_argument("--force", action="store_true", help="이미 등록된 업소도 강제 재조회/평점 갱신")
    parser.add_argument("--limit", type=int, default=0, help="최대 처리 건수 제한 (0=전체)")
    args = parser.parse_args()

    api_key = str(args.api_key or "").strip()
    if not api_key or "여기에_" in api_key:
        print("❌ SERPAPI_KEY 환경변수(.env.local) 또는 --api-key 인자를 설정해 주세요.")
        return

    with open(DATA_FILE, encoding="utf-8") as f:
        restaurants = json.load(f)

    rest_index_map = {r["id"]: idx for idx, r in enumerate(restaurants)}
    cand_entry_map = {}
    cand_group_map = {}
    cand_data = {}

    if os.path.exists(CANDIDATE_FILE):
        with open(CANDIDATE_FILE, encoding="utf-8") as cf:
            cand_data = json.load(cf)
        for grp_key in ("group_a", "group_b", "group_c"):
            for entry in cand_data.get(grp_key, []):
                cand_entry_map[entry["id"]] = entry
                cand_group_map[entry["id"]] = grp_key.upper().replace("GROUP_", "")

    allowed_ids = None
    is_single_id_mode = bool(args.id.strip())
    targets = []

    if args.refresh_oldest > 0:
        registered = [
            (idx, r)
            for idx, r in enumerate(restaurants)
            if str(r.get("google_place_id") or "").strip()
        ]
        registered.sort(key=lambda pair: str(pair[1].get("google_checked_date") or "0000-00-00"))
        targets = registered[: args.refresh_oldest]
        print(f"🔄 순환 갱신 모드: google_place_id 보유 {len(registered)}곳 중 가장 오래된 {len(targets)}곳 선택")
    elif is_single_id_mode:
        target_id = args.id.strip()
        if target_id not in rest_index_map:
            print(f"❌ ID '{target_id}'를 {DATA_FILE}에서 찾을 수 없습니다.")
            return
        grp_tag = cand_group_map.get(target_id, "미분류")
        print(f"🎯 단일 업소 지정 실행 모드: {target_id} (진단 그룹: {grp_tag})")
        allowed_ids = [target_id]
    elif args.group:
        if not cand_data:
            print(f"❌ {CANDIDATE_FILE} 파일이 없습니다. 먼저 python audit_google_candidates.py를 실행해 주세요.")
            return
        grp_name = f"group_{args.group.lower()}"
        allowed_ids = [e["id"] for e in cand_data.get(grp_name, [])]
    else:
        print("❌ --id <업소ID>, --group A (또는 B), 또는 --refresh-oldest <N> 옵션을 지정해 실행해 주세요.")
        return

    if args.refresh_oldest <= 0:
        for rid in allowed_ids:
            idx = rest_index_map.get(rid)
            if idx is None:
                continue
            r = restaurants[idx]
            if not is_single_id_mode and args.missing_only and not args.force:
                c_status = str((cand_entry_map.get(rid) or {}).get("status") or "").lower()
                if bool(r.get("google_place_id")) or bool(r.get("google_checked_date")) or c_status in ("matched", "skipped"):
                    continue
                targets.append((idx, r))

        if args.limit > 0:
            targets = targets[: args.limit]

    today_str = datetime.date.today().isoformat()
    print(f"🔎 구글 평점·리뷰 수집 시작 (대상: {len(targets)}곳 / 기준일: {today_str})")

    matched_cnt = 0
    skipped_cnt = 0

    for step, (idx, item) in enumerate(targets, 1):
        rid = item["id"]
        name_label = f"{item.get('ko_name')} ({item.get('en_name')})"
        c_entry = cand_entry_map.get(rid)
        result, msg = find_verified_place(
            item,
            api_key,
            cand_entry=c_entry,
            verbose=is_single_id_mode,
        )

        if result:
            restaurants[idx]["google_rating"] = result["google_rating"]
            restaurants[idx]["google_review_count"] = result["google_review_count"]
            if result["google_place_id"]:
                restaurants[idx]["google_place_id"] = result["google_place_id"]
            restaurants[idx]["google_checked_date"] = today_str
            matched_cnt += 1
            print(
                f"✅ [{step}/{len(targets)}] {name_label} -> ★ {result['google_rating']} "
                f"(리뷰 {result['google_review_count']}개) | Place ID: {result['google_place_id']}"
            )
        else:
            restaurants[idx]["google_checked_date"] = today_str
            skipped_cnt += 1
            print(f"⚠️ [{step}/{len(targets)}] {name_label} -> 보류 ({msg})")

        if step % 10 == 0:
            save_json_safe(DATA_FILE, restaurants)
            sync_google_fields_to_master(restaurants)

        if len(targets) > 1:
            time.sleep(0.4)

    save_json_safe(DATA_FILE, restaurants)
    sync_google_fields_to_master(restaurants)
    sync_google_fields_to_candidates(restaurants)
    print(f"\n🎉 수집 완료! (성공: {matched_cnt}곳 / 보류: {skipped_cnt}곳 / 저장: {DATA_FILE} & {MASTER_FILE})")


if __name__ == "__main__":
    main()
