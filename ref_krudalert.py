import json
import os
import random
import re
import sys
from playwright.sync_api import sync_playwright

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MASTER_JSON = os.path.join(BASE_DIR, "raw_data", "master_restaurants.json")
CITY_INDEX_CACHE = os.path.join(BASE_DIR, "raw_data", "krud_city_index.json")
KRUD_BASE = "https://" + "krudalert" + ".com"

GDA_KEYWORDS = (
    "떡", "방앗간", "베이커리", "제과", "도넛", "반찬", "캐더링", "김치",
    "수산", "활어", "홀세일", "마트", "bakery", "rice cake", "banchan",
    "catering", "kimchi", "market", "donut"
)

GENERIC_WORDS = {
    "korean", "japanese", "restaurant", "bbq", "bar", "grill", "house", "cafe", "bakery",
    "chicken", "tofu", "the", "and", "inc", "llc", "of", "in", "at", "duluth", "suwanee", "buford"
}

PERMIT_REGEX = re.compile(
    r"\b((?:FSP|FS)[-\s]?\d{3}[-\s]?\d{4,7}|[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}|(?!770|678|470|404|706|912|478|229)\d{3}-\d{4,6})\b",
    re.IGNORECASE,
)

def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", str(text or "").lower()).strip("-")

def extract_street_num(addr):
    m = re.match(r"^\s*(\d+)", str(addr or ""))
    return m.group(1) if m else ""

def get_core_tokens(name):
    words = re.findall(r"[a-z0-9]+", str(name or "").lower())
    return [w for w in words if len(w) >= 2 and w not in GENERIC_WORDS]

def is_gda_suspect(item):
    text = f"{item.get('ko_name','')} {item.get('en_name','')} {item.get('specialty','')} {item.get('address','')}".lower()
    return str(item.get("regulator", "")).upper() == "GDA" or any(k in text for k in GDA_KEYWORDS)

def load_city_index():
    if os.path.exists(CITY_INDEX_CACHE):
        try:
            with open(CITY_INDEX_CACHE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_city_index(idx_data):
    with open(CITY_INDEX_CACHE, "w", encoding="utf-8") as f:
        json.dump(idx_data, f, ensure_ascii=False, indent=2)

def fetch_city_restaurants(page, county, city, city_index, refresh_cache=False):
    c_slug = slugify(county)
    t_slug = slugify(city)
    key = f"{c_slug}/{t_slug}"
    if not refresh_cache and key in city_index and city_index[key]:
        return city_index[key], True

    url = f"{KRUD_BASE}/ga/{c_slug}/{t_slug}"
    try:
        page.goto(url, timeout=25000, wait_until="domcontentloaded")
        page.wait_for_timeout(random.randint(2500, 3800))
        links = page.locator(f"a[href*='/ga/{c_slug}/{t_slug}/']")
        cnt = links.count()
        items = []
        seen = set()
        for i in range(cnt):
            href = links.nth(i).get_attribute("href") or ""
            txt = " ".join((links.nth(i).inner_text() or "").split())
            if href and href not in seen:
                seen.add(href)
                items.append({"href": href, "text": txt})
        city_index[key] = items
        save_city_index(city_index)
        return items, False
    except Exception as e:
        print(f"⚠️ 도시 페이지 로드 실패 ({url}): {e}")
        return [], False

def match_in_city(items, street_num, tokens):
    best = None
    best_score = 0
    for it in items:
        low = f"{it.get('href','')} {it.get('text','')}".lower()
        sc = 0
        if street_num and re.search(rf"(?:^|[^0-9]){re.escape(street_num)}(?:[^0-9]|$)", low):
            sc += 55
        matched_toks = [t for t in tokens if t[:4] in low]
        if matched_toks:
            sc += min(45, len(matched_toks) * 20)
        if sc > best_score:
            best_score = sc
            best = it
    return best if best_score >= 70 else None

def fetch_detail_info(page, href):
    full_url = href if href.startswith("http") else f"{KRUD_BASE}{href}"
    try:
        page.goto(full_url, timeout=25000, wait_until="domcontentloaded")
        page.wait_for_timeout(random.randint(1800, 2800))
        h1_txt = ""
        h1 = page.locator("h1").first
        if h1.count() > 0:
            h1_txt = h1.inner_text().strip()
        body = page.inner_text("body")
        m_perm = PERMIT_REGEX.search(body)
        perm = m_perm.group(1).strip().upper() if m_perm else ""
        return h1_txt, perm
    except Exception:
        return "", ""

def main():
    limit = 25
    refresh_cache = "--refresh-cache" in sys.argv
    gnr_only = "--portal=gnr" in sys.argv
    dph_only = "--portal=dph" in sys.argv

    for arg in sys.argv:
        if arg.startswith("--limit="):
            limit = int(arg.split("=")[1])

    with open(MASTER_JSON, "r", encoding="utf-8") as f:
        records = json.load(f)

    targets = []
    for r in records:
        if r.get("verification_status") != "target":
            continue
        if "KrudAlert" in str(r.get("notes", "")):
            continue
        county = str(r.get("county", "")).lower()
        if gnr_only and county != "gwinnett":
            continue
        if dph_only and county == "gwinnett":
            continue
        targets.append(r)

    # 동일 카운티/도시끼리 묶어서 도시 페이지 1회 로드로 일괄 매칭
    targets.sort(key=lambda x: (x.get("county", ""), x.get("city", ""), x.get("master_index", 0)))
    batch = targets[:limit]

    print(f"🔎 KrudAlert 도시 인덱스 참조 시작 (잔여 {len(targets)}곳 중 {len(batch)}곳 처리)...")
    city_index = load_city_index()
    matched_cnt, gda_cnt, unmatched_cnt = 0, 0, 0

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        )
        page = context.new_page()

        for idx, r in enumerate(batch, 1):
            ko = r.get("ko_name", "").strip()
            county = r.get("county", "").strip()
            city = r.get("city", "").strip()
            num = extract_street_num(r.get("address", ""))
            tokens = get_core_tokens(f"{r.get('health_exact_name','')} {r.get('search_keyword','')} {r.get('en_name','')}")

            city_items, from_cache = fetch_city_restaurants(page, county, city, city_index, refresh_cache=refresh_cache)
            best = match_in_city(city_items, num, tokens)
            cache_tag = " [도시캐시]" if from_cache else f" [도시로드:{len(city_items)}건]"

            if best:
                h1_name, permit_num = fetch_detail_info(page, best["href"])
                exact_name = h1_name or best["text"].split("\n")[0].strip()
                if exact_name:
                    r["health_exact_name"] = exact_name
                    r["search_keyword"] = exact_name
                if permit_num:
                    r["permit_number"] = permit_num
                r["notes"] = f"KrudAlert 참조완료 ({best['href']})"
                matched_cnt += 1
                print(f"[{idx}/{len(batch)}]{cache_tag} ✅ #{r['master_index']:03d} {ko} -> {exact_name} | permit: {permit_num or '없음'}")
            else:
                if is_gda_suspect(r):
                    r["regulator"] = "GDA"
                    r["notes"] = "KrudAlert 미검색 - GDA 라이선스 조회 대상"
                    gda_cnt += 1
                    print(f"[{idx}/{len(batch)}]{cache_tag} 🌾 #{r['master_index']:03d} {ko} -> GDA 관할 대상 분류")
                else:
                    r["notes"] = "KrudAlert 미매칭 (폐업/법인명 상이 의심)"
                    unmatched_cnt += 1
                    print(f"[{idx}/{len(batch)}]{cache_tag} ⚠️ #{r['master_index']:03d} {ko} -> KrudAlert 미매칭")

            with open(MASTER_JSON, "w", encoding="utf-8") as f:
                json.dump(records, f, ensure_ascii=False, indent=2)

        browser.close()

    print(f"\n✅ 배치 완료! 매칭성공: {matched_cnt}곳 | GDA분류: {gda_cnt}곳 | 미매칭: {unmatched_cnt}곳")

if __name__ == "__main__":
    main()
