import csv
import json
import os
import random
import re
from playwright.sync_api import sync_playwright

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MASTER_CSV = os.path.join(BASE_DIR, "raw_data", "master_restaurants.csv")
REST_JSON = os.path.join(BASE_DIR, "data", "restaurants.json")
NEW_FOUND_TXT = os.path.join(BASE_DIR, "new_korean_plaza_restaurants.txt")

# 둘루스·스와니·뷰포드 핵심 한인 밀집 상권 번지 목록
PLAZA_HUBS = [
    ("2645", "Duluth"),   # 버클리 레이크 몰 (황소곱창, 소공동, 돈마을 등)
    ("2550", "Duluth"),   # 슈퍼 H마트 플라자 (장독대, 장터분식, 무봉리 등)
    ("1291", "Suwanee"),  # 아씨 플라자 (109 곰, 발리부대찌개, 소공동 등)
    ("3230", "Duluth"),   # 뉴코아 플라자 (애향, 홍콩반점, 단무지 등)
    ("2790", "Suwanee"),  # 스와니 타운센터 인근 (소들녘, 강서설렁탕, 모짜르트 등)
    ("3131", "Suwanee"),  # 로렌스빌-스와니 몰 (본본치킨, 소공동111, 카페베네 등)
    ("3585", "Duluth"),   # 피치트리 인더스트리얼 몰 (중국집 등)
    ("2180", "Duluth"),   # 두부마을·서라벌 일대
    ("3473", "Duluth"),   # 올드 노크로스·새틀라이트 한인 몰
    ("3350", "Buford"),   # 몰 오브 조지아 한인 몰
]

def extract_num(addr):
    m = re.match(r"^\s*(\d+)", str(addr))
    return m.group(1) if m else ""

def extract_suite(addr):
    m = re.search(r"(?:#|suite|ste|unit|bldg)\s*([a-z0-9-]+)", str(addr), re.I)
    return re.sub(r"[^a-z0-9]", "", m.group(1).lower()) if m else ""

def norm_letters(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())

def main():
    with open(REST_JSON, "r", encoding="utf-8") as f:
        items = json.load(f)

    url = "https://" + "inspections.myhealthdepartment" + ".com/gwinnett-ga"
    all_permits = []

    print(f"🔍 핵심 한인 상권 플라자 {len(PLAZA_HUBS)}곳 일괄 스캔 시작...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            ignore_https_errors=True,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        )
        page = context.new_page()
        page.goto(url, timeout=30000, wait_until="networkidle")
        page.wait_for_timeout(2500)

        for idx, (snum, city) in enumerate(PLAZA_HUBS, 1):
            inp = page.get_by_placeholder("Search...").first
            inp.fill("")
            inp.fill(snum)
            page.get_by_role("button", name="Search").first.click()
            page.wait_for_timeout(random.randint(4500, 6500))

            body = page.inner_text("body")
            if "403 Forbidden" in body:
                print("⏸️ 403 일시 제한 감지 -> 60초 대기 후 복구...")
                page.wait_for_timeout(60000)
                page.goto(url, timeout=30000, wait_until="networkidle")
                page.wait_for_timeout(2500)
                continue

            cards = body.split("View Inspection")
            cnt = 0
            for c in cards[:-1]:
                lines = [ln.strip() for ln in c.strip().split("\n") if ln.strip()]
                if len(lines) < 5:
                    continue
                tail = " | ".join(lines[-5:])
                if city.lower() not in tail.lower() or "Food" not in tail:
                    continue
                m_res = re.search(r"([A-Za-z]+\s+\d{1,2},\s+\d{4})\s*\|\s*(\d{2,3})\s*([ABCU])", tail)
                if m_res and 50 <= int(m_res.group(2)) <= 100:
                    from datetime import datetime
                    dt_iso = datetime.strptime(m_res.group(1), "%B %d, %Y").strftime("%Y-%m-%d")
                    all_permits.append({
                        "permit_name": lines[-5],
                        "permit_addr": lines[-4],
                        "city": city,
                        "snum": snum,
                        "suite": extract_suite(lines[-4]),
                        "score": int(m_res.group(2)),
                        "grade": m_res.group(3),
                        "date": dt_iso,
                        "raw": tail,
                    })
                    cnt += 1
            print(f"[{idx}/{len(PLAZA_HUBS)}] {city} {snum}번지 몰 스캔 완료 -> 음식점 퍼밋 {cnt}건 확보")

        browser.close()

    # 1. 기존 미수집 식당과 호수(Suite) 또는 영문 유사도로 매칭
    matched_count = 0
    matched_permits = set()

    for item in items:
        if "/" in str(item.get("score_or_grade", "")):
            continue
        i_city = item.get("city", "").lower()
        i_snum = extract_num(item.get("address", ""))
        i_suite = extract_suite(item.get("address", ""))
        i_kw = norm_letters(item.get("search_keyword", ""))

        for p_idx, pm in enumerate(all_permits):
            if pm["city"].lower() != i_city or pm["snum"] != i_snum:
                continue
            p_norm = norm_letters(pm["permit_name"])
            # 같은 건물 내에서 호수(Suite)가 정확히 일치하거나 영문 키워드가 포함될 경우 매칭
            suite_ok = (len(i_suite) >= 2 and i_suite == pm["suite"])
            name_ok = (len(i_kw) >= 4 and (i_kw in p_norm or p_norm in i_kw))
            if suite_ok or name_ok:
                sc, gr, dt = pm["score"], pm["grade"], pm["date"]
                item["en_name"] = pm["permit_name"].title()
                item["search_keyword"] = pm["permit_name"]
                item["score_or_grade"] = f"{sc} / {gr}"
                item["score_or_grade_en"] = f"{sc} / {gr}"
                item["status_color"] = "green" if sc >= 90 else ("yellow" if sc >= 80 else "red")
                item["updated_date"] = dt
                item["raw_details"] = pm["raw"]

                spec = item["dining_metrics"]["history"].split("·")[0].strip()
                item["dining_metrics"]["history"] = f"정기점검 · 최신 {sc}점 ({gr}등급)"
                item["dining_metrics"]["deduction"] = "Gwinnett 보건국 공식 검증"
                item["dining_metrics_en"]["history"] = f"Latest Inspection: {sc} ({gr})"
                item["dining_metrics_en"]["deduction"] = "Verified by Gwinnett Health Dept"

                phone_line = f"• 전화번호: {item['phone']}\n" if item.get("phone") else ""
                item["ai_summary"]["detailed_report"] = (
                    f"• 최신 검사 점수: {sc} / {gr}\n"
                    f"• 검사 일자: {dt}\n"
                    f"• 업종: {spec}\n"
                    f"{phone_line}"
                    f"• 등록 주소: {item['address']}"
                )
                item["ai_summary_en"]["detailed_report"] = (
                    f"• Latest Score: {sc} / {gr}\n"
                    f"• Inspection Date: {dt}\n"
                    f"• Category: {spec}\n"
                    f"• Address: {item['address']}"
                )
                matched_count += 1
                matched_permits.add(p_idx)
                print(f"  ✅ 추가 매칭 성공: {item['ko_name']} <-> {pm['permit_name']} ({sc} / {gr})")
                break

    with open(REST_JSON, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)

    # 2. 우리 DB에 없는 신규 발견 퍼밋 목록 저장
    unregistered = []
    existing_nums_suites = {(extract_num(x["address"]), extract_suite(x["address"])) for x in items}
    existing_names = {norm_letters(x["en_name"]) for x in items} | {norm_letters(x["search_keyword"]) for x in items}

    for p_idx, pm in enumerate(all_permits):
        if p_idx in matched_permits:
            continue
        p_norm = norm_letters(pm["permit_name"])
        if any(p_norm in en or en in p_norm for en in existing_names if len(en) >= 4):
            continue
        if pm["suite"] and (pm["snum"], pm["suite"]) in existing_nums_suites:
            continue
        unregistered.append(f"{pm['permit_name']} | {pm['permit_addr']} | {pm['score']} / {pm['grade']} [{pm['date']}]")

    with open(NEW_FOUND_TXT, "w", encoding="utf-8-sig") as nf:
        nf.write(f"=== 핵심 상권 몰 내 미등록 업소 후보 ({len(unregistered)}건) ===\n\n")
        nf.write("\n".join(unregistered))

    total_scored = sum(1 for x in items if "/" in str(x.get("score_or_grade", "")))
    print(f"\n🎉 상권 플라자 일괄 스캔 완료! 추가 매칭: {matched_count}곳 (전체 점수 공개: {total_scored}곳 / 300곳)")
    print(f"📄 미등록 신규 업소 후보 리포트 저장됨: {NEW_FOUND_TXT}")

if __name__ == "__main__":
    main()
