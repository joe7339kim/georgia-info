import csv
import json
import os
import re
import shutil
import subprocess
import sys
from playwright.sync_api import sync_playwright
from extract_health_candidates import (
    MASTER_CSV,
    OUT_CANDIDATES,
    REST_JSON,
    extract_street_parts,
    get_core_tokens,
    load_plaza_cache,
    normalize_phone,
    query_portal_cached,
    safe_goto,
    score_candidate,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIAGNOSED = os.path.join(BASE_DIR, "raw_data", "diagnosed_unmatched.csv")
BAK_CSV = MASTER_CSV + ".bak"
TMP_CSV = MASTER_CSV + ".tmp"
GDA_SEARCH_URL = "https://" + "www.forms.agr.georgia" + ".gov/LicenseSearch"

GDA_KEYWORDS = ("떡집", "떡방", "베이커리", "제과", "반찬", "마트", "정육", "활어", "홀세일", "bakery", "rice cake", "market")
MART_KEYWORDS = ("h-mart", "h mart", "assi", "아씨", "mega", "메가", "zion", "시온")

def clean_gda_company_name(raw_comp):
    s = str(raw_comp or "").strip()
    m_dba = re.search(r"\bDBA(?:\s+AS)?\s+([^()]+)", s, re.IGNORECASE)
    if m_dba:
        s = m_dba.group(1).strip()
    s = re.sub(r"\b(?:INC|LLC|CORP|CO|LTD)\.?\b", "", s, flags=re.IGNORECASE).strip(" ,.-")
    return " ".join(w.capitalize() if len(w) > 2 else w.upper() for w in s.split())

def format_gda_expiry(raw_exp):
    s = str(raw_exp or "").strip()
    m = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{4})$", s)
    if m:
        return f"{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}"
    return s

def should_update_en_name(cur_en, new_en):
    if not new_en or len(new_en) < 3:
        return False
    cur = str(cur_en or "").strip()
    if not cur:
        return True
    # 기존 en_name이 띄어쓰기 없는 단일 한글 로마자 표기(예: Poongnyun)이고 새 영문 간판명이 명확할 때 업데이트
    if " " not in cur and " " in new_en:
        return True
    return False

def load_same_address_index():
    by_num = {}
    if os.path.exists(REST_JSON):
        with open(REST_JSON, "r", encoding="utf-8") as f:
            for item in json.load(f):
                num, _ = extract_street_parts(item.get("address", ""))
                if num:
                    by_num.setdefault(num, []).append(
                        f"{item.get('ko_name')} ({item.get('score_or_grade') or '미확보'})"
                    )
    return by_num

def rule_based_diagnose(row, cands, same_addr_map):
    ko = row.get("ko_name", "")
    en = row.get("en_name", "")
    addr = row.get("address", "")
    spec = row.get("specialty", "")
    city = row.get("city", "")
    county = row.get("county", "")
    num, _ = extract_street_parts(addr)

    combined_low = f"{ko} {en} {addr} {spec}".lower()
    reasons = []
    recommended_action = "구글맵/웹 수동확인"
    is_gda_suspect = False

    is_mart = any(m in combined_low for m in MART_KEYWORDS)
    is_gda_type = any(k in combined_low for k in GDA_KEYWORDS)
    if is_mart and is_gda_type:
        reasons.append("대형마트 내 베이커리/떡집/반찬 (농무부 GDA 관할 유력)")
        recommended_action = "농무부(GDA) 지정 추천"
        is_gda_suspect = True
    elif is_gda_type:
        reasons.append("제과/떡집/반찬 업종 (농무부 GDA 또는 시/카운티 별도 기준 가능성)")
        recommended_action = "구글맵/GDA 검증 검토"
        is_gda_suspect = True

    if city.lower() == "suwanee" and county.lower() == "fulton":
        reasons.append("도시(Suwanee)와 카운티(Fulton) 불일치 (Forsyth 또는 Gwinnett 가능성)")
        recommended_action = "카운티 수정 후 재검색"
    elif city.lower() == "johns creek" and "suwanee" in addr.lower():
        reasons.append("Johns Creek / Suwanee(Forsyth) 경계 도로 의심 (McGinnis Ferry 등)")
        recommended_action = "카운티(Forsyth/Fulton) 확인"

    siblings = [s for s in same_addr_map.get(num, []) if not s.startswith(ko)]
    if siblings:
        reasons.append(f"동일 번지({num}) 타 업소 존재: {', '.join(siblings[:3])}")

    if cands:
        top = cands[0]
        reasons.append(f"최고후보 {top.get('confidence')}점: {top.get('raw_header', '')[:45]}")

    diag_str = " / ".join(reasons) if reasons else "보건국 DB 미검색 (상호명 차이 또는 폐업/신규 의심)"
    return diag_str, recommended_action, is_gda_suspect

def init_gda_form(page):
    safe_goto(page, GDA_SEARCH_URL)
    page.locator(".k-dropdownlist, .k-picker").first.click()
    page.wait_for_timeout(800)
    page.locator("ul[role=listbox] li").filter(has_text="Food Establishment Licenses").first.click()
    page.wait_for_timeout(800)

def query_gda_license(page, row):
    city = row.get("city", "").strip()
    num, _ = extract_street_parts(row.get("address", ""))
    tokens = get_core_tokens(f"{row.get('search_keyword', '')} {row.get('en_name', '')}")

    attempts = []
    if num:
        attempts.append(("", num, city))
    if tokens:
        attempts.append((tokens[0], "", city))

    for biz_q, addr_q, city_q in attempts:
        try:
            page.locator("#ktxtBusinessName").fill(biz_q or "")
            page.locator("#ktxtAddress").fill(addr_q or "")
            page.locator("#ktxtCity").fill(city_q or "")

            page.locator("#kBtnSearch").click()
            page.wait_for_timeout(3500)

            rows = page.locator("tbody.k-table-tbody tr")
            cnt = rows.count()
            hits = []
            for idx in range(min(cnt, 10)):
                cells = [c.strip() for c in rows.nth(idx).locator("td").all_inner_texts()]
                if len(cells) >= 6 and "no items" not in cells[0].lower():
                    hits.append({
                        "type": cells[0],
                        "license": cells[1],
                        "company": cells[2],
                        "address": cells[4],
                        "expiry": cells[11] if len(cells) > 11 else "",
                    })
            if hits:
                return hits
        except Exception:
            continue
    return []
def apply_gda_updates(gda_updates, cand_groups):
    if not gda_updates:
        return 0
    shutil.copy2(MASTER_CSV, BAK_CSV)
    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        headers = list(reader.fieldnames or [])
        rows = list(reader)

    for col in ("regulator", "health_exact_name", "permit_number"):
        if col not in headers:
            headers.append(col)
            for r in rows:
                r[col] = ""

    applied = 0
    for r_idx, info in gda_updates.items():
        if 1 <= r_idx <= len(rows):
            r = rows[r_idx - 1]
            r["regulator"] = "GDA"
            r["health_exact_name"] = ""
            lic = str(info.get("license") or "").strip()
            exp = format_gda_expiry(info.get("expiry", ""))
            if lic and exp:
                r["permit_number"] = f"GDA-{lic}|{exp}"
            elif lic:
                r["permit_number"] = f"GDA-{lic}"
            else:
                r["permit_number"] = ""
            cleaned_en = clean_gda_company_name(info.get("company", ""))
            if should_update_en_name(r.get("en_name", ""), cleaned_en):
                r["en_name"] = cleaned_en
                r["search_keyword"] = cleaned_en
            applied += 1

    with open(TMP_CSV, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=headers)
        w.writeheader()
        w.writerows(rows)
    os.replace(TMP_CSV, MASTER_CSV)

    # health_candidates.json 완료 표시
    for grp in cand_groups.values():
        if grp.get("row_index") in gda_updates:
            grp["reviewed"] = True
    with open(OUT_CANDIDATES, "w", encoding="utf-8") as f:
        json.dump(cand_groups, f, ensure_ascii=False, indent=2)

    # 실서비스 data/restaurants.json 즉시 동기화
    subprocess.run(
        [sys.executable, os.path.join(BASE_DIR, "sync_all_restaurants.py"), "--sync-only"],
        cwd=BASE_DIR,
        check=False,
    )
    return applied

def save_report(report_rows):
    fields = [
        "row_index",
        "ko_name",
        "en_name",
        "city",
        "county",
        "address",
        "recommended_action",
        "gda_license_check",
        "diagnosis",
    ]
    with open(OUT_DIAGNOSED, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(report_rows)

def main():
    online_mode = "--online" in sys.argv
    check_gda = "--check-gda" in sys.argv or "--apply-gda" in sys.argv
    apply_gda = "--apply-gda" in sys.argv
    limit = 15
    for arg in sys.argv:
        if arg.startswith("--limit="):
            limit = int(arg.split("=")[1])

    if not os.path.exists(OUT_CANDIDATES):
        print("⚠️ health_candidates.json 파일이 없습니다.")
        return

    with open(OUT_CANDIDATES, "r", encoding="utf-8") as f:
        cand_groups = json.load(f)

    master_by_idx = {}
    with open(MASTER_CSV, "r", encoding="utf-8-sig") as f:
        for idx, row in enumerate(csv.DictReader(f), 1):
            master_by_idx[idx] = row

    weak_targets = []
    for key, grp in sorted(cand_groups.items(), key=lambda x: x[1].get("row_index", 0)):
        r_idx = grp.get("row_index")
        m_row = master_by_idx.get(r_idx)
        if not m_row:
            continue
        reg = m_row.get("regulator", "").strip().upper()
        exact = m_row.get("health_exact_name", "").strip()
        if reg in ("GDA", "DELETE") or exact:
            continue

        cands = grp.get("candidates") or []
        max_conf = max((int(c.get("confidence", 0)) for c in cands), default=0)
        if max_conf <= 60:
            weak_targets.append((r_idx, m_row, cands))

    if not weak_targets:
        print("✅ 진단이 필요한 미매칭/저신뢰도 업소가 없습니다.")
        return

    same_addr_map = load_same_address_index()
    report_rows = []
    gda_updates = {}

    if not online_mode and not check_gda:
        print(f"🩺 오프라인 빠른 원인 진단 시작 (외부 접속 0회 | 대상 {len(weak_targets)}곳)...")
        for r_idx, m_row, cands in weak_targets:
            diag_text, rec_action, _ = rule_based_diagnose(m_row, cands, same_addr_map)
            report_rows.append({
                "row_index": r_idx,
                "ko_name": m_row.get("ko_name", "").strip(),
                "en_name": m_row.get("en_name", ""),
                "city": m_row.get("city", ""),
                "county": m_row.get("county", ""),
                "address": m_row.get("address", ""),
                "recommended_action": rec_action,
                "gda_license_check": "미조회 (오프라인 모드)",
                "diagnosis": diag_text,
            })
        save_report(report_rows)
        print(f"✅ 오프라인 진단 완료! 총 {len(report_rows)}건 리포트 저장 -> {OUT_DIAGNOSED}")
        return

    plaza_cache = load_plaza_cache()
    gnr_url = "https://" + "inspections.myhealthdepartment" + ".com/gwinnett-ga"
    ga_url = "https://" + "ga.healthinspections" + ".us/stateofgeorgia/"

    print(f"🩺 전체 {len(weak_targets)}곳 케이스 분류 시작 (GDA 조회: {'ON' if check_gda else 'OFF'}, 자동반영: {'ON' if apply_gda else 'OFF'}, 한도: {limit}건)...")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            ignore_https_errors=True,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        )
        gda_page = None
        gnr_page = None
        ga_page = None
        gda_checked = 0
        alt_checked = 0

        for i, (r_idx, m_row, cands) in enumerate(weak_targets, 1):
            ko = m_row.get("ko_name", "").strip()
            city = m_row.get("city", "").strip()
            county = m_row.get("county", "").strip()
            num, _ = extract_street_parts(m_row.get("address", ""))
            tokens = get_core_tokens(f"{m_row.get('search_keyword', '')} {m_row.get('en_name', '')}")
            target_phone = normalize_phone(m_row.get("phone", ""))

            diag_text, rec_action, is_gda_suspect = rule_based_diagnose(m_row, cands, same_addr_map)
            gda_status = "대상 아님"

            if check_gda and is_gda_suspect:
                if gda_checked < limit:
                    if gda_page is None:
                        gda_page = context.new_page()
                        init_gda_form(gda_page)
                    gda_hits = query_gda_license(gda_page, m_row)
                    gda_checked += 1
                    if gda_hits:
                        first = gda_hits[0]
                        gda_status = f"✅ 등록확인: {first['company']} [#{first['license']}, 만료:{first['expiry']}]"
                        rec_action = "농무부(GDA) 자동 확정 완료" if apply_gda else "농무부(GDA) 공식 등록 확인됨 -> GDA 지정"
                        gda_updates[r_idx] = first
                    else:
                        gda_status = "❌ GDA 미등록 (0건)"
                        rec_action = "DPH·GDA 양쪽 미등록 (법인명/폐업 확인)"
                    print(f"[GDA {gda_checked}/{limit}] #{r_idx} {ko} -> {gda_status}")
                else:
                    gda_status = "대기 (--limit 초과로 미조회)"

            if online_mode and tokens and alt_checked < limit:
                alt_portal = "GA" if county.lower() == "gwinnett" else "GNR"
                try:
                    if alt_portal == "GA":
                        if ga_page is None:
                            ga_page = context.new_page()
                            safe_goto(ga_page, ga_url)
                        raw_alt, _ = query_portal_cached(ga_page, "GA", tokens[0], plaza_cache, city=city)
                    else:
                        if gnr_page is None:
                            gnr_page = context.new_page()
                            safe_goto(gnr_page, gnr_url)
                        raw_alt, _ = query_portal_cached(gnr_page, "GNR", tokens[0], plaza_cache)
                    alt_checked += 1

                    for ac in raw_alt:
                        conf, _ = score_candidate(ac, city, num, tokens, target_phone=target_phone)
                        if conf >= 70:
                            diag_text = f"[{alt_portal} 포털 발견({conf}점)] {ac.get('raw_header', '')[:45]} | {diag_text}"
                            rec_action = f"카운티 변경({alt_portal} 관할) 후 재검색"
                            break
                except SystemExit:
                    print("🛑 403 차단 감지 -> 즉시 중단하고 지금까지의 결과를 저장합니다.")
                    break
                except Exception:
                    pass

            report_rows.append({
                "row_index": r_idx,
                "ko_name": ko,
                "en_name": m_row.get("en_name", ""),
                "city": city,
                "county": county,
                "address": m_row.get("address", ""),
                "recommended_action": rec_action,
                "gda_license_check": gda_status,
                "diagnosis": diag_text,
            })

        browser.close()

    if apply_gda and gda_updates:
        cnt_applied = apply_gda_updates(gda_updates, cand_groups)
        print(f"💾 GDA 공식 등록 확인 {cnt_applied}곳 -> master_restaurants.csv 및 restaurants.json 즉시 반영 완료!")

    save_report(report_rows)
    print(f"✅ 전체 {len(report_rows)}건 리포트 저장 완료 -> {OUT_DIAGNOSED}")

if __name__ == "__main__":
    main()
