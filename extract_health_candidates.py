import csv
import json
import os
import random
import re
import sys
from playwright.sync_api import sync_playwright

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MASTER_JSON = os.path.join(BASE_DIR, "raw_data", "master_restaurants.json")
REST_JSON = os.path.join(BASE_DIR, "data", "restaurants.json")
OUT_CANDIDATES = os.path.join(BASE_DIR, "raw_data", "health_candidates.json")
OUT_UNMATCHED = os.path.join(BASE_DIR, "raw_data", "unmatched_candidates.csv")
PLAZA_CACHE_FILE = os.path.join(BASE_DIR, "raw_data", "plaza_cache.json")

NORTH_4_COUNTIES = {"gwinnett", "fulton", "dekalb", "forsyth"}

GENERIC_WORDS = {
    "korean", "japanese", "restaurant", "bbq", "bar", "grill", "house", "cafe", "bakery",
    "chicken", "tofu", "the", "and", "inc", "llc", "of", "in", "at",
    "hibachi", "chinese", "sushi", "buffet", "food", "kitchen", "truck",
    "suwanee", "duluth", "buford", "johns", "creek", "alpharetta", "doraville", "atlanta"
}

STREET_SUFFIXES = {
    "rd", "road", "st", "street", "blvd", "boulevard", "ave", "avenue",
    "hwy", "highway", "pkwy", "parkway", "dr", "drive", "ln", "lane", "way", "cir", "ct", "pl"
}

PERMIT_REGEX = re.compile(
    r"\b((?:FSP|FS)[-\s]?\d{3}[-\s]?\d{4,7}|(?!770|678|470|404|706|912|478|229)\d{3}-\d{4,6})\b",
    re.IGNORECASE,
)
GNR_UUID_REGEX = re.compile(
    r"permitID=([0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12})",
    re.IGNORECASE,
)

def to_clean_str(val):
    if isinstance(val, list):
        val = val[0] if val else ""
    return str(val or "").strip()

def normalize_phone(phone_str):
    digits = re.sub(r"\D", "", str(phone_str or ""))
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    return digits if len(digits) == 10 else ""


def extract_phones(text):
    found = set()
    for m in re.finditer(r"(?:\+?1[-.\s]?)?\(?(\d{3})\)?[-.\s]?(\d{3})[-.\s]?(\d{4})", str(text or "")):
        found.add(f"{m.group(1)}{m.group(2)}{m.group(3)}")
    return found


def extract_permit(text):
    m_labeled = re.search(r"Permit\s*Number\s*:\s*([A-Z0-9-]{6,20})", str(text or ""), re.IGNORECASE)
    if m_labeled:
        val = m_labeled.group(1).strip().upper()
        if val not in {"FOOD", "TOURIST", "SWIMMING"}:
            return val
    m = PERMIT_REGEX.search(str(text or ""))
    return m.group(1).strip().upper() if m else ""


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


def load_plaza_cache():
    if os.path.exists(PLAZA_CACHE_FILE):
        try:
            with open(PLAZA_CACHE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def save_plaza_cache(cache):
    with open(PLAZA_CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)

def score_candidate(cand, city, street_num, target_tokens, target_phone="", target_permit="", exact_name=""):
    low = f"{cand.get('raw_header', '')} {cand.get('snippet', '')}".lower()
    header_low = cand.get("raw_header", "").lower()
    cand_phone = normalize_phone(cand.get("phone", ""))
    cand_permit = str(cand.get("permit_number", "")).strip().upper()

    if target_permit and cand_permit and target_permit.upper() == cand_permit:
        return 100, ["허가번호일치(100%)"]

    if target_phone and cand_phone and target_phone == cand_phone:
        return 100, [f"전화번호일치({target_phone})"]

    score = 0
    reasons = []
    if exact_name and len(exact_name) >= 4 and exact_name.lower() in header_low:
        score += 55
        reasons.append(f"정식명칭일치({exact_name})")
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

    return min(100, score), reasons

def parse_gnr_raw_cards(page, body_text):
    results = []
    # 각 업소 결과 카드 컨테이너 내부에서 텍스트와 permitID 링크를 1:1로 동시 추출
    card_items = page.evaluate("""() => {
        const links = Array.from(document.querySelectorAll("a[href*='permitID']"));
        return links.map(a => {
            let box = a.parentElement;
            for (let i = 0; i < 5 && box; i++) {
                if ((box.innerText || '').includes('|')) break;
                box = box.parentElement;
            }
            return {
                href: a.getAttribute('href') || '',
                text: box ? box.innerText : ''
            };
        });
    }""")

    for item in card_items:
        chunk = " ".join(str(item.get("text", "")).split())
        m = re.search(r"([A-Za-z]+\s+\d{1,2},\s+\d{4})\s*\|\s*(\d{2,3})\s*([ABCU])", chunk)
        if not m:
            continue
        sc = int(m.group(2))
        if not (50 <= sc <= 100):
            continue

        m_uuid = GNR_UUID_REGEX.search(str(item.get("href", "")))
        permit_id = m_uuid.group(1).upper() if m_uuid else ""

        prefix = chunk[:m.start()].strip()
        prefix = re.split(r"Inspections List\s*", prefix, flags=re.IGNORECASE)[-1].strip()
        phones = list(extract_phones(chunk))
        results.append({
            "raw_header": prefix[-140:],
            "score": sc,
            "grade": m.group(3),
            "inspection_date": m.group(1),
            "phone": phones[0] if phones else "",
            "permit_number": permit_id,
            "snippet": chunk[-260:]
        })
    return results

def parse_ga_raw_blocks(body_text):
    results = []
    blocks = body_text.split("Last Inspection Score:")
    for i in range(len(blocks) - 1):
        raw_prev = " ".join(blocks[i][-650:].split())
        after_prev = re.split(
            r"(?:Most\s+Current\s+Inspections|Last\s+Inspection\s+Date:\s*(?:[\d-]+|From\s+To)|For\s+More\s+Information\s+Call:\s*\(\d{3}\)\s*\d{3}-\d{4}\s*(?:ext\.?)?|Permit\s+Type:\s*select\s+an\s+option\s*Food\s+Service\s*Tourist\s+Accommodation\s*Swimming\s+Pool)",
            raw_prev,
            flags=re.IGNORECASE,
        )[-1].strip()

        cleaned_prev = re.sub(
            r"^Permit\s*Type\s*:\s*Permit\s*Number\s*:\s*",
            "",
            after_prev,
            flags=re.IGNORECASE,
        ).strip()
        header = re.split(r"(?:Phone Number:|Permit Number:)", cleaned_prev, flags=re.IGNORECASE)[0].strip()
        if len(re.sub(r"[^A-Za-z0-9]", "", header)) < 2:
            continue

        m_phone = re.search(r"Phone Number:\s*\(?(\d{3})\)?[-.\s]?(\d{3})[-.\s]?(\d{4})", cleaned_prev, re.IGNORECASE)
        phone_10 = f"{m_phone.group(1)}{m_phone.group(2)}{m_phone.group(3)}" if m_phone else ""
        permit_num = extract_permit(cleaned_prev)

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
        results.append({
            "raw_header": header[-180:],
            "score": sc,
            "grade": gr,
            "inspection_date": dt,
            "phone": phone_10,
            "permit_number": permit_num,
            "snippet": combined[-260:]
        })
    return results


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

def query_portal_cached(page, portal_type, query_str, plaza_cache, refresh_cache=False, city=""):
    city_norm = city.strip().upper()
    cache_key = f"{portal_type}:{city_norm}:{query_str.lower().strip()}" if portal_type == "GA" and city_norm else f"{portal_type}:{query_str.lower().strip()}"
    if not refresh_cache and cache_key in plaza_cache and plaza_cache[cache_key]:
        return plaza_cache[cache_key], True

    if "403 Forbidden" in page.inner_text("body"):
        print("🛑 403 차단 감지 -> 안전 중단합니다.")
        sys.exit(43)

    if portal_type == "GNR":
        inp = page.get_by_placeholder("Search...").first
        inp.wait_for(state="visible", timeout=10000)
        inp.fill("")
        inp.fill(query_str)
        page.get_by_role("button", name="Search").first.click()
        try:
            page.wait_for_selector("a[href*='permitID']", timeout=8500)
        except Exception:
            pass
        page.wait_for_timeout(random.randint(1500, 2500))
        body = page.inner_text("body")
        if "403 Forbidden" in body:
            sys.exit(43)
        raw_items = parse_gnr_raw_cards(page, body)
    else:
        if city_norm:
            try:
                page.goto("https://" + "ga.healthinspections" + ".us/stateofgeorgia/", timeout=20000, wait_until="domcontentloaded")
                page.wait_for_timeout(2000)
                city_sel = page.locator("#city")
                opts = city_sel.locator("option").all_inner_texts()
                matched_opt = next((o for o in opts if o.strip().upper() == city_norm), None)
                if matched_opt:
                    city_sel.select_option(label=matched_opt)
                    page.wait_for_timeout(1000)
            except Exception:
                pass
        inp = page.get_by_placeholder("Name or zip code of establishment")
        inp.wait_for(state="visible", timeout=10000)
        inp.fill("")
        inp.fill(query_str)
        page.get_by_role("button", name="Search").first.click()
        page.wait_for_timeout(random.randint(5500, 8000))
        body = page.inner_text("body")
        if "403 Forbidden" in body:
            sys.exit(43)
        raw_items = parse_ga_raw_blocks(body)

    if raw_items:
        plaza_cache[cache_key] = raw_items
        save_plaza_cache(plaza_cache)
    return raw_items, False

def load_unscored_targets(existing_groups, refresh=False, north4_only=False):
    with open(MASTER_JSON, "r", encoding="utf-8") as f:
        master_records = json.load(f)

    targets = []
    for row in master_records:
        if to_clean_str(row.get("verification_status")) != "target":
            continue
        if to_clean_str(row.get("regulator")).upper() == "GDA":
            continue

        idx = int(row.get("master_index") or 0)
        ko = to_clean_str(row.get("ko_name"))
        county = to_clean_str(row.get("county")).lower()

        if north4_only and county not in NORTH_4_COUNTIES:
            continue

        key = f"{idx:03d}_{ko}"
        if not refresh and key in existing_groups:
            continue

        row["_row_index"] = idx
        targets.append(row)
    return targets

def process_targets(page, portal_type, url, targets, existing_groups, plaza_cache, refresh_cache=False):
    if not targets:
        return
    if not safe_goto(page, url):
        print(f"🛑 [{portal_type}] 초기 접속 실패 -> 중단합니다.")
        return

    targets.sort(key=lambda r: extract_street_parts(r.get("address", "")))
    consecutive_zeros = 0

    for idx, row in enumerate(targets, 1):
        ko = to_clean_str(row.get("ko_name"))
        city = to_clean_str(row.get("city"))
        addr = to_clean_str(row.get("address"))
        num, street_core = extract_street_parts(addr)
        target_phone = normalize_phone(to_clean_str(row.get("phone")))
        target_permit = to_clean_str(row.get("permit_number")).upper()
        exact_name = to_clean_str(row.get("health_exact_name"))
        search_kw = to_clean_str(row.get("search_keyword"))
        en_name = to_clean_str(row.get("en_name"))
        tokens = get_core_tokens(f"{exact_name} {search_kw} {en_name}")

        no_space_kw = re.sub(r"[^A-Za-z0-9]", "", search_kw or en_name)
        phone_last7 = f"{target_phone[3:6]}-{target_phone[6:]}" if len(target_phone) == 10 else ""

        queries = []
        if portal_type == "GA":
            if exact_name:
                queries.append(("exact_name", exact_name))
            if tokens:
                queries.append(("first_word", tokens[0]))
            if len(no_space_kw) >= 5 and no_space_kw.lower() != (tokens[0] if tokens else ""):
                queries.append(("nospace_kw", no_space_kw))
            kw = re.sub(r"[^A-Za-z0-9\s&'-]", " ", search_kw).strip()
            if kw and kw.lower() != (tokens[0] if tokens else ""):
                queries.append(("full_kw", kw))
                if "-" in kw:
                    queries.append(("space_kw", kw.replace("-", " ")))
            sorted_toks = sorted(set(tokens), key=len, reverse=True)
            if sorted_toks and sorted_toks[0] != (tokens[0] if tokens else ""):
                queries.append(("core_word", sorted_toks[0]))
            if phone_last7:
                queries.append(("phone_7", phone_last7))
            m_zip = re.search(r"\b(\d{5})\b", row.get("address", ""))
            if m_zip:
                queries.append(("zip_code", m_zip.group(1)))
        else:
            if exact_name:
                queries.append(("exact_name", exact_name))
            if num and street_core:
                queries.append(("addr_street", f"{num} {street_core}"))
            if len(no_space_kw) >= 5:
                queries.append(("nospace_kw", no_space_kw))
            if phone_last7:
                queries.append(("phone_7", phone_last7))
            if num and len(num) >= 2:
                queries.append(("addr_num", num))
            sorted_toks = sorted(set(tokens), key=len, reverse=True)
            if sorted_toks:
                queries.append(("core_word", sorted_toks[0]))
            kw = re.sub(r"[^A-Za-z0-9\s&'-]", " ", search_kw).strip()
            if kw:
                queries.append(("full_kw", kw))

        seen_q = set()
        dedup_queries = []
        for qt, qv in queries:
            if qv.lower() not in seen_q:
                seen_q.add(qv.lower())
                dedup_queries.append((qt, qv))

        dedup_cands = {}
        cache_hits = 0
        for q_type, q_val in dedup_queries:
            try:
                raw_items, from_cache = query_portal_cached(
                    page, portal_type, q_val, plaza_cache, refresh_cache=refresh_cache, city=city
                )
                if from_cache:
                    cache_hits += 1

                for c in raw_items:
                    conf, reasons = score_candidate(
                        c, city, num, tokens, target_phone=target_phone, target_permit=target_permit, exact_name=exact_name
                    )
                    if conf < 40:
                        continue
                    sig = f"{c['raw_header']}|{c['score']}|{c['inspection_date']}"
                    enriched = {
                        **c,
                        "confidence": conf,
                        "match_reasons": reasons,
                        "found_by": f"{q_type}:{q_val}",
                    }
                    if sig not in dedup_cands or conf > dedup_cands[sig]["confidence"]:
                        dedup_cands[sig] = enriched

                if any(c["confidence"] >= 95 for c in dedup_cands.values()):
                    break
            except SystemExit:
                raise
            except Exception:
                print(f"⚠️ [{portal_type} {idx}/{len(targets)}] 쿼리({q_val}) 지연 -> 페이지 복구 중...")
                if not safe_goto(page, url):
                    return

        sorted_cands = sorted(dedup_cands.values(), key=lambda x: x["confidence"], reverse=True)[:15]
        cache_tag = f" [캐시 {cache_hits}회]" if cache_hits else ""

        if not sorted_cands:
            consecutive_zeros += 1
            print(f"[{portal_type} {idx}/{len(targets)}]{cache_tag} ⚠️ {ko} ({city}) -> 후보 0건 (연속 {consecutive_zeros}회, 저장 생략)")
            if consecutive_zeros >= 2:
                print(f"🛑 [{portal_type}] 연속 2곳 후보 0건 감지 -> 서버 지연/세션 만료로 판단해 안전 종료합니다.")
                return
            continue

        consecutive_zeros = 0
        key = f"{row['_row_index']:03d}_{ko}"
        existing_groups[key] = {
            "row_index": row["_row_index"],
            "id": to_clean_str(row.get("id")),
            "ko_name": ko,
            "en_name": to_clean_str(row.get("en_name")),
            "city": city,
            "county": to_clean_str(row.get("county")),
            "address": addr,
            "specialty": to_clean_str(row.get("specialty")),
            "phone": to_clean_str(row.get("phone")),
            "candidate_count": len(sorted_cands),
            "candidates": sorted_cands
        }

        with open(OUT_CANDIDATES, "w", encoding="utf-8") as f:
            json.dump(existing_groups, f, ensure_ascii=False, indent=2)

        top_info = f"최고신뢰도 {sorted_cands[0]['confidence']}점 ({sorted_cands[0]['raw_header'][:30]}...)"
        print(f"[{portal_type} {idx}/{len(targets)}]{cache_tag} 🔍 {ko} ({city}) -> 후보 {len(sorted_cands)}건 | {top_info}")

def main():
    limit = 30
    offset = 0
    refresh = "--refresh" in sys.argv
    refresh_cache = "--refresh-cache" in sys.argv
    north4_only = "--north4" in sys.argv
    ga_only = "--portal=ga" in sys.argv
    gnr_only = "--portal=gnr" in sys.argv

    for arg in sys.argv:
        if arg.startswith("--limit="):
            limit = int(arg.split("=")[1])
        if arg.startswith("--offset="):
            offset = int(arg.split("=")[1])

    existing_groups = {}
    if os.path.exists(OUT_CANDIDATES):
        with open(OUT_CANDIDATES, "r", encoding="utf-8") as f:
            existing_groups = json.load(f)

    plaza_cache = load_plaza_cache()
    targets = load_unscored_targets(existing_groups, refresh=refresh, north4_only=north4_only)
    if ga_only:
        targets = [r for r in targets if r.get("county", "").lower() != "gwinnett"]
    elif gnr_only:
        targets = [r for r in targets if r.get("county", "").lower() == "gwinnett"]
    total_remaining = len(targets)
    if offset > 0:
        targets = targets[offset:]
    if limit > 0:
        targets = targets[:limit]

    gnr_targets = [r for r in targets if r.get("county", "").lower() == "gwinnett"]
    ga_targets = [r for r in targets if r.get("county", "").lower() != "gwinnett"]

    print(f"🔎 master_restaurants.json 기반 재검증 시작 (타겟 {total_remaining}곳 중 {len(targets)}곳 | GNR: {len(gnr_targets)}, GA: {len(ga_targets)})")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            ignore_https_errors=True,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        )
        page = context.new_page()
        process_targets(
            page,
            "GNR",
            "https://" + "inspections.myhealthdepartment" + ".com/gwinnett-ga",
            gnr_targets,
            existing_groups,
            plaza_cache,
            refresh_cache=refresh_cache,
        )
        process_targets(
            page,
            "GA",
            "https://" + "ga.healthinspections" + ".us/stateofgeorgia/",
            ga_targets,
            existing_groups,
            plaza_cache,
            refresh_cache=refresh_cache,
        )
        browser.close()

    unmatched = sorted([v for v in existing_groups.values() if v.get("candidate_count", 0) == 0], key=lambda x: x.get("row_index", 0))
    fields = ["row_index", "ko_name", "en_name", "city", "county", "address", "specialty", "phone"]
    with open(OUT_UNMATCHED, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for item in unmatched:
            w.writerow({k: item.get(k, "") for k in fields})

    with_hits = sum(1 for v in existing_groups.values() if v.get("candidate_count", 0) > 0)
    print(f"\n✅ 후보 추출 완료! 누적 추출: {len(existing_groups)}곳 / 후보 포착 성공: {with_hits}곳 / 미포착(0건): {len(unmatched)}곳 -> unmatched_candidates.csv")


if __name__ == "__main__":
    main()

