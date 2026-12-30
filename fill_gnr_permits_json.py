import json
import random
import re
from playwright.sync_api import sync_playwright

REST_FILE = "data/restaurants.json"
GNR_URL = "https://" + "inspections.myhealthdepartment" + ".com/gwinnett-ga"
UUID_RE = re.compile(
    r"permitID=([0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12})",
    re.IGNORECASE,
)


def extract_num(addr):
    m = re.match(r"^\d+", str(addr or "").strip())
    return m.group(0) if m else ""


def trigger_gnr_search(page, query):
    inp = page.locator("input[type='text'], input[type='search']").first
    inp.wait_for(state="visible", timeout=15000)
    inp.fill("")
    inp.fill(query)
    btn = page.locator("button:has-text('Search'), button[aria-label*='search' i]").first
    if btn.count() > 0:
        btn.click()
    else:
        inp.press("Enter")
    page.wait_for_timeout(random.randint(5000, 7000))


def main():
    with open(REST_FILE, encoding="utf-8") as f:
        rows = json.load(f)

    used_permits = {
        str(r.get("permit_number", "")).strip().upper()
        for r in rows
        if len(str(r.get("permit_number", "")).strip()) >= 32
    }

    target_ids = {
        "dph-rest-suwanee-118",
        "dph-rest-duluth-178",
        "dph-rest-duluth-234",
        "dph-rest-suwanee-244",
        "dph-rest-duluth-296",
        "dph-rest-duluth-313",
    }
    targets = [r for r in rows if r["id"] in target_ids and not str(r.get("permit_number") or "").strip()]

    print(f"🔎 JSON 기준 귀넷 permitID 재매칭 대상: {len(targets)}곳")
    if not targets:
        return

    filled = 0
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            ignore_https_errors=True,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        )
        page = context.new_page()
        page.goto(GNR_URL, timeout=30000, wait_until="domcontentloaded")
        page.wait_for_timeout(4000)

        for idx, r in enumerate(targets, 1):
            ko = r["ko_name"]
            snum = extract_num(r.get("address", ""))
            raw_q = r.get("health_exact_name") or r.get("search_keyword") or r.get("en_name") or ""
            kw = re.sub(r"[^A-Za-z0-9\s&'-]", " ", raw_q).strip()

            found_pid = ""
            # 1차: 번지수 검색 (같은 건물 내 전체 업소 노출 -> 정확도 최고), 2차: 상호명
            search_queries = [q for q in [snum, kw] if q]

            for query in search_queries:
                try:
                    trigger_gnr_search(page, query)
                except Exception:
                    page.wait_for_timeout(10000)
                    page.goto(GNR_URL, timeout=30000, wait_until="domcontentloaded")
                    page.wait_for_timeout(4000)
                    trigger_gnr_search(page, query)

                body = page.inner_text("body")
                if "403 Forbidden" in body:
                    print("🛑 403 차단 감지 -> 안전 중단")
                    browser.close()
                    return

                cards = body.split("View Inspection")
                matched_idx = -1
                first_word = re.split(r"[\s&'-]+", kw.upper())[0] if kw else ""

                for c_idx, card in enumerate(cards[:-1]):
                    chunk = card[-550:].upper()
                    addr_ok = (not snum) or bool(re.search(rf"\b{re.escape(snum)}\b", chunk))
                    name_ok = (len(first_word) < 3) or (first_word in chunk)
                    if addr_ok and name_ok:
                        matched_idx = c_idx
                        break

                if matched_idx != -1:
                    btns = page.get_by_text("View Inspection")
                    if btns.count() > matched_idx:
                        btn = btns.nth(matched_idx)
                        href = btn.get_attribute("href") or ""
                        m = UUID_RE.search(href)
                        if not m:
                            prev_url = page.url
                            btn.click()
                            page.wait_for_function("u => window.location.href !== u", arg=prev_url, timeout=10000)
                            page.wait_for_timeout(3500)
                            m = UUID_RE.search(page.url) or UUID_RE.search(page.content())
                        if m:
                            cand_pid = m.group(1).upper()
                            if cand_pid not in used_permits:
                                found_pid = cand_pid

                    page.goto(GNR_URL, timeout=30000, wait_until="domcontentloaded")
                    page.wait_for_timeout(3500)
                    if found_pid:
                        break

            if found_pid:
                used_permits.add(found_pid)
                r["permit_number"] = found_pid
                r["report_url"] = f"{GNR_URL}/permit/?permitID={found_pid.lower()}"
                filled += 1
                with open(REST_FILE, "w", encoding="utf-8") as f:
                    json.dump(rows, f, ensure_ascii=False, indent=2)
                print(f"[{idx}/{len(targets)}] ✅ {ko} ({r['id']}) -> {found_pid} 저장 완료")
            else:
                print(f"[{idx}/{len(targets)}] ⏭️ 미매칭: {ko} ({r['id']})")

        browser.close()

    print(f"\n🎉 JSON 기준 귀넷 permitID 재매칭 완료! 신규 확보: {filled}곳")


if __name__ == "__main__":
    main()
