import csv
import json
import os
import random
import re
import sys
from playwright.sync_api import sync_playwright

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_REST_JSON = os.path.join(BASE_DIR, "data", "restaurants.json")
OUT_REPORT_CSV = os.path.join(BASE_DIR, "raw_data", "address_candidates_report.csv")


def extract_num(addr):
    m = re.match(r"^\s*(\d+)", str(addr))
    return m.group(1) if m else ""


def extract_street_query(addr):
    # 마침표(.), 쉼표(,) 등 특수문자 제거 후 번지수 + 도로명 핵심 1단어(예: "1960 Day")만 추출
    clean = str(addr).split(",")[0].strip()
    clean = re.sub(r"\b(Ste|Suite|Unit|Bldg|Apt|#)\s*[A-Za-z0-9-]+.*$", "", clean, flags=re.I).strip()
    clean = re.sub(r"[.,]", " ", clean)
    tokens = clean.split()
    return " ".join(tokens[:2]) if len(tokens) >= 2 else clean

def search_gnr_by_address(page, targets):
    if not targets:
        return []
    url = "https://" + "inspections.myhealthdepartment" + ".com/gwinnett-ga"
    page.goto(url, timeout=30000, wait_until="networkidle")
    page.wait_for_timeout(3000)

    results = []
    for idx, item in enumerate(targets, 1):
        city = item["city"]
        snum = extract_num(item["address"])
        addr_q = extract_street_query(item["address"])
        if not snum or not addr_q:
            continue

        for attempt in range(2):
            try:
                if "403 Forbidden" in page.inner_text("body"):
                    print(f"⏸️ [GNR {idx}/{len(targets)}] 403 일시 제한 -> 60초 대기...")
                    page.wait_for_timeout(60000)
                    page.goto(url, timeout=30000, wait_until="networkidle")
                    page.wait_for_timeout(3000)

                inp = page.get_by_placeholder("Search...").first
                inp.fill("")
                inp.fill(addr_q)
                page.get_by_role("button", name="Search").first.click()
                page.wait_for_timeout(random.randint(4500, 7500))

                body_text = page.inner_text("body")
                if "403 Forbidden" in body_text:
                    continue

                cards = body_text.split("View Inspection")
                matched_blocks = []
                for card in cards[:-1]:
                    chunk = " ".join(card[-420:].split())
                    if city.lower() in chunk.lower() and re.search(rf"\b{re.escape(snum)}\b", chunk):
                        matched_blocks.append(chunk)

                if matched_blocks:
                    print(f"[GNR {idx}/{len(targets)}] 🎯 {item['ko_name']} ({addr_q}) -> 후보 {len(matched_blocks)}건 발견")
                    for b in matched_blocks:
                        results.append({
                            "county": "Gwinnett",
                            "city": city,
                            "ko_name": item["ko_name"],
                            "en_name": item["en_name"],
                            "current_keyword": item.get("search_keyword", ""),
                            "address": item["address"],
                            "query_used": addr_q,
                            "candidate_count": len(matched_blocks),
                            "health_dept_raw_snippet": b,
                        })
                else:
                    print(f"[GNR {idx}/{len(targets)}] ⚪ 결과 없음 (GDA/폐업 후보): {item['ko_name']} ({addr_q})")
                break
            except Exception as e:
                print(f"⚠️ [GNR {idx}/{len(targets)}] 재시도: {e}")
                page.wait_for_timeout(5000)
    return results


def search_ga_by_address(page, targets):
    if not targets:
        return []
    url = "https://" + "ga.healthinspections" + ".us/stateofgeorgia/"
    page.goto(url, timeout=30000, wait_until="networkidle")
    page.wait_for_timeout(2500)

    results = []
    for idx, item in enumerate(targets, 1):
        city = item["city"]
        snum = extract_num(item["address"])
        addr_q = extract_street_query(item["address"])
        if not snum or not addr_q:
            continue

        try:
            inp = page.get_by_placeholder("Name or zip code of establishment")
            inp.fill("")
            inp.fill(addr_q)
            inp.press("Enter")
            page.wait_for_timeout(random.randint(3500, 5500))

            blocks = page.inner_text("body").split("Last Inspection Score:")
            matched_blocks = []
            for b_idx in range(len(blocks) - 1):
                header = " ".join(blocks[b_idx][-350:].split())
                score_part = " ".join(blocks[b_idx + 1][:120].split())
                if city.lower() in header.lower() and re.search(rf"\b{re.escape(snum)}\b", header):
                    matched_blocks.append(f"{header} | Score: {score_part}")

            if matched_blocks:
                print(f"[GA {idx}/{len(targets)}] 🎯 {item['ko_name']} ({addr_q}) -> 후보 {len(matched_blocks)}건 발견")
                for b in matched_blocks:
                    results.append({
                        "county": item["county"],
                        "city": city,
                        "ko_name": item["ko_name"],
                        "en_name": item["en_name"],
                        "current_keyword": item.get("search_keyword", ""),
                        "address": item["address"],
                        "query_used": addr_q,
                        "candidate_count": len(matched_blocks),
                        "health_dept_raw_snippet": b,
                    })
            else:
                print(f"[GA {idx}/{len(targets)}] ⚪ 결과 없음 (GDA/폐업 후보): {item['ko_name']} ({addr_q})")
        except Exception as e:
            print(f"⚠️ [GA {idx}/{len(targets)}] 조회 참고: {e}")
    return results


def main():
    limit = 0
    offset = 0
    county_filter = ""
    for arg in sys.argv:
        if arg.startswith("--limit="):
            limit = int(arg.split("=")[1])
        if arg.startswith("--offset="):
            offset = int(arg.split("=")[1])
        if arg.startswith("--county="):
            county_filter = arg.split("=")[1].strip().lower()

    with open(OUT_REST_JSON, "r", encoding="utf-8") as f:
        restaurants = json.load(f)

    unscored = [r for r in restaurants if "/" not in str(r.get("score_or_grade", ""))]
    if county_filter:
        unscored = [r for r in unscored if r.get("county", "").lower() == county_filter]
    if offset > 0:
        unscored = unscored[offset:]
    if limit > 0:
        unscored = unscored[:limit]

    gnr_targets = [r for r in unscored if r.get("county", "").lower() == "gwinnett"]
    ga_targets = [r for r in unscored if r.get("county", "").lower() != "gwinnett"]

    print(f"🔎 주소 역검색 시작 (총 {len(unscored)}곳 | 귀넷 GNR: {len(gnr_targets)}곳 / 주정부 GA: {len(ga_targets)}곳)")
    all_rows = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            ignore_https_errors=True,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        )
        page = context.new_page()
        all_rows.extend(search_gnr_by_address(page, gnr_targets))
        all_rows.extend(search_ga_by_address(page, ga_targets))
        browser.close()

    fieldnames = [
        "county", "city", "ko_name", "en_name", "current_keyword",
        "address", "query_used", "candidate_count", "health_dept_raw_snippet"
    ]
    write_header = not os.path.exists(OUT_REPORT_CSV) or offset == 0
    with open(OUT_REPORT_CSV, "a" if not write_header else "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if write_header:
            writer.writeheader()
        writer.writerows(all_rows)

    print(f"\n✅ 주소 역검색 완료! 총 {len(all_rows)}건의 후보 매칭 기록 -> {OUT_REPORT_CSV}")


if __name__ == "__main__":
    main()
