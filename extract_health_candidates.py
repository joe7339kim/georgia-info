import csv
import json
import os
import random
import re
import sys
from playwright.sync_api import sync_playwright

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MASTER_CSV = os.path.join(BASE_DIR, "raw_data", "master_restaurants.csv")
REST_JSON = os.path.join(BASE_DIR, "data", "restaurants.json")
OUT_CANDIDATES = os.path.join(BASE_DIR, "raw_data", "health_candidates.json")

GENERIC_WORDS = {
    "korean", "restaurant", "bbq", "bar", "grill", "house", "cafe", "bakery",
    "chicken", "tofu", "the", "and", "inc", "llc", "of", "in", "at",
    "hibachi", "chinese", "sushi", "buffet", "food", "kitchen", "truck",
    "suwanee", "duluth", "buford", "johns", "creek", "alpharetta", "doraville", "atlanta"
}

STREET_SUFFIXES = {
    "rd", "road", "st", "street", "blvd", "boulevard", "ave", "avenue",
    "hwy", "highway", "pkwy", "parkway", "dr", "drive", "ln", "lane", "way", "cir", "ct", "pl"
}

def extract_street_parts(addr):
    s = str(addr).strip()
    m = re.match(r"^\s*(\d+)\s+([A-Za-z0-9\s]+)", s)
    if not m:
        return "", ""
    num = m.group(1)
    rest_words = [
        w for w in re.findall(r"[A-Za-z]+", m.group(2))
        if w.lower() not in STREET_SUFFIXES and len(w) >= 2
    ]
    street_core = rest_words[0] if rest_words else ""
    return num, street_core

def get_core_tokens(name):
    words = re.findall(r"[a-z0-9]+", str(name).lower())
    return [w for w in words if len(w) >= 2 and w not in GENERIC_WORDS]

def build_search_queries(row):
    num, street_core = extract_street_parts(row.get("address", ""))
    kw = re.sub(r"[^A-Za-z0-9\s&'-]", " ", str(row.get("search_keyword", ""))).strip()
    en_name = re.sub(r"[^A-Za-z0-9\s&'-]", " ", str(row.get("en_name", ""))).strip()

    queries = []
    # 1순위: 번지수 + 도로명 핵심 단어 (예: 3675 Satellite)
    if num and street_core:
        queries.append(("addr_street", f"{num} {street_core}"))
    # 2순위: 순수 번지수만 (예: 3675)
    if num and len(num) >= 2:
        queries.append(("addr_num", num))
    # 3순위: 가장 고유한 단일 핵심 단어 (길이가 긴 단어 우선)
    tokens = sorted(set(get_core_tokens(f"{kw} {en_name}")), key=len, reverse=True)
    if tokens:
        queries.append(("core_word", tokens[0]))
    # 4순위: 기존 search_keyword
    if kw:
        queries.append(("full_kw", kw))

    seen = set()
    unique_q = []
    for q_type, q_val in queries:
        q_low = q_val.lower()
        if q_low not in seen:
            seen.add(q_low)
            unique_q.append((q_type, q_val))
    return unique_q

def score_candidate(cand_text, city, street_num, target_tokens):
    low = cand_text.lower()
    score = 0
    reasons = []

    if city and city.lower() in low:
        score += 40
        reasons.append("도시일치")
    if street_num and re.search(rf"\b{re.escape(street_num)}\b", low):
        score += 40
        reasons.append("번지수일치")

    matched_toks = [t for t in target_tokens if re.search(rf"\b{re.escape(t[:4])}", low)]
    if matched_toks:
        score += min(20, len(matched_toks) * 10)
        reasons.append(f"단어일치({','.join(matched_toks[:2])})")

    return score, reasons

def parse_gnr_cards(body_text, city, street_num, target_tokens, query_tag):
    results = []
    cards = body_text.split("View Inspection")
    for card in cards[:-1]:
        chunk = " ".join(card[-450:].split())
        m = re.search(r"([A-Za-z]+\s+\d{1,2},\s+\d{4})\s*\|\s*(\d{2,3})\s*([ABCU])", chunk)
        if not m:
            continue
        sc = int(m.group(2))
        if not (50 <= sc <= 100):
            continue

        prefix = chunk[:m.start()].strip()
        prefix = re.split(r"Inspections List\s*", prefix, flags=re.IGNORECASE)[-1].strip()
        conf, reasons = score_candidate(chunk, city, street_num, target_tokens)
        if conf < 40:
            continue

        results.append({
            "raw_header": prefix[-140:],
            "score": sc,
            "grade": m.group(3),
            "inspection_date": m.group(1),
            "confidence": conf,
            "match_reasons": reasons,
            "found_by": query_tag,
            "snippet": chunk[-260:]
        })
    return results

def parse_ga_blocks(body_text, city, street_num, target_tokens, query_tag):
    results = []
    blocks = body_text.split("Last Inspection Score:")
    for i in range(len(blocks) - 1):
        raw_prev = " ".join(blocks[i][-650:].split())
        after_prev = re.split(
            r"(?:Last Inspection Date:\s*[\d-]+|For More Information Call:\s*\(\d{3}\)\s*\d{3}-\d{4}\s*(?:ext\.?)?|Permit Type:\s*select an option\s*Food Service\s*Tourist Accommodation\s*Swimming Pool)",
            raw_prev,
            flags=re.IGNORECASE,
        )[-1].strip()
        header = re.split(r"(?:Phone Number:|Permit Number:)", after_prev, flags=re.IGNORECASE)[0].strip()
        if len(re.sub(r"[^A-Za-z0-9]", "", header)) < 2:
            continue
        tail = " ".join(blocks[i + 1][:160].split())
        ms = re.search(r"^\s*(\d{2,3})", tail)
        if not ms:
            continue
        sc = int(ms.group(1))
        if not (50 <= sc <= 100):
            continue
        gr = "A" if sc >= 90 else ("B" if sc >= 80 else "C")
        md = re.search(r"Last Inspection Date:\s*([\d-]+)", tail)
        dt = md.group(1) if md else ""

        combined = f"{header} | {tail}"
        conf, reasons = score_candidate(combined, city, street_num, target_tokens)
        if conf < 40:
            continue

        results.append({
            "raw_header": header[-180:],
            "score": sc,
            "grade": gr,
            "inspection_date": dt,
            "confidence": conf,
            "match_reasons": reasons,
            "found_by": query_tag,
            "snippet": combined[-260:]
        })
    return results
def load_unscored_targets(existing_groups, refresh=False):
    scored_keys = set()
    if os.path.exists(REST_JSON):
        with open(REST_JSON, "r", encoding="utf-8") as f:
            for item in json.load(f):
                if "/" in str(item.get("score_or_grade", "")):
                    num, _ = extract_street_parts(item.get("address", ""))
                    scored_keys.add((item.get("ko_name", "").strip(), num))

    targets = []
    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        for idx, row in enumerate(csv.DictReader(f), 1):
            ko = row.get("ko_name", "").strip()
            addr = row.get("address", "").strip()
            reg = row.get("regulator", "").strip().upper()
            exact = row.get("health_exact_name", "").strip()
            num, _ = extract_street_parts(addr)

            if reg in ("GDA", "DELETE") or exact:
                continue
            if (ko, num) in scored_keys:
                continue

            key = f"{idx:03d}_{ko}"
            if not refresh and key in existing_groups:
                continue

            row["_row_index"] = idx
            targets.append(row)
    return targets

def safe_goto(page, url):
    try:
        page.goto(url, timeout=30000, wait_until="domcontentloaded")
        page.wait_for_timeout(3000)
        return True
    except Exception as e:
        print(f"⚠️ 페이지 접속 지연 ({e}) -> 5초 후 재시도...")
        page.wait_for_timeout(5000)
        try:
            page.goto(url, timeout=35000, wait_until="domcontentloaded")
            page.wait_for_timeout(3000)
            return True
        except Exception:
            return False

def search_gnr_candidates(page, targets, existing_groups):
    if not targets:
        return
    url = "https://" + "inspections.myhealthdepartment" + ".com/gwinnett-ga"
    if not safe_goto(page, url):
        print("🛑 [GNR] 초기 접속 실패 -> 중단합니다.")
        return

    for idx, row in enumerate(targets, 1):
        ko = row["ko_name"].strip()
        city = row["city"].strip()
        num, _ = extract_street_parts(row["address"])
        tokens = get_core_tokens(f"{row.get('search_keyword', '')} {row.get('en_name', '')}")
        queries = build_search_queries(row)

        dedup_cands = {}
        for q_type, q_val in queries:
            try:
                if "403 Forbidden" in page.inner_text("body"):
                    print(f"🛑 [GNR {idx}/{len(targets)}] 403 차단 감지 -> 안전 중단합니다.")
                    sys.exit(43)

                inp = page.get_by_placeholder("Search...").first
                inp.wait_for(state="visible", timeout=10000)
                inp.fill("")
                inp.fill(q_val)
                page.get_by_role("button", name="Search").first.click()
                page.wait_for_timeout(random.randint(4500, 7000))

                body = page.inner_text("body")
                if "403 Forbidden" in body:
                    print(f"🛑 [GNR {idx}/{len(targets)}] 검색 직후 403 차단 감지 -> 안전 중단합니다.")
                    sys.exit(43)

                found = parse_gnr_cards(body, city, num, tokens, f"{q_type}:{q_val}")
                for c in found:
                    sig = f"{c['raw_header']}|{c['score']}|{c['inspection_date']}"
                    if sig not in dedup_cands or c["confidence"] > dedup_cands[sig]["confidence"]:
                        dedup_cands[sig] = c

                if any(c["confidence"] >= 90 for c in dedup_cands.values()):
                    break
            except Exception as e:
                print(f"⚠️ [GNR {idx}/{len(targets)}] 쿼리({q_val}) 지연 -> 페이지 새로고침 복구 중...")
                if not safe_goto(page, url):
                    print("🛑 [GNR] 페이지 복구 실패 -> 안전 중단합니다.")
                    return

        sorted_cands = sorted(dedup_cands.values(), key=lambda x: x["confidence"], reverse=True)[:15]
        key = f"{row['_row_index']:03d}_{ko}"
        existing_groups[key] = {
            "row_index": row["_row_index"],
            "ko_name": ko,
            "en_name": row["en_name"].strip(),
            "city": city,
            "county": row["county"].strip(),
            "address": row["address"].strip(),
            "specialty": row["specialty"].strip(),
            "phone": row.get("phone", "").strip(),
            "candidate_count": len(sorted_cands),
            "candidates": sorted_cands
        }

        with open(OUT_CANDIDATES, "w", encoding="utf-8") as f:
            json.dump(existing_groups, f, ensure_ascii=False, indent=2)

        top_info = f"최고신뢰도 {sorted_cands[0]['confidence']}점 ({sorted_cands[0]['raw_header'][:35]}...)" if sorted_cands else "후보 0건"
        print(f"[GNR {idx}/{len(targets)}] 🔍 {ko} ({city}) -> 후보 {len(sorted_cands)}건 | {top_info}")

def search_ga_candidates(page, targets, existing_groups):
    if not targets:
        return
    url = "https://" + "ga.healthinspections" + ".us/stateofgeorgia/"
    if not safe_goto(page, url):
        print("🛑 [GA DPH] 초기 접속 실패 -> 중단합니다.")
        return

    if "403 Forbidden" in page.inner_text("body"):
        print("🛑 [GA DPH] 403 차단 감지 -> 안전 중단합니다.")
        sys.exit(43)

    for idx, row in enumerate(targets, 1):
        ko = row["ko_name"].strip()
        city = row["city"].strip()
        num, _ = extract_street_parts(row["address"])
        tokens = get_core_tokens(f"{row.get('search_keyword', '')} {row.get('en_name', '')}")
        queries = build_search_queries(row)

        dedup_cands = {}
        for q_type, q_val in queries:
            try:
                if "403 Forbidden" in page.inner_text("body"):
                    print(f"🛑 [GA {idx}/{len(targets)}] 403 차단 감지 -> 안전 중단합니다.")
                    sys.exit(43)

                inp = page.get_by_placeholder("Name or zip code of establishment")
                inp.wait_for(state="visible", timeout=10000)
                inp.fill("")
                inp.fill(q_val)
                inp.press("Enter")
                page.wait_for_timeout(random.randint(5500, 8000))

                body = page.inner_text("body")
                if "403 Forbidden" in body:
                    print(f"🛑 [GA {idx}/{len(targets)}] 검색 직후 403 차단 감지 -> 안전 중단합니다.")
                    sys.exit(43)

                found = parse_ga_blocks(body, city, num, tokens, f"{q_type}:{q_val}")
                for c in found:
                    sig = f"{c['raw_header']}|{c['score']}|{c['inspection_date']}"
                    if sig not in dedup_cands or c["confidence"] > dedup_cands[sig]["confidence"]:
                        dedup_cands[sig] = c

                if any(c["confidence"] >= 90 for c in dedup_cands.values()):
                    break
            except Exception as e:
                print(f"⚠️ [GA {idx}/{len(targets)}] 쿼리({q_val}) 지연 -> 페이지 새로고침 복구 중...")
                if not safe_goto(page, url):
                    print("🛑 [GA] 페이지 복구 실패 -> 안전 중단합니다.")
                    return

        sorted_cands = sorted(dedup_cands.values(), key=lambda x: x["confidence"], reverse=True)[:15]
        key = f"{row['_row_index']:03d}_{ko}"
        existing_groups[key] = {
            "row_index": row["_row_index"],
            "ko_name": ko,
            "en_name": row["en_name"].strip(),
            "city": city,
            "county": row["county"].strip(),
            "address": row["address"].strip(),
            "specialty": row["specialty"].strip(),
            "phone": row.get("phone", "").strip(),
            "candidate_count": len(sorted_cands),
            "candidates": sorted_cands
        }

        with open(OUT_CANDIDATES, "w", encoding="utf-8") as f:
            json.dump(existing_groups, f, ensure_ascii=False, indent=2)

        top_info = f"최고신뢰도 {sorted_cands[0]['confidence']}점 ({sorted_cands[0]['raw_header'][:35]}...)" if sorted_cands else "후보 0건"
        print(f"[GA {idx}/{len(targets)}] 🔍 {ko} ({city}) -> 후보 {len(sorted_cands)}건 | {top_info}")

def main():
    limit = 20
    offset = 0
    refresh = "--refresh" in sys.argv
    for arg in sys.argv:
        if arg.startswith("--limit="):
            limit = int(arg.split("=")[1])
        if arg.startswith("--offset="):
            offset = int(arg.split("=")[1])

    existing_groups = {}
    if os.path.exists(OUT_CANDIDATES):
        with open(OUT_CANDIDATES, "r", encoding="utf-8") as f:
            existing_groups = json.load(f)

    targets = load_unscored_targets(existing_groups, refresh=refresh)
    total_remaining = len(targets)
    if offset > 0:
        targets = targets[offset:]
    if limit > 0:
        targets = targets[:limit]

    gnr_targets = [r for r in targets if r.get("county", "").lower() == "gwinnett"]
    ga_targets = [r for r in targets if r.get("county", "").lower() != "gwinnett"]

    print(f"🔎 다중 역검색 후보 추출 시작 (남은 미추출 {total_remaining}곳 중 {len(targets)}곳 조회 | GNR: {len(gnr_targets)}, GA: {len(ga_targets)})")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            ignore_https_errors=True,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        )
        page = context.new_page()
        search_gnr_candidates(page, gnr_targets, existing_groups)
        search_ga_candidates(page, ga_targets, existing_groups)
        browser.close()

    with_hits = sum(1 for v in existing_groups.values() if v.get("candidate_count", 0) > 0)
    print(f"\n✅ 후보 추출 완료! 누적 추출: {len(existing_groups)}곳 / 후보 포착 성공: {with_hits}곳")
    print(f"📁 저장 경로: {OUT_CANDIDATES}")

if __name__ == "__main__":
    main()
