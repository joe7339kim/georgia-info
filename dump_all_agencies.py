from collections import Counter
from datetime import datetime
import json
import os
import random
import re
import subprocess
import sys
from playwright.sync_api import sync_playwright

from safe_io import safe_write_json
from sync_all_restaurants import (
    BASE_DIR,
    MASTER_JSON,
    OUT_REST_JSON,
    apply_score_update,
    extract_num,
    extract_permit_number,
    get_core_tokens,
    is_verified_match,
    load_inspection_history,
    parse_raw_details,
    save_inspection_history,
    to_clean_str,
    to_iso_date,
)
from fetch_detailed_inspections import (
    GA_BASE_URL,
    GNR_BASE_URL,
    UUID_RE,
    fetch_dph_permit_history,
    fetch_gnr_permit_history,
)
from diagnose_unmatched import (
    clean_gda_company_name,
    format_gda_expiry,
    init_gda_form,
    should_update_en_name,
)

DUMP_DIR = os.path.join(BASE_DIR, "raw_data", "dumps")
GNR_DUMP_JSON = os.path.join(DUMP_DIR, "gnr_dump.json")
DPH_DUMP_JSON = os.path.join(DUMP_DIR, "dph_dump.json")
GDA_DUMP_JSON = os.path.join(DUMP_DIR, "gda_dump.json")

DEFAULT_GDA_CITIES = [
    "Duluth",
    "Suwanee",
    "Johns Creek",
    "Doraville",
    "Buford",
    "Alpharetta",
    "Cumming",
    "Norcross",
    "Atlanta",
    "Lawrenceville",
]


def load_json_safe(path, default):
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def collect_target_geo(restaurants):
    gnr_cities = set()
    dph_zips = Counter()
    gda_cities = set(DEFAULT_GDA_CITIES)

    for r in restaurants:
        county = to_clean_str(r.get("county")).lower()
        city = to_clean_str(r.get("city"))
        addr = to_clean_str(r.get("address"))
        is_gda = "GDA" in str(r.get("score_or_grade", "")) or str(r.get("status_color", "")) == "blue"

        if city:
            gda_cities.add(city)
        if is_gda:
            continue

        if county == "gwinnett":
            if city:
                gnr_cities.add(city.upper())
        else:
            m_zip = re.search(r"\b(3\d{4})\b", addr)
            if m_zip:
                dph_zips[m_zip.group(1)] += 1

    ordered_zips = [z for z, _ in dph_zips.most_common()]
    return sorted(gnr_cities), ordered_zips, sorted(gda_cities)

import calendar

def dump_gnr_feed(page, gnr_cities, max_loads_per_city=24):
    print(f"\n📥 [1/3 GNR 덤프] 귀넷 보건국 백엔드 JSON API 최근 {max_loads_per_city}개월 월별 전수 덤프 시작...")
    existing = load_json_safe(GNR_DUMP_JSON, {})
    added_or_updated = 0

    page.goto(GNR_BASE_URL, timeout=30000, wait_until="domcontentloaded")
    page.wait_for_timeout(2000)
    if "403 Forbidden" in page.inner_text("body"):
        raise RuntimeError("403_FORBIDDEN")

    # 현재 시점부터 과거 N개월 치 (시작일, 종료일) 구간 생성
    now = datetime.now()
    month_ranges = []
    y, m = now.year, now.month
    for _ in range(max_loads_per_city):
        last_day = calendar.monthrange(y, m)[1]
        start_str = f"{y:04d}-{m:02d}-01"
        end_str = now.strftime("%Y-%m-%d") if (y == now.year and m == now.month) else f"{y:04d}-{m:02d}-{last_day:02d}"
        month_ranges.append((start_str, end_str))
        m -= 1
        if m == 0:
            m = 12
            y -= 1

    page_size = 100
    for m_idx, (start_str, end_str) in enumerate(month_ranges, 1):
        month_hits = 0
        for page_idx in range(4):  # 월당 최대 400건까지 안전 조회
            start_offset = page_idx * page_size
            payload = {
                "task": "searchInspections",
                "data": {
                    "path": "gwinnett-ga",
                    "programName": "",
                    "filters": {
                        "date": f"{start_str} to {end_str}",
                        "purpose": "",
                        "county": "",
                        "city": "",
                        "score": "",
                        "letterGrade": "",
                    },
                    "start": start_offset,
                    "count": page_size,
                    "searchStr": "",
                    "lat": 0,
                    "lng": 0,
                    "sort": {},
                },
            }

            resp = page.request.post(
                "https://" + "inspections.myhealthdepartment" + ".com/",
                data=json.dumps(payload),
                headers={"Content-Type": "application/json"},
                timeout=30000,
            )
            if resp.status == 403:
                raise RuntimeError("403_FORBIDDEN")
            if not resp.ok:
                print(f"  ⚠️ GNR API 응답 오류 (HTTP {resp.status}) [{start_str}~{end_str}]")
                break

            res_json = resp.json()
            items = (
                res_json
                if isinstance(res_json, list)
                else (res_json.get("data") or res_json.get("results") or res_json.get("inspections") or [])
            )
            if isinstance(items, dict):
                items = items.get("results") or items.get("inspections") or items.get("items") or []

            if not items:
                break

            for it in items:
                if not isinstance(it, dict):
                    continue
                pid = to_clean_str(it.get("permitID") or it.get("permitId") or it.get("permit_id") or it.get("id")).upper()
                name = to_clean_str(it.get("establishmentName") or it.get("name") or it.get("facilityName"))
                addr = to_clean_str(it.get("address") or it.get("addressLine1") or it.get("streetAddress"))
                city = to_clean_str(it.get("city"))
                raw_date = to_clean_str(
                    it.get("lastInspectionDate")
                    or it.get("inspectionDate")
                    or it.get("inspDate")
                    or it.get("date")
                    or it.get("inspectedDate")
                )
                if not raw_date:
                    for v in it.values():
                        if isinstance(v, str) and re.search(r"\b(\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4})\b", v):
                            raw_date = v
                            break
                insp_date = to_iso_date(raw_date) if raw_date else ""
                if not re.match(r"^\d{4}-\d{2}-\d{2}$", insp_date):
                    insp_date = end_str

                raw_score = it.get("score") if it.get("score") is not None else it.get("inspectionScore")
                grade = to_clean_str(it.get("letterGrade") or it.get("grade")).upper()

                try:
                    score = int(float(str(raw_score)))
                except Exception:
                    continue
                if not (40 <= score <= 100):
                    continue
                if not grade:
                    grade = "A" if score >= 90 else ("B" if score >= 80 else "C")

                snum = extract_num(addr)
                key = pid if pid else f"GNR|{city.upper()}|{name.upper()}|{snum}"
                raw_summary = f"{name} | {addr}, {city}, GA | {insp_date} | {score} {grade}"

                prev = existing.get(key)
                prev_date = str((prev or {}).get("inspection_date", ""))
                if not prev or not re.match(r"^\d{4}-\d{2}-\d{2}$", prev_date) or insp_date > prev_date:
                    existing[key] = {
                        "permit_number": pid,
                        "exact_name": name,
                        "address": addr,
                        "city": city,
                        "inspection_date": insp_date,
                        "score": score,
                        "grade": grade,
                        "raw_text": raw_summary[:700],
                        "dumped_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    }
                    added_or_updated += 1
                    month_hits += 1            

            if len(items) < 25:
                break
            page.wait_for_timeout(random.randint(700, 1200))

        print(f"  · [{m_idx}/{len(month_ranges)}] {start_str} ~ {end_str} -> {month_hits}건 파싱")
        page.wait_for_timeout(random.randint(500, 900))

    safe_write_json(GNR_DUMP_JSON, existing)
    print(f"  ✅ [GNR 덤프] 누적 {len(existing)}곳 저장 완료 (이번 갱신 {added_or_updated}건) -> {GNR_DUMP_JSON}")
    return existing




def dump_dph_by_zips(page, zip_list, max_zips=15, max_pages_per_zip=1):
    records = load_json_safe(MASTER_JSON, [])
    extra_queries = []
    for r in records:
        if to_clean_str(r.get("verification_status")).lower() == "deleted":
            continue
        if to_clean_str(r.get("county")).lower() == "gwinnett":
            continue
        if "GDA" in str(r.get("score_or_grade", "")) or to_clean_str(r.get("regulator")).upper() == "GDA":
            continue
        if not to_clean_str(r.get("permit_number")):
            kw = (
                to_clean_str(r.get("health_exact_name"))
                or to_clean_str(r.get("search_keyword"))
                or to_clean_str(r.get("en_name"))
            )
            if kw:
                extra_queries.append(kw)
            # 상호명이 달라도 건물 주소로 찾기 위해 '번지수 + 도로명 첫 단어' 추가
            addr = to_clean_str(r.get("address"))
            m_street = re.match(r"^(\d+\s+[A-Za-z0-9]+)", addr)
            if m_street:
                extra_queries.append(m_street.group(1))

    # --dph-deep 플래그 사용 시 한인 밀집 상위 우편번호(30097, 30340, 30024, 30360, 30041, 30022, 30005)에 a~z 조합 생성
    deep_queries = []
    if "--dph-deep" in sys.argv:
        top_korean_zips = ["30097", "30340", "30024", "30360", "30041", "30022", "30005", "30318", "30339"]
        for z in top_korean_zips:
            for ch in "abcdefghijklmnopqrstuvwxyz":
                deep_queries.append(f"{z} {ch}")

    queries = list(dict.fromkeys(zip_list[:max_zips] + extra_queries + deep_queries))
    print(f"\n📥 [2/3 GA DPH 덤프] 우편번호 + 주소 + 확장 쿼리 총 {len(queries)}건 수집 시작...")
    existing = load_json_safe(DPH_DUMP_JSON, {})
    added_or_updated = 0

    for q_idx, query in enumerate(queries, 1):
        try:
            page.goto(GA_BASE_URL, timeout=30000, wait_until="domcontentloaded")
            page.wait_for_timeout(1600)
            if "403 Forbidden" in page.inner_text("body"):
                raise RuntimeError("403_FORBIDDEN")

            inp = page.get_by_placeholder("Name or zip code of establishment")
            inp.wait_for(state="visible", timeout=8000)
            inp.fill("")
            inp.fill(query)
            inp.press("Enter")
            page.wait_for_timeout(random.randint(2800, 4000))

            body = page.inner_text("body")
            if "403 Forbidden" in body:
                raise RuntimeError("403_FORBIDDEN")

            blocks = body.split("Last Inspection Score:")
            q_hits = 0
            for b_idx in range(len(blocks) - 1):
                # 이전 블록의 'Last Inspection Date' 이후 텍스트만 잘라서 앞 식당 정보 혼입 차단
                prev_tail = re.split(r"Last Inspection Date:\s*[\d-]+", blocks[b_idx])[-1]
                header_part = " ".join(prev_tail[-350:].split())
                score_part = " ".join(blocks[b_idx + 1][:180].split())
                combined = f"{header_part} | {score_part}"

                permit = extract_permit_number(combined)

                ms = re.search(r"^\s*(\d{2,3})", score_part)
                md = re.search(r"Last Inspection Date:\s*([\d-]+)", score_part)
                if not (permit and ms and md):
                    continue

                sc = int(ms.group(1))
                if not (50 <= sc <= 100):
                    continue
                gr = "A" if sc >= 90 else ("B" if sc >= 80 else "C")
                insp_date = to_iso_date(md.group(1))
                parsed = parse_raw_details(header_part)

                prev = existing.get(permit)
                if not prev or insp_date >= str(prev.get("inspection_date", "")):
                    existing[permit] = {
                        "permit_number": permit,
                        "exact_name": parsed.get("exact_name") or (prev or {}).get("exact_name", ""),
                        "phone": parsed.get("phone") or (prev or {}).get("phone", ""),
                        "zip": query[:5] if query[:5].isdigit() else (prev or {}).get("zip", ""),
                        "inspection_date": insp_date,
                        "score": sc,
                        "grade": gr,
                        "raw_text": combined[:700],
                        "dumped_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    }
                    added_or_updated += 1
                    q_hits += 1

            if q_hits > 0 or q_idx % 10 == 0:
                print(f"  · [{q_idx}/{len(queries)}] '{query}' -> {q_hits}건 파싱 (누적 {len(existing)}곳)")
            page.wait_for_timeout(random.randint(1500, 2500))
        except RuntimeError:
            raise
        except Exception as e:
            print(f"  ⚠️ '{query}' 조회 지연 건너뜀: {e}")

    safe_write_json(DPH_DUMP_JSON, existing)
    print(f"  ✅ [GA DPH 덤프] 누적 {len(existing)}곳 저장 완료 (이번 갱신 {added_or_updated}건) -> {DPH_DUMP_JSON}")
    return existing


def dump_gda_by_cities(page, cities, max_cities=12, max_pages_per_city=40):
    # 한인 밀집 주요 도시를 최우선 배치
    priority = [c for c in DEFAULT_GDA_CITIES if c in cities]
    others = [c for c in cities if c not in priority]
    targets = (priority + others)[:max_cities]

    print(f"\n📥 [3/3 GDA 농무부 덤프] 주요 도시 {len(targets)}곳 전체 페이지 소매식품 라이선스 수집 시작...")
    existing = load_json_safe(GDA_DUMP_JSON, {})
    init_gda_form(page)
    added_or_updated = 0

    for c_idx, city in enumerate(targets, 1):
        try:
            page.locator("#ktxtBusinessName").fill("")
            page.locator("#ktxtAddress").fill("")
            page.locator("#ktxtCity").fill(city)
            page.locator("#kBtnSearch").click()
            page.wait_for_timeout(3500)

            city_hits = 0
            for _ in range(max_pages_per_city):
                rows = page.locator("tbody.k-table-tbody tr")
                cnt = rows.count()
                for idx in range(cnt):
                    cells = [c.strip() for c in rows.nth(idx).locator("td").all_inner_texts()]
                    if len(cells) < 6 or "no items" in cells[0].lower():
                        continue
                    lic = to_clean_str(cells[1]).upper()
                    if not lic:
                        continue
                    exp = format_gda_expiry(cells[11] if len(cells) > 11 else "")
                    existing[lic] = {
                        "license": lic,
                        "type": cells[0],
                        "company": cells[2],
                        "cleaned_name": clean_gda_company_name(cells[2]),
                        "address": cells[4],
                        "city": city,
                        "expiration_date": exp,
                        "dumped_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    }
                    added_or_updated += 1
                    city_hits += 1

                # Kendo UI 다음 페이지 버튼 확인 (.k-disabled가 아니면 클릭)
                next_btn = page.locator(".k-pager-nav[aria-label*='next' i], a.k-pager-nav:has(.k-i-arrow-e, .k-svg-i-caret-alt-right)").first
                if next_btn.count() > 0:
                    cls = next_btn.get_attribute("class") or ""
                    aria_dis = next_btn.get_attribute("aria-disabled") or ""
                    if "k-disabled" not in cls and aria_dis != "true":
                        next_btn.click()
                        page.wait_for_timeout(2000)
                        continue
                break

            print(f"  · [{c_idx}/{len(targets)}] {city} -> 총 {city_hits}건 수집")
            page.wait_for_timeout(random.randint(1500, 2500))
        except Exception as e:
            print(f"  ⚠️ GDA {city} 조회 오류: {e}")

    safe_write_json(GDA_DUMP_JSON, existing)
    print(f"  ✅ [GDA 덤프] 누적 {len(existing)}곳 저장 완료 (이번 갱신 {added_or_updated}건) -> {GDA_DUMP_JSON}")
    return existing
PREVIEW_MATCH_JSON = os.path.join(DUMP_DIR, "matched_preview.json")


def match_missing_permits_from_dumps(gnr_dump, dph_dump, gda_dump, dry_run=False):
    mode_label = "미리보기(DRY-RUN: 실제 JSON 미반영)" if dry_run else "실제 반영"
    print(f"\n🔍 [오프라인 매칭 - {mode_label}] 로컬 덤프에서 미등록 업소 퍼밋/라이선스 대조 중 (접속 0회)...")
    records = load_json_safe(MASTER_JSON, [])
    matched_cnt = 0
    preview_list = []

    for row in records:
        status = to_clean_str(row.get("verification_status")).lower()
        reg = to_clean_str(row.get("regulator")).upper()
        if status == "deleted" or reg == "DELETE":
            continue
        if to_clean_str(row.get("permit_number")):
            continue

        city = to_clean_str(row.get("city"))
        county = to_clean_str(row.get("county")).lower()
        addr = to_clean_str(row.get("address"))
        snum = extract_num(addr)
        kw_list = list(dict.fromkeys([
            x for x in [
                to_clean_str(row.get("health_exact_name")),
                to_clean_str(row.get("search_keyword")),
                to_clean_str(row.get("en_name")),
            ] + [to_clean_str(a) for a in (row.get("alt_names") or [])]
            if x
        ]))
        if not snum or not kw_list:
            continue
        kw = kw_list[0]

        # A) GDA 관할 의심 또는 GDA 지정 업소 매칭
        if reg == "GDA" or status == "gda_verified":
            tokens = {t for k in kw_list for t in get_core_tokens(k) if len(t) >= 3}
            for lic, info in gda_dump.items():
                if extract_num(info.get("address", "")) != snum:
                    continue
                comp_low = info.get("company", "").lower()
                if any(t in comp_low for t in tokens):
                    exp = info.get("expiration_date", "")
                    new_permit = f"GDA-{lic}|{exp}" if exp else f"GDA-{lic}"
                    preview_list.append({
                        "master_index": row.get("master_index"),
                        "agency": "GDA",
                        "ko_name": row.get("ko_name"),
                        "our_address": addr,
                        "matched_name": info.get("company"),
                        "matched_address": info.get("address"),
                        "permit_number": new_permit,
                    })
                    print(
                        f"  🎯 [GDA 매칭] {row.get('ko_name')} | 우리주소: {addr}\n"
                        f"       ↳ 덤프상호: {info.get('company')} | 덤프주소: {info.get('address')} -> {new_permit}"
                    )
                    if not dry_run:
                        row["permit_number"] = new_permit
                        row["verification_status"] = "gda_verified"
                        row["regulator"] = "GDA"
                        if should_update_en_name(row.get("en_name", ""), info.get("cleaned_name", "")):
                            row["en_name"] = info["cleaned_name"]
                    matched_cnt += 1
                    break
            continue

        # B) 보건국(GNR / DPH) 로컬 덤프 매칭 (상호 + 번지수 + 도시 엄격 대조 및 중복 퍼밋 방지)
        used_permits = {
            to_clean_str(x.get("permit_number")).upper()
            for x in records
            if to_clean_str(x.get("permit_number"))
        }
        pool = gnr_dump.values() if county == "gwinnett" else dph_dump.values()
        agency_tag = "GNR" if county == "gwinnett" else "GA DPH"
        for entry in pool:
            new_permit = to_clean_str(entry.get("permit_number")).upper()
            if not new_permit or new_permit in used_permits:
                continue
            raw_txt = entry.get("raw_text", "")
            entry_exact = to_clean_str(entry.get("exact_name"))
            entry_addr = to_clean_str(entry.get("address")) or raw_txt
            if extract_num(entry_addr) != snum:
                continue
            target_text = f"{entry_exact} | {entry_addr} | {entry.get('city', city)}" if entry_exact else raw_txt
            if any(is_verified_match(target_text, city, snum, k) for k in kw_list):
                found_exact = entry_exact or kw

                preview_list.append({
                    "master_index": row.get("master_index"),
                    "agency": agency_tag,
                    "ko_name": row.get("ko_name"),
                    "our_address": addr,
                    "matched_name": found_exact,
                    "matched_raw": raw_txt[:140],
                    "permit_number": new_permit or "(exact_name 매칭)",
                })
                print(
                    f"  🎯 [{agency_tag} 매칭] {row.get('ko_name')} ({city}) | 우리주소: {addr}\n"
                    f"       ↳ 덤프상호: {found_exact} | 덤프정보: {raw_txt[:95]}... -> {new_permit or 'exact_name 확정'}"
                )
                if not dry_run:
                    if new_permit:
                        row["permit_number"] = new_permit
                    if found_exact and not row.get("health_exact_name"):
                        row["health_exact_name"] = found_exact
                matched_cnt += 1
                break

    if preview_list:
        safe_write_json(PREVIEW_MATCH_JSON, preview_list)
        print(f"  📋 매칭 비교 내역 {len(preview_list)}건 저장됨 -> {PREVIEW_MATCH_JSON}")

    if matched_cnt > 0:
        if dry_run:
            print(f"  ⏸️ [DRY-RUN 완료] {matched_cnt}곳 매칭 후보 확인됨. 실제 저장하려면 --dry-run 없이 실행하세요.")
        else:
            safe_write_json(MASTER_JSON, records)
            print(f"  💾 신규 매칭 {matched_cnt}곳 -> master_restaurants.json 실제 반영 완료!")
    else:
        print("  ℹ️ 로컬 덤프에서 새로 매칭된 미등록 업소가 없습니다.")
    return matched_cnt


def sync_and_detect_delta(restaurants, history, gnr_dump, dph_dump, dry_run=False):
    print("\n⚡ [증분 분석] 로컬 덤프와 현재 점수를 비교하여 변경된 업소만 추출 중...")
    delta_gnr = []
    delta_dph = []
    quick_updated = 0

    for item in restaurants:
        if "GDA" in str(item.get("score_or_grade", "")):
            continue
        permit = to_clean_str(item.get("permit_number")).upper()
        county = to_clean_str(item.get("county")).lower()
        dump_entry = None

        if county == "gwinnett":
            if permit:
                dump_entry = gnr_dump.get(permit)
            if not dump_entry:
                city_up = to_clean_str(item.get("city")).upper()
                snum = extract_num(item.get("address"))
                kw = to_clean_str(item.get("health_exact_name")) or to_clean_str(item.get("search_keyword")) or to_clean_str(item.get("en_name"))
                for g_val in gnr_dump.values():
                    if str(g_val.get("city", "")).upper() == city_up and is_verified_match(g_val.get("raw_text", ""), city_up, snum, kw):
                        dump_entry = g_val
                        break
        else:
            if permit:
                dump_entry = dph_dump.get(permit)

        if not dump_entry:
            continue

        dump_date = str(dump_entry.get("inspection_date") or "").strip()
        cur_date = str(item.get("updated_date") or "").strip()

        if re.match(r"^\d{4}-\d{2}-\d{2}$", dump_date) and (
            not re.match(r"^\d{4}-\d{2}-\d{2}$", cur_date) or dump_date > cur_date
        ):
            if dry_run:
                print(
                    f"  🔄 [점수 갱신 예정] {item.get('ko_name')} ({item.get('id')}): "
                    f"{item.get('score_or_grade')} [{cur_date}] -> {dump_entry['score']} / {dump_entry['grade']} [{dump_date}]"
                )
                quick_updated += 1
                if county == "gwinnett" and UUID_RE.match(permit):
                    delta_gnr.append(item)
                else:
                    delta_dph.append(item)
                continue

            changed = apply_score_update(
                item,
                int(dump_entry["score"]),
                dump_entry["grade"],
                dump_date,
                dump_entry.get("raw_text", ""),
                history=history,
            )
            if changed:
                quick_updated += 1
                if county == "gwinnett" and UUID_RE.match(permit):
                    delta_gnr.append(item)
                else:
                    delta_dph.append(item)

    if quick_updated > 0:
        if dry_run:
            print(f"  ⏸️ [DRY-RUN] 총 {quick_updated}곳 점수 갱신 예정 (실제 JSON 미수정)")
        else:
            safe_write_json(OUT_REST_JSON, restaurants)
            save_inspection_history(history)
            print(
                f"  ✅ 덤프 기반 최신 점수 {quick_updated}곳 즉시 반영 완료 "
                f"(상세 리포트 대상: GNR {len(delta_gnr)}곳, DPH {len(delta_dph)}곳)"
            )
    else:
        print("  ℹ️ 덤프 대비 날짜가 새로 갱신된 업소가 없습니다.")

    return delta_gnr, delta_dph
def fetch_delta_details(page, delta_gnr, delta_dph, history):
    total = len(delta_gnr) + len(delta_dph)
    if total == 0:
        return 0

    print(f"\n🔎 [상세 증분 수집] 점검일이 갱신된 {total}곳에 대해서만 상세 위반 조항 수집·번역 실행...")
    updated = 0

    for idx, item in enumerate(delta_gnr, 1):
        try:
            print(f"\n[GNR 증분 {idx}/{len(delta_gnr)}] {item['ko_name']} ({item['id']})")
            entries = fetch_gnr_permit_history(page, item)
            if entries:
                history[item["id"]] = entries
                save_inspection_history(history)
                updated += 1
            page.wait_for_timeout(random.randint(2500, 4500))
        except RuntimeError as e:
            if "403_FORBIDDEN" in str(e):
                print("🛑 [GNR] 403 차단 감지 -> 안전을 위해 즉시 중단")
                return updated
        except Exception as e:
            print(f"⚠️ [GNR] {item['ko_name']} 오류: {e}")

    for idx, item in enumerate(delta_dph, 1):
        try:
            print(f"\n[DPH 증분 {idx}/{len(delta_dph)}] {item['ko_name']} ({item['id']})")
            entries = fetch_dph_permit_history(page, item)
            if entries:
                history[item["id"]] = entries
                save_inspection_history(history)
                updated += 1
            page.wait_for_timeout(random.randint(2500, 4500))
        except RuntimeError as e:
            if "403_FORBIDDEN" in str(e):
                print("🛑 [DPH] 403 차단 감지 -> 안전을 위해 즉시 중단")
                return updated
        except Exception as e:
            print(f"⚠️ [DPH] {item['ko_name']} 오류: {e}")

    return updated


def main():
    os.makedirs(DUMP_DIR, exist_ok=True)
    offline_only = "--offline" in sys.argv
    dry_run = "--dry-run" in sys.argv
    skip_gda = "--no-gda" in sys.argv
    gnr_pages = 12
    dph_zips_limit = 15
    gda_cities_limit = 10

    for arg in sys.argv:
        if arg.startswith("--gnr-pages="):
            gnr_pages = int(arg.split("=")[1])
        elif arg.startswith("--dph-zips="):
            dph_zips_limit = int(arg.split("=")[1])
        elif arg.startswith("--gda-cities="):
            gda_cities_limit = int(arg.split("=")[1])

    restaurants = load_json_safe(OUT_REST_JSON, [])
    history = load_inspection_history()
    gnr_cities, ordered_zips, gda_cities = collect_target_geo(restaurants)

    if offline_only:
        gnr_dump = load_json_safe(GNR_DUMP_JSON, {})
        dph_dump = load_json_safe(DPH_DUMP_JSON, {})
        gda_dump = load_json_safe(GDA_DUMP_JSON, {})
        matched = match_missing_permits_from_dumps(gnr_dump, dph_dump, gda_dump, dry_run=dry_run)
        delta_gnr, delta_dph = sync_and_detect_delta(restaurants, history, gnr_dump, dph_dump, dry_run=dry_run)
        if not dry_run and (matched > 0 or delta_gnr or delta_dph):
            subprocess.run(
                [sys.executable, os.path.join(BASE_DIR, "sync_all_restaurants.py"), "--sync-only"],
                check=True,
            )
        return

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            ignore_https_errors=True,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        )
        page = context.new_page()

        try:
            gnr_dump = dump_gnr_feed(page, gnr_cities, max_loads_per_city=gnr_pages)
            dph_dump = dump_dph_by_zips(page, ordered_zips, max_zips=dph_zips_limit)
            gda_dump = (
                load_json_safe(GDA_DUMP_JSON, {})
                if skip_gda
                else dump_gda_by_cities(page, gda_cities, max_cities=gda_cities_limit)
            )

            matched = match_missing_permits_from_dumps(gnr_dump, dph_dump, gda_dump, dry_run=dry_run)
            if dry_run:
                sync_and_detect_delta(restaurants, history, gnr_dump, dph_dump, dry_run=True)
                print("\n🛡️ [DRY-RUN 종료] master_restaurants.json 및 data/*.json은 변경되지 않았습니다.")
                return

            if matched > 0:
                subprocess.run(
                    [sys.executable, os.path.join(BASE_DIR, "sync_all_restaurants.py"), "--sync-only"],
                    check=True,
                )
                restaurants = load_json_safe(OUT_REST_JSON, [])

            delta_gnr, delta_dph = sync_and_detect_delta(restaurants, history, gnr_dump, dph_dump, dry_run=False)
            detail_updated = fetch_delta_details(page, delta_gnr, delta_dph, history)

            if detail_updated > 0 or matched > 0:
                m_records = load_json_safe(MASTER_JSON, [])
                for mr in m_records:
                    rid = mr.get("id")
                    if rid in history and history[rid]:
                        latest = history[rid][0]
                        sc_str = f"{latest['score']} / {latest['grade']}"
                        mr["verified_score"] = sc_str
                        mr["score_or_grade"] = sc_str
                        mr["verified_date"] = latest["date"]
                        mr["updated_date"] = latest["date"]
                safe_write_json(MASTER_JSON, m_records)
                subprocess.run(
                    [sys.executable, os.path.join(BASE_DIR, "sync_all_restaurants.py"), "--sync-only"],
                    check=True,
                )
                print(f"\n🎉 통합 덤프 및 증분 동기화 완료! (신규 매칭: {matched}곳 / 상세 갱신: {detail_updated}곳)")
            else:
                print("\n✅ 모든 업소가 최신 상태입니다.")
        except RuntimeError as e:
            if "403_FORBIDDEN" in str(e):
                print("\n🛑 방화벽 403 차단 감지로 안전 종료되었습니다. (직전까지 수집된 덤프는 저장됨)")
        finally:
            browser.close()


if __name__ == "__main__":
    main()
