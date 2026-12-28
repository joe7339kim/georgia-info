import csv
import json
import os
import random
import re
import shutil
import sys
from playwright.sync_api import sync_playwright
from sync_all_restaurants import (
    MASTER_CSV,
    OUT_REST_JSON,
    extract_num,
    is_verified_match,
    parse_raw_details,
)

BAK_CSV = MASTER_CSV + ".bak"
TMP_CSV = MASTER_CSV + ".tmp"
GNR_UUID_REGEX = re.compile(
    r"permitID=([0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12})",
    re.IGNORECASE,
)


def save_csv(headers, rows):
    with open(TMP_CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)
    os.replace(TMP_CSV, MASTER_CSV)


def is_strict_card_match(card_chunk, city, snum, kw, exact_name=""):
    if not is_verified_match(card_chunk, city, snum, kw, exact_name=exact_name):
        return False
    # 프랜차이즈 다지점 오매칭 방지: 번지수가 있으면 카드 텍스트 내 번지수 일치 필수
    if snum and not re.search(rf"\b{re.escape(str(snum))}\b", card_chunk):
        return False
    return True


def search_and_find_card(page, query_str, city, snum, kw, effective_exact):
    inp = page.get_by_placeholder("Search...").first
    inp.fill("")
    inp.fill(query_str)
    page.get_by_role("button", name="Search").first.click()
    page.wait_for_timeout(random.randint(5500, 8000))

    body = page.inner_text("body")
    if "403 Forbidden" in body:
        print("🛑 검색 직후 403 차단 감지 -> 안전 중단합니다.")
        sys.exit(43)

    cards = body.split("View Inspection")
    for c_idx, card in enumerate(cards[:-1]):
        if is_strict_card_match(card[-600:], city, snum, kw, exact_name=effective_exact):
            return c_idx
    return -1


def main():
    limit = 25
    target_row = 0
    for arg in sys.argv:
        if arg.startswith("--limit="):
            limit = int(arg.split("=")[1])
        if arg.startswith("--row="):
            target_row = int(arg.split("=")[1])

    scored_gnr_raw = {}
    if os.path.exists(OUT_REST_JSON):
        with open(OUT_REST_JSON, "r", encoding="utf-8") as f:
            for item in json.load(f):
                if item.get("county", "").lower() == "gwinnett" and "/" in str(item.get("score_or_grade", "")):
                    key = (item.get("ko_name", "").strip(), extract_num(item.get("address", "")))
                    scored_gnr_raw[key] = parse_raw_details(item.get("raw_details", ""))["exact_name"]

    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        headers = list(reader.fieldnames or [])
        rows = list(reader)

    for col in ("health_exact_name", "permit_number"):
        if col not in headers:
            headers.append(col)
            for r in rows:
                r[col] = ""

    used_permits = {
        r.get("permit_number", "").strip().upper()
        for r in rows
        if r.get("permit_number", "").strip()
    }

    targets = []
    for idx, r in enumerate(rows):
        if target_row and (idx + 1) != target_row:
            continue
        ko = r.get("ko_name", "").strip()
        snum = extract_num(r.get("address", ""))
        county = r.get("county", "").strip().lower()
        reg = r.get("regulator", "").strip().upper()
        permit = r.get("permit_number", "").strip()
        if county == "gwinnett" and reg not in ("GDA", "DELETE") and not permit and (ko, snum) in scored_gnr_raw:
            targets.append((idx, r, scored_gnr_raw[(ko, snum)]))

    print(f"🔎 점수 확보된 귀넷 업소 중 permitID 미기재: 총 {len(targets)}곳 (이번 실행 최대: {limit}곳)")
    if not targets:
        return

    shutil.copy2(MASTER_CSV, BAK_CSV)
    batch = targets[:limit]
    url = "https://" + "inspections.myhealthdepartment" + ".com/gwinnett-ga"

    filled = 0
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            ignore_https_errors=True,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        )
        page = context.new_page()
        page.goto(url, timeout=30000, wait_until="domcontentloaded")
        page.wait_for_timeout(3500)

        for step, (row_idx, r, raw_exact) in enumerate(batch, 1):
            ko = r["ko_name"].strip()
            city = r["city"].strip()
            snum = extract_num(r["address"])
            csv_exact = r.get("health_exact_name", "").strip()
            effective_exact = csv_exact or raw_exact
            raw_q = effective_exact if effective_exact else r.get("search_keyword", "").strip()
            kw = re.sub(r"[^A-Za-z0-9\s&'-]", " ", raw_q).strip()

            try:
                if "403 Forbidden" in page.inner_text("body"):
                    print("🛑 403 차단 감지 -> 안전 중단합니다.")
                    break

                # 1차: 공식명/키워드 검색 (번지수 일치 필수)
                matched_card_idx = search_and_find_card(page, kw, city, snum, kw, effective_exact)

                # 2차: 미매칭 시 주소 번지수로 보조 검색
                if matched_card_idx == -1 and snum and snum != kw:
                    matched_card_idx = search_and_find_card(page, snum, city, snum, kw, effective_exact)

                if matched_card_idx == -1:
                    print(f"[{step}/{len(batch)}] ⏭️ 미매칭 건너뜀: {ko} (검색어: {kw} / 번지: {snum})")
                    continue

                btns = page.get_by_text("View Inspection")
                if btns.count() > matched_card_idx:
                    target_btn = btns.nth(matched_card_idx)
                    href = target_btn.get_attribute("href") or ""
                    m_uuid = GNR_UUID_REGEX.search(href)

                    if not m_uuid:
                        prev_url = page.url
                        target_btn.click()
                        page.wait_for_function("url => window.location.href !== url", arg=prev_url, timeout=10000)
                        page.wait_for_timeout(random.randint(3500, 5000))
                        html = page.content()
                        if "403 Forbidden" in html:
                            print("🛑 상세 진입 시 403 차단 감지 -> 안전 중단합니다.")
                            break
                        m_uuid = GNR_UUID_REGEX.search(page.url) or GNR_UUID_REGEX.search(html)

                    if m_uuid:
                        permit_id = m_uuid.group(1).upper()
                        if permit_id in used_permits:
                            print(f"[{step}/{len(batch)}] ⚠️ {ko} 중복 permitID 감지({permit_id}) -> 저장 건너뜀")
                        else:
                            used_permits.add(permit_id)
                            rows[row_idx]["permit_number"] = permit_id
                            if not csv_exact and effective_exact:
                                rows[row_idx]["health_exact_name"] = effective_exact
                            save_csv(headers, rows)
                            filled += 1
                            extra = f" + 공식명({effective_exact})" if (not csv_exact and effective_exact) else ""
                            print(f"[{step}/{len(batch)}] ✅ {ko} -> {permit_id}{extra} 저장 완료")
                    else:
                        print(f"[{step}/{len(batch)}] ⚠️ {ko} 상세 HTML 내 permitID 미발견")

                    page.goto(url, timeout=30000, wait_until="domcontentloaded")
                    page.wait_for_timeout(3000)
            except SystemExit:
                raise
            except Exception as e:
                print(f"[{step}/{len(batch)}] ⚠️ {ko} 지연 ({e}) -> 목록 복구")
                page.goto(url, timeout=30000, wait_until="domcontentloaded")
                page.wait_for_timeout(3500)

        browser.close()

    print(f"\n🎉 귀넷 permitID 수집 완료! 신규 저장: {filled}곳")


if __name__ == "__main__":
    main()
