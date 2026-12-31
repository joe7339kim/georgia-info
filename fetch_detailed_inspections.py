from collections import Counter
from datetime import datetime, timedelta
from io import BytesIO
import json
import os
import random
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from urllib.parse import urljoin
from playwright.sync_api import sync_playwright
from pypdf import PdfReader
from sync_all_restaurants import (
    MAX_HISTORY_PER_ITEM,
    OUT_REST_JSON,
    extract_num,
    load_inspection_history,
    save_inspection_history,
    to_clean_str,
    to_iso_date,
)

def split_sentences_safely(text):
    s = str(text or "").strip()
    if not s:
        return []
    protected = re.sub(
        r"\b(deg|approx|max|min|hrs|hr|no|vs|etc|dept|inc|llc|mr|ms|dr|st|ave|rd|blvd)\.\s+",
        r"\1<DOT> ",
        s,
        flags=re.IGNORECASE,
    )
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", protected)
    return [p.replace("<DOT>", ".").strip() for p in parts if p.strip()]

def translate_to_ko(text):
    s = str(text or "").strip()
    if not s:
        return s

    chunks = []
    current = ""
    for sentence in split_sentences_safely(s):
        if len(current) + len(sentence) + 1 <= 800:
            current = f"{current} {sentence}".strip()
        else:
            if current:
                chunks.append(current)
            current = sentence
    if current:
        chunks.append(current)

    translated_parts = []
    base = "https://" + "translate.googleapis" + ".com/translate_a/single"
    for chunk in chunks:
        try:
            q = urllib.parse.quote(chunk)
            api_url = f"{base}?client=gtx&sl=en&tl=ko&dt=t&q={q}"
            req = urllib.request.Request(api_url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                part_ko = "".join(part[0] for part in data[0] if part and part[0]).strip()
                translated_parts.append(part_ko or chunk)
        except Exception as e:
            print(f"       (번역 참고: {e})")
            translated_parts.append(chunk)

    return " ".join(translated_parts).strip() or s

def sanitize_for_translation(text):
    s = str(text or "").strip()
    if not s:
        return ""
    # 1) 선행 서브 조항 번호 제거: '(b)1,2,3', '(a)(1)', '1,2,3 &' 등
    s = re.sub(r"^(?:,?\s*\([a-zA-Z0-9]+\)|[\d,\s&-]+)+(?=[A-Z])", "", s).strip()
    # 2) 'COS-removed...' / 'COS-discarded...' -> 'Removed...' / 'Discarded...'로 자연화
    s = re.sub(r"\bCOS\s*[-:]\s*([a-zA-Z]+)", lambda m: m.group(1).capitalize(), s, flags=re.IGNORECASE)
    # 3) 문장 중간/끝의 DPH·GNR 행정 꼬리표 및 등급 기호 제거
    s = re.sub(
        r"(?:\b(?:COS|Corrected On Site|New Violation|Repeat Violation|Consecutive Violation|Verified On Site)\b\.?|Correct(?:ed)?\s*By\s*:[^\n.]*|\((?:Pf|P|C)\)\.?)",
        " ",
        s,
        flags=re.IGNORECASE,
    )
    s = re.sub(r"\s{2,}", " ", s)
    s = re.sub(r"\s+\.", ".", s).strip(" .-")
    return s

def clean_translated_ko(text):
    s = str(text or "").strip()
    if not s:
        return s
    s = re.sub(r"^(?:,?\s*\([a-zA-Z0-9]+\)|[\d,\s&-]+)+", "", s).strip()
    s = re.sub(r"\s*\((?:PF|Pf|P|C|피|기음)\)\s*\.?", " ", s)
    s = re.sub(r"(?:\s*COS\b[\s:-]*|\s*새로운\s*위반\.?|\s*반복\s*위반\.?|\s*코레\b\.?)+", " ", s)

    ca_endings = [
        (r"버려졌는데\.?$", "폐기 조치되었습니다."),
        (r"폐기되었는데\.?$", "폐기 조치되었습니다."),
        (r"수정되었는데\.?$", "시정 조치되었습니다."),
        (r"교정되었는데\.?$", "시정 조치되었습니다."),
        (r"청소되었는데\.?$", "청소 조치되었습니다."),
        (r"제거되었는데\.?$", "제거 조치되었습니다."),
        (r"이동되었는데\.?$", "이동 조치되었습니다."),
        (r"보관되었는데\.?$", "재보관 조치되었습니다."),
        (r"교육받았는데\.?$", "현장 위생 교육을 실시했습니다."),
        (r"는데\.?$", "습니다."),
    ]

    lines = [ln.strip() for ln in s.splitlines() if ln.strip()]
    if len(lines) >= 2 and lines[-1].startswith("• 현장 시정 조치:"):
        ca_body = lines[-1].replace("• 현장 시정 조치:", "").strip()
        for pat, rep in ca_endings:
            ca_body = re.sub(pat, rep, ca_body)
        prev_joined = "\n".join(lines[:-1])
        prev_joined = re.sub(r"시정\s*조치\s*:\s*.*$", "", prev_joined).strip()
        s = f"{prev_joined}\n• 현장 시정 조치: {ca_body}" if prev_joined else f"• 현장 시정 조치: {ca_body}"
    else:
        fixed_lines = []
        for ln in lines:
            if ln.startswith("• 현장 시정 조치:"):
                ca_body = ln.replace("• 현장 시정 조치:", "").strip()
                for pat, rep in ca_endings:
                    ca_body = re.sub(pat, rep, ca_body)
                fixed_lines.append(f"• 현장 시정 조치: {ca_body}")
            else:
                fixed_lines.append(ln)
        s = "\n".join(fixed_lines)

    s = s.replace(
        "안전 식품의 조리 시간/온도 조절은 다음과 같이 냉각되어야 합니다.",
        "시간·온도 관리 대상 식품(TCS)은 조리 후 다음 기준에 따라 냉각해야 합니다.",
    )
    s = s.replace(
        "안전 식품에 대한 시간/온도 관리는",
        "시간·온도 관리 대상 식품(TCS)은",
    )
    s = re.sub(r"[ \t]{2,}", " ", s)
    s = re.sub(r"\s+\.", ".", s).strip()
    return s

GNR_BASE_URL = "https://" + "inspections.myhealthdepartment" + ".com/gwinnett-ga"
GA_BASE_URL = "https://" + "ga.healthinspections" + ".us/stateofgeorgia/"
UUID_RE = re.compile(r"^[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}$")

GNR_ITEM_TITLES_KO = {
    "1-2A": "공인 식품안전 관리자(CFSM) 배치 및 의무 이행",
    "1-2B": "공인 식품안전 관리자 자격증 게시",
    "2-1A": "질환·증상 직원의 업무 제한 및 배제 수칙 준수",
    "2-1B": "손 씻기 및 위생 수칙 준수",
    "2-1C": "즉석섭취식품(RTE) 맨손 접촉 금지 준수",
    "2-2A": "직원 건강 상태 관리 및 보고 절차",
    "2-2B": "올바른 음식 섭취, 시식, 음주 및 흡연 구역 준수",
    "2-2C": "눈·코·입 분비물 관리 및 위생 수칙",
    "2-2D": "손 씻기 시설(비누·종이타월·온수) 구비 및 접근성",
    "2-2E": "구토·설사 발생 시 오염 제거 응급대응 절차 구비",
    "3-1A": "승인된 출처의 안전한 식재료 사용",
    "3-1B": "식재료 입고 시 적정 온도 준수",
    "3-1C": "식재료 상태 양호 및 변질·오염 방지",
    "3-1D": "패류(조개류) 이력 태그 보관 및 기생충 사멸 기록 유지",
    "4-1A": "식재료 분리 보관 및 교차오염 방지",
    "4-1B": "반품·재사용 또는 오염된 음식의 적법한 폐기",
    "4-2A": "음식 덮개 사용 및 밀폐 보관 (교차오염 방지)",
    "4-2B": "조리 기구 및 식품 접촉면 세척·소독",
    "5-1A": "적정 조리 온도 및 재가열 온도 준수",
    "5-1B": "가열·조리 후 적정 온도 유지 기준",
    "5-2": "생식·덜 익힌 동물성 식품 소비자 주의문구 고지",
    "6-1A": "냉장 보관 온도(41°F 이하) 유지",
    "6-1B": "온장 보관 온도(135°F 이상) 유지",
    "6-1C": "조리 후 냉각 속도 및 온도 기준 준수",
    "6-1D": "시간 제어 보관(Time Control) 라벨링 및 폐기 기준",
    "6-2": "조리 완료 식품(RTE) 7일 보관 날짜 표시",
    "7-1": "노약자·병원 등 고위험군 대상 식품 안전 기준",
    "8-2A": "승인된 식품첨가물만 적정량 사용",
    "8-2B": "세제·살충제 등 독성 물질 분리 보관 및 라벨 표시",
    "9-2": "진공포장·훈제·초밥 산도 조절 등 특별 공정 계획 준수",
    "10A": "승인된 식수 사용 및 수질 기준 준수",
    "10B": "음용수·비음용수 배관 분리 및 역류 방지",
    "10C": "온수·냉수 적정 수압 및 공급 유지",
    "10D": "식품 용기 라벨링 및 원재료·알레르기 표기",
    "11A": "적정 냉각 및 해동 방법 준수",
    "11B": "조리·보관 온도 확인용 탐침 온도계 구비 및 영점 조정",
    "11C": "농산물·식재료 세척 기준 준수",
    "12A": "진열·셀프바 음식 오염 방지 보호막(스니즈가드)",
    "12B": "개인 위생, 머리망·모자 착용 및 청결한 복장",
    "12C": "행주·물수건 소독액 농도 및 위생적 보관",
    "12D": "과일·채소 세척 및 오염 방지 관리",
    "13A": "영업허가증, 최신 위생점검표 및 손 씻기 안내문 게시",
    "14A": "조리·배식 도구(국자·스쿱·집게) 위생적 보관",
    "14B": "일회용 식기·용기 위생적 보관 및 재사용 금지",
    "14C": "일회용 장갑 올바른 교체 및 사용",
    "14D": "식기류·조리도구 건조 및 청결 보관",
    "15A": "조리 기구, 냉장고 및 주방 설비 청결 유지",
    "15B": "식기세척기 및 3단 싱크대 세척·소독 농도/온도 유지",
    "15C": "비식품 접촉면(선반·후드·외부 표면) 청결 유지",
    "16A": "배수구·그리스 트랩 및 하수 설비 정상 작동",
    "16B": "화장실 위생 관리 및 환기·청결 유지",
    "16C": "쓰레기통 덮개 밀폐 및 외부 폐기물 구역 청결",
    "17A": "해충·설치류 유입 차단 및 방제 관리",
    "17B": "불필요한 물품 적치 금지 및 정리정돈",
    "17C": "바닥·벽·천장 등 시설 청결 및 보수",
    "17D": "주방 조명 조도 및 환기 후드 설비 유지",
    "18": "기타 공중보건 및 식품위생 관련 규정 준수",
}

def extract_text_from_report_url(context, page, url):
    if "myhealthdepartment.com" in url:
        dp = context.new_page()
        try:
            dp.goto(url, timeout=30000, wait_until="domcontentloaded")
            dp.wait_for_timeout(3500)
            txt = dp.inner_text("body")
            if "403 Forbidden" in txt:
                raise RuntimeError("403_FORBIDDEN")
            return txt
        finally:
            dp.close()

    resp = context.request.get(url, timeout=25000)
    if resp.status == 403:
        raise RuntimeError("403_FORBIDDEN")
    ctype = (resp.headers.get("content-type") or "").lower()
    raw_bytes = resp.body()

    if "pdf" in ctype or raw_bytes[:5] == b"%PDF-":
        reader = PdfReader(BytesIO(raw_bytes))
        return "\n".join(p.extract_text() or "" for p in reader.pages)

    dp = context.new_page()
    try:
        dp.goto(url, timeout=25000, wait_until="domcontentloaded")
        dp.wait_for_timeout(2500)
        txt = dp.inner_text("body")
        if "403 Forbidden" in txt:
            raise RuntimeError("403_FORBIDDEN")
        return txt
    finally:
        dp.close()

def parse_violations_from_report_text(text):
    violations = []
    clean_txt = re.sub(r"&nbsp;", " ", str(text or ""))

    # 패턴 A: 주정부 DPH (_report_full.cfm) 포맷
    dph_pattern = re.compile(
        r"\b(\d{1,2}(?:-\d{1,2})?[A-Z]?)\s+Violation\s+of\s+Code:\s*\[([^\]]+)\]\s*([\s\S]*?)(?=\b\d{1,2}(?:-\d{1,2})?[A-Z]?\s+Violation\s+of\s+Code:|\bRemarks\b|\bPerson in Charge\b|\Z)",
        re.IGNORECASE,
    )
    dph_matches = list(dph_pattern.finditer(clean_txt))
    if dph_matches:
        for m in dph_matches:
            item_no = m.group(1).upper().strip()
            code = m.group(2).strip()
            block = " ".join(m.group(3).split())

            is_repeat = "REPEAT VIOLATION" in block.upper()
            is_critical = item_no.startswith(("1-", "2-", "3-", "4-", "5-", "6-"))
            pts = 4 if is_critical else (2 if item_no.startswith(("10", "11", "12")) else 1)

            ca_split = re.split(r"Corrective\s*Action\s*:|\(CA\)", block, maxsplit=1, flags=re.IGNORECASE)
            raw_obs = ca_split[0].strip()
            raw_ca = ca_split[1].strip() if len(ca_split) > 1 else ""
            comment_en = raw_obs + (f"\nCorrective Action: {raw_ca}" if raw_ca else "")

            clean_obs = sanitize_for_translation(raw_obs)
            clean_ca = sanitize_for_translation(raw_ca)

            title_ko = GNR_ITEM_TITLES_KO.get(item_no, f"위생 점검 항목 ({item_no})")
            if is_repeat:
                title_ko += " [반복 위반]"

            obs_ko = translate_to_ko(clean_obs)
            ca_ko = translate_to_ko(clean_ca) if clean_ca else ""
            comment_ko = obs_ko
            if ca_ko:
                comment_ko += f"\n• 현장 시정 조치: {ca_ko}"
            comment_ko = clean_translated_ko(comment_ko)

            violations.append({
                "code": code,
                "points_deducted": pts,
                "is_critical": is_critical,
                "is_repeat": is_repeat,
                "title_en": f"{item_no} ({code})",
                "title_ko": title_ko,
                "comment_en": comment_en,
                "comment_ko": comment_ko,
            })
        return violations

    # 패턴 B: 귀넷 보건국(GNR) 리포트 포맷
    gnr_pattern = re.compile(
        r"\b(\d{1,2}(?:-\d{1,2})?[A-Z]?)\s*:\s*(\.\d+(?:\([a-zA-Z0-9]+\))+)\s*([\s\S]*?)(?=\n\s*\d{1,2}(?:-\d{1,2})?[A-Z]?\s*:\s*\.\d+|\n\s*(?:Inspection Comments|Additional Comments)|\Z)",
        re.IGNORECASE,
    )
    gnr_matches = list(gnr_pattern.finditer(clean_txt))
    if gnr_matches:
        for m in gnr_matches:
            item_no = m.group(1).upper().strip()
            sub_code = m.group(2).strip()
            full_code = f"511-6-1{sub_code}"
            block = m.group(3).strip()

            obs_raw = block.split("//")[0].strip()
            obs_no_ca = re.split(r"Corrective\s*Actions\s*:", obs_raw, maxsplit=1, flags=re.IGNORECASE)[0].strip()
            ca_match = re.search(r"Corrective Actions:\s*([\s\S]*?)(?://|$)", block, re.IGNORECASE)
            ca_raw = ca_match.group(1).strip() if ca_match else ""

            comment_en = obs_no_ca + (f"\nCorrective Actions: {ca_raw}" if ca_raw else "")

            clean_obs = sanitize_for_translation(obs_no_ca)
            clean_ca = sanitize_for_translation(ca_raw)

            is_repeat = "CONSECUTIVE VIOLATION" in block.upper()
            is_critical = "(P)" in block or "(C)" in block or item_no.startswith(("1-", "2-", "3-", "4-", "5-", "6-"))
            pts = 4 if item_no.startswith(("1-", "2-", "3-", "4-", "5-", "6-")) else (2 if item_no.startswith(("10", "11", "12")) else 1)

            title_ko = GNR_ITEM_TITLES_KO.get(item_no, f"위생 점검 항목 ({item_no})")
            if is_repeat:
                title_ko += " [연속 반복 위반]"

            obs_ko = translate_to_ko(clean_obs)
            ca_ko = translate_to_ko(clean_ca) if clean_ca else ""
            comment_ko = obs_ko
            if ca_ko:
                comment_ko += f"\n• 현장 시정 조치: {ca_ko}"
            comment_ko = clean_translated_ko(comment_ko)

            violations.append({
                "code": f"{item_no} ({full_code})",
                "points_deducted": pts,
                "is_critical": is_critical,
                "is_repeat": is_repeat,
                "title_en": f"{item_no}: {sub_code}",
                "title_ko": title_ko,
                "comment_en": comment_en,
                "comment_ko": comment_ko,
            })
        return violations

    # 패턴 C: 최신 GA DPH 포털 (MINOR / CRITICAL / PRIORITY 배지 + '카테고리 — 관찰내용' 포맷)
    modern_dph_pattern = re.compile(
        r"\b(MINOR|MAJOR|CRITICAL|PRIORITY(?:\s+FOUNDATION)?|CORE)\b\s+([^\n—-]+?)\s*[—–-]{1,2}\s*([^\n]+)",
        re.IGNORECASE,
    )
    modern_matches = list(modern_dph_pattern.finditer(clean_txt))
    if modern_matches:
        for m in modern_matches:
            sev = m.group(1).upper().strip()
            cat_en = " ".join(m.group(2).split()).strip()
            obs_en = " ".join(m.group(3).split()).strip()

            is_critical = sev in ("CRITICAL", "PRIORITY", "MAJOR")
            pts = 4 if is_critical else (2 if "FOUNDATION" in sev else 1)

            cat_ko = translate_to_ko(cat_en)
            obs_ko = clean_translated_ko(translate_to_ko(sanitize_for_translation(obs_en)))

            violations.append({
                "code": sev,
                "points_deducted": pts,
                "is_critical": is_critical,
                "is_repeat": "REPEAT" in obs_en.upper(),
                "title_en": f"{cat_en} ({sev})",
                "title_ko": f"{cat_ko} ({sev})",
                "comment_en": obs_en,
                "comment_ko": obs_ko,
            })
        return violations

    return violations

def fetch_gnr_permit_history(page, item):
    permit_id = to_clean_str(item.get("permit_number")).lower()
    if not UUID_RE.match(permit_id):
        return []

    permit_url = f"{GNR_BASE_URL}/permit/?permitID={permit_id}"
    print(f"  -> [GNR] 접속 중: {permit_url}")
    page.goto(permit_url, timeout=30000, wait_until="domcontentloaded")
    try:
        page.wait_for_selector("text=/View Inspection/i", timeout=12000)
    except Exception:
        pass
    page.wait_for_timeout(2000)

    body = page.inner_text("body")
    if "403 Forbidden" in body:
        raise RuntimeError("403_FORBIDDEN")

    links = page.locator("a:has-text('View Inspection'), button:has-text('View Inspection')")
    cnt = links.count()
    print(f"  -> [GNR] 감지된 검사 리포트 링크: {cnt}개")
    entries = []

    for idx in range(min(cnt, 5)):
        link = links.nth(idx)
        href = link.get_attribute("href") or ""
        card_text = ""
        for depth in (1, 2, 3):
            try:
                t = link.locator(f"xpath=ancestor::*[self::div or self::tr][{depth}]").inner_text()
                if re.search(r"[A-Za-z]+\s+\d{1,2},\s+\d{4}", t) and re.search(r"\b\d{2,3}\s*[ABCU]\b", t):
                    card_text = t
                    break
            except Exception:
                pass

        flat_text = " ".join(card_text.split())
        m = re.search(r"([A-Za-z]+\s+\d{1,2},\s+\d{4})\s*\|?\s*(\d{2,3})\s*([ABCU])\b", flat_text)
        if not m:
            continue

        insp_date = to_iso_date(m.group(1))
        score = int(m.group(2))
        grade = m.group(3)
        insp_type = "Follow-Up" if "follow" in card_text.lower() else "Routine"

        violations = []
        if href:
            full_href = href if href.startswith("http") else ("https://inspections.myhealthdepartment" + ".com" + href)
            print(f"     · {insp_date} ({score}/{grade}) 상세 리포트 파싱 중...")
            rep_text = extract_text_from_report_url(page.context, page, full_href)
            violations = parse_violations_from_report_text(rep_text)

        entries.append({
            "date": insp_date,
            "score": score,
            "grade": grade,
            "inspection_type": insp_type,
            "violation_count": len(violations),
            "summary_ko": (
                f"정기 점검 결과 총 {len(violations)}건의 위반/시정 사항이 기록되었습니다."
                if violations
                else ("해당 점검에서 지적된 위반 사항이 없습니다." if score >= 100 else "세부 감점 조항은 하단 보건국 원본 리포트에서 확인하실 수 있습니다.")
            ),
            "summary_en": (
                f"{len(violations)} violation(s) cited."
                if violations
                else ("No violations cited during this inspection." if score >= 100 else "Detailed violation notes could not be auto-extracted; please check the official report below.")
            ),
            "violations": violations,
        })

    entries.sort(key=lambda e: str(e.get("date", "")), reverse=True)
    return entries[:MAX_HISTORY_PER_ITEM]

def fetch_dph_permit_history(page, item):
    city = to_clean_str(item.get("city"))
    snum = extract_num(item.get("address"))
    exact_name = to_clean_str(item.get("health_exact_name"))
    permit_num = to_clean_str(item.get("permit_number"))
    base_kw = exact_name or to_clean_str(item.get("search_keyword")) or to_clean_str(item.get("en_name"))

    page.goto(GA_BASE_URL, timeout=30000, wait_until="domcontentloaded")
    page.wait_for_timeout(2500)
    if "403 Forbidden" in page.inner_text("body"):
        raise RuntimeError("403_FORBIDDEN")

    cnt = 0
    core_word = re.split(r"[\s-]+", exact_name or base_kw)[0]
    permit_matched = False
    name_targets = None

    if permit_num:
        try:
            print(f"  -> [DPH] 1순위 허가번호 검색 시도: '{permit_num}'")
            toggle = page.locator("text=/Additional Search Filters/i").first
            if toggle.count() > 0:
                toggle.click()
                page.wait_for_timeout(1200)
            p_inp = page.locator("#permit_number, input[name*='permit' i], input[id*='permit' i]").first
            p_inp.wait_for(state="visible", timeout=5000)
            p_inp.fill("")
            p_inp.fill(permit_num)
            p_inp.press("Enter")
            page.wait_for_timeout(random.randint(4000, 5500))

            body_after = page.inner_text("body")
            if "403 Forbidden" in body_after:
                raise RuntimeError("403_FORBIDDEN")

            match_kw = exact_name if len(core_word) <= 2 and exact_name else core_word
            name_targets = page.locator(f"text=/{re.escape(match_kw)}/i")
            cnt = name_targets.count()
            print(f"  -> [DPH] 허가번호 검색 결과 매칭 요소: {cnt}개")

            if 1 <= cnt <= 5 and permit_num.upper() in body_after.upper():
                permit_matched = True
            else:
                print("  -> [DPH] 허가번호 1:1 매칭 실패 -> 2순위 상호명 검색으로 전환")
                cnt = 0
        except RuntimeError:
            raise
        except Exception as e:
            print(f"  -> [DPH] 허가번호 필터 입력 생략 ({e})")
            cnt = 0

    if not permit_matched:
        page.goto(GA_BASE_URL, timeout=30000, wait_until="domcontentloaded")
        page.wait_for_timeout(2000)

        two_words = " ".join((exact_name or base_kw).split()[:2])
        search_candidates = []
        for cand_q in [
            exact_name,
            two_words,
            exact_name.replace(" ", "-") if " " in exact_name else "",
            base_kw.split()[0] if base_kw and len(base_kw.split()[0]) >= 3 else "",
        ]:
            if cand_q and cand_q not in search_candidates:
                search_candidates.append(cand_q)

        for q_try in search_candidates:
            print(f"  -> [DPH] 2순위 상호명 검색 시도: '{q_try}' ({city})")
            inp = page.get_by_placeholder("Name or zip code of establishment")
            inp.wait_for(state="visible", timeout=10000)
            inp.fill("")
            inp.fill(q_try)
            inp.press("Enter")
            page.wait_for_timeout(random.randint(4000, 5500))

            if "403 Forbidden" in page.inner_text("body"):
                raise RuntimeError("403_FORBIDDEN")

            name_targets = page.locator(f"text=/{re.escape(q_try)}/i")
            cnt = name_targets.count()
            print(f"  -> [DPH] 상호명 검색 결과 매칭 요소: {cnt}개")
            if 1 <= cnt <= 15:
                break
            cnt = 0
    if cnt == 0 or name_targets is None:
        return []

    for i in range(min(cnt, 10)):
        el = name_targets.nth(i)
        try:
            box_txt = el.locator("xpath=ancestor::*[self::div or self::tr or self::li][2]").inner_text()
        except Exception:
            box_txt = ""
        if (snum and snum in box_txt) or (city and city.lower() in box_txt.lower()) or (permit_num and permit_num in box_txt) or cnt == 1:
            try:
                el.click(timeout=5000)
                page.wait_for_timeout(3500)
                print("  -> [DPH] 해당 업소 상세 이력 펼침 완료")
                break
            except Exception:
                pass

    rep_links = page.locator("a[href*='_report_full'], a[href*='inspection'], a:has-text('Inspection Report')")
    r_cnt = rep_links.count()
    print(f"  -> [DPH] 감지된 검사 리포트 링크: {r_cnt}개")

    entries = []
    seen_urls = set()

    for i in range(min(r_cnt, 5)):
        rl = rep_links.nth(i)
        href = rl.get_attribute("href") or ""
        if not href:
            continue
        full_href = urljoin(page.url, href)
        if full_href in seen_urls:
            continue
        seen_urls.add(full_href)

        row_txt = ""
        for depth in (1, 2, 3, 4):
            try:
                t = rl.locator(f"xpath=ancestor::*[self::tr or self::div or self::li][{depth}]").inner_text()
                if re.search(r"\d{1,2}[-/]\d{1,2}[-/]\d{4}|\d{4}-\d{2}-\d{2}", t) and len(t) < 600:
                    row_txt = t
                    break
            except Exception:
                pass

        print(f"     · 리포트 #{i+1} 추출 중: {full_href[:75]}...")
        try:
            rep_text = extract_text_from_report_url(page.context, page, full_href)
        except RuntimeError:
            raise
        except Exception as e:
            print(f"       (리포트 접속 실패: {e})")
            continue

        clean_rep = " ".join(re.sub(r"&nbsp;", " ", rep_text).split())
        m_dt = re.search(r"Inspection\s*Date[:\s]*(\d{1,2}[-/]\d{1,2}[-/]\d{4}|\d{4}-\d{2}-\d{2})", clean_rep, re.IGNORECASE)
        if not m_dt:
            m_dt = re.search(r"\b(\d{1,2}[-/]\d{1,2}[-/]\d{4}|\d{4}-\d{2}-\d{2})\b", f"{row_txt} {clean_rep[:1500]}")

        m_sc = re.search(r"CURRENT\s*SCORE(?:\s*CURRENT\s*GRADE)?\s*[:\-]?\s*\b([5-9]\d|100)\b", clean_rep, re.IGNORECASE)
        if not m_sc:
            no_prev = re.sub(r"(?:Last|Prior|Previous)\s*Score\s*\d{2,3}", "", clean_rep[:2500], flags=re.IGNORECASE)
            m_sc = re.search(r"\b([5-9]\d|100)\s+([ABCU])\b", no_prev)

        if not (m_dt and m_sc):
            print("       (날짜/점수 파싱 불가 -> 건너뜀)")
            continue

        insp_date = to_iso_date(m_dt.group(1).replace("/", "-"))
        sc = int(m_sc.group(1))
        gr = "A" if sc >= 90 else ("B" if sc >= 80 else "C")
        insp_type = "Follow-Up" if "follow" in row_txt.lower() else "Routine"

        violations = parse_violations_from_report_text(rep_text)
        entries.append({
            "date": insp_date,
            "score": sc,
            "grade": gr,
            "inspection_type": insp_type,
            "violation_count": len(violations),
            "summary_ko": (
                f"정기 점검 결과 총 {len(violations)}건의 위반/시정 사항이 기록되었습니다."
                if violations
                else ("해당 점검에서 지적된 위반 사항이 없습니다." if sc >= 100 else "세부 감점 조항은 하단 보건국 원본 리포트에서 확인하실 수 있습니다.")
            ),
            "summary_en": (
                f"{len(violations)} violation(s) cited."
                if violations
                else ("No violations cited during this inspection." if sc >= 100 else "Detailed violation notes could not be auto-extracted; please check the official report below.")
            ),
            "violations": violations,
        })

    entries.sort(key=lambda e: str(e.get("date", "")), reverse=True)
    return entries[:MAX_HISTORY_PER_ITEM]

def has_detailed_history(history, rest_id):
    entries = history.get(rest_id, [])
    if not entries:
        return False
    top = entries[0]
    if any(isinstance(e.get("score"), int) and e["score"] < 100 and len(e.get("violations") or []) == 0 for e in entries):
        return False
    if len(entries) >= 2:
        return True
    return any("violations" in e for e in entries)

def get_priority_tier(score_str):
    s = str(score_str or "").strip()
    if s.startswith(("100", "9")):
        return 2
    if s.startswith("8"):
        return 1
    return 0

def build_dynamic_targets(restaurants):
    gnr_cities = set()
    gnr_by_permit = {}
    dph_zips = Counter()

    for r in restaurants:
        if "GDA" in str(r.get("score_or_grade", "")):
            continue
        county = str(r.get("county") or "").strip().lower()
        city = str(r.get("city") or "").strip().upper()
        permit = to_clean_str(r.get("permit_number")).upper()
        addr = str(r.get("address") or "")

        if county == "gwinnett":
            if city:
                gnr_cities.add(city)
            if UUID_RE.match(permit):
                gnr_by_permit[permit] = r
        else:
            m_zip = re.search(r"\b(3\d{4})\b", addr)
            if m_zip:
                dph_zips[m_zip.group(1)] += 1

    ordered_dph_zips = [z for z, _ in dph_zips.most_common()]
    return gnr_cities, gnr_by_permit, ordered_dph_zips

def scan_recent_gnr_feed(page, gnr_cities, gnr_by_permit, days=10, max_pages=6):
    if not gnr_by_permit:
        return []
    cutoff_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
    print(f"📡 [GNR 피드 스캔] 최근 {days}일({cutoff_date} 이후) 신규 점검 피드 탐색 (동적 도시 {len(gnr_cities)}곳 / 대상 허가ID {len(gnr_by_permit)}곳)")

    try:
        page.goto(GNR_BASE_URL, timeout=30000, wait_until="domcontentloaded")
        page.wait_for_timeout(3500)
        if "403 Forbidden" in page.inner_text("body"):
            print("🛑 [GNR 피드 스캔] 403 차단 감지 -> 피드 스캔 건너뜀")
            return []
    except Exception as e:
        print(f"⚠️ [GNR 피드 스캔] 초기 접속 지연 -> 건너뜀: {e}")
        return []

    matched_items = []
    seen_ids = set()
    uuid_href_re = re.compile(
        r"permitID=([0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12})",
        re.IGNORECASE,
    )

    for p_idx in range(1, max_pages + 1):
        links = page.locator("a:has-text('View Inspection')")
        cnt = links.count()
        if cnt == 0:
            break

        oldest_on_page = "9999-99-99"
        for i in range(cnt):
            link = links.nth(i)
            href = link.get_attribute("href") or ""
            card_text = ""
            for depth in (1, 2, 3):
                try:
                    t = link.locator(f"xpath=ancestor::*[self::div or self::tr][{depth}]").inner_text()
                    if re.search(r"[A-Za-z]+\s+\d{1,2},\s+\d{4}", t):
                        card_text = t
                        break
                except Exception:
                    pass

            flat = " ".join(card_text.split())
            m_dt = re.search(r"([A-Za-z]+\s+\d{1,2},\s+\d{4})", flat)
            if m_dt:
                iso_dt = to_iso_date(m_dt.group(1))
                if iso_dt < oldest_on_page:
                    oldest_on_page = iso_dt
                if iso_dt < cutoff_date:
                    continue

            flat_up = flat.upper()
            if gnr_cities and not any(c in flat_up for c in gnr_cities):
                continue

            m_pid = uuid_href_re.search(href)
            if m_pid:
                pid = m_pid.group(1).upper()
                if pid in gnr_by_permit:
                    rest = gnr_by_permit[pid]
                    if rest["id"] not in seen_ids:
                        seen_ids.add(rest["id"])
                        matched_items.append(rest)
                        print(f"  🎯 [피드 포착] {rest['ko_name']} ({rest['city']}) 신규 점검 감지!")

        if oldest_on_page < cutoff_date:
            print(f"  ⏹️ 기준일({cutoff_date}) 이전 항목 도달 (페이지 {p_idx}) -> 피드 스캔 종료")
            break

        next_btn = page.locator("button:has-text('Next'), a:has-text('Next'), button:has-text('Load More')").first
        if next_btn.count() > 0 and next_btn.is_enabled():
            next_btn.click()
            page.wait_for_timeout(random.randint(2500, 4000))
        else:
            break

    print(f"  -> 피드 스캔 결과: 최근 {days}일 내 신규 점검 포착 {len(matched_items)}곳")
    return matched_items
def clean_existing_history_file():
    history = load_inspection_history()
    fixed = 0
    for entries in history.values():
        if not isinstance(entries, list):
            continue
        for entry in entries:
            for v in entry.get("violations") or []:
                if not isinstance(v, dict):
                    continue
                t_ko = str(v.get("title_ko") or "")
                m_item = re.search(r"위생\s*점검\s*항목\s*\(([0-9A-Z-]+)\)", t_ko)
                if m_item and m_item.group(1) in GNR_ITEM_TITLES_KO:
                    new_t = GNR_ITEM_TITLES_KO[m_item.group(1)]
                    if "[반복 위반]" in t_ko:
                        new_t += " [반복 위반]"
                    v["title_ko"] = new_t
                    fixed += 1
                old_c = str(v.get("comment_ko") or "")
                new_c = clean_translated_ko(old_c)
                if new_c != old_c:
                    v["comment_ko"] = new_c
                    fixed += 1
    save_inspection_history(history)
    print(f"✅ 기존 inspection_history.json 잔여 노이즈 {fixed}건 정제 완료!")
    subprocess.run(
        [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "sync_all_restaurants.py"), "--sync-only"],
        check=True,
    )

def main():
    if "--clean-existing" in sys.argv:
        clean_existing_history_file()
        return

    gnr_limit = 10
    dph_limit = 5
    target_id = ""
    missing_only = "--missing-only" in sys.argv
    skip_feed = "--no-feed" in sys.argv

    for arg in sys.argv:
        if arg.startswith("--gnr="):
            gnr_limit = int(arg.split("=")[1])
        elif arg.startswith("--dph="):
            dph_limit = int(arg.split("=")[1])
        elif arg.startswith("--id="):
            target_id = arg.split("=", 1)[1].strip()

    with open(OUT_REST_JSON, "r", encoding="utf-8") as f:
        restaurants = json.load(f)

    history = load_inspection_history()
    gnr_cities, gnr_by_permit, ordered_dph_zips = build_dynamic_targets(restaurants)

    if target_id:
        gnr_samples = [r for r in restaurants if r.get("id") == target_id and r.get("county", "").lower() == "gwinnett"]
        dph_samples = [r for r in restaurants if r.get("id") == target_id and r.get("county", "").lower() != "gwinnett"]
    else:
        gnr_all = [
            r for r in restaurants
            if r.get("county", "").lower() == "gwinnett"
            and UUID_RE.match(to_clean_str(r.get("permit_number")))
            and "/" in str(r.get("score_or_grade", ""))
        ]
        dph_all = [
            r for r in restaurants
            if r.get("county", "").lower() != "gwinnett"
            and to_clean_str(r.get("permit_number"))
            and "/" in str(r.get("score_or_grade", ""))
            and "GDA" not in str(r.get("score_or_grade", ""))
        ]

        gnr_pool = [r for r in gnr_all if not missing_only or not has_detailed_history(history, r.get("id"))]
        dph_pool = [r for r in dph_all if not missing_only or not has_detailed_history(history, r.get("id"))]

        if missing_only:
            print(f"📊 미수집 잔여 대기열: GNR {len(gnr_pool)}곳 / DPH {len(dph_pool)}곳 (동적 DPH 주요 우편번호 {len(ordered_dph_zips)}개)")

        if missing_only and len(gnr_pool) == 0 and len(dph_pool) == 0:
            print("🔄 미수집 대기열이 0곳입니다! 3단계 우선순위(79점↓ → 80~89점 → 90점↑) 및 오래된 점검일 순으로 자동 재조회합니다.")
            gnr_pool = list(gnr_all)
            dph_pool = list(dph_all)

        gnr_pool.sort(key=lambda r: (get_priority_tier(r.get("score_or_grade")), str(r.get("updated_date") or "0000-00-00")))
        dph_pool.sort(key=lambda r: (get_priority_tier(r.get("score_or_grade")), str(r.get("updated_date") or "0000-00-00")))

        gnr_samples = gnr_pool[:gnr_limit]
        dph_samples = dph_pool[:dph_limit]

    print(f"🔎 상세 이력·위반 내역 수집 시작 (GNR 기본: {len(gnr_samples)}곳 / DPH: {len(dph_samples)}곳)")
    updated = 0

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            ignore_https_errors=True,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        )
        page = context.new_page()

        if not target_id and not skip_feed and gnr_limit > 0:
            feed_hits = scan_recent_gnr_feed(page, gnr_cities, gnr_by_permit, days=10, max_pages=6)
            if feed_hits:
                hit_ids = {r["id"] for r in feed_hits}
                merged = feed_hits + [r for r in gnr_samples if r["id"] not in hit_ids]
                gnr_samples = merged[:max(gnr_limit, len(feed_hits))]

        for idx, item in enumerate(gnr_samples, 1):
            try:
                print(f"\n[GNR {idx}/{len(gnr_samples)}] {item['ko_name']} ({item['id']})")
                entries = fetch_gnr_permit_history(page, item)
                if entries:
                    history[item["id"]] = entries
                    save_inspection_history(history)
                    updated += 1
                    v_cnt = sum(len(e.get("violations", [])) for e in entries)
                    print(f"✅ [GNR] {item['ko_name']} -> {len(entries)}회 이력 / 누적 위반 {v_cnt}건 확보")
                else:
                    print(f"⏭️ [GNR] {item['ko_name']} -> 상세 이력 없음")
                page.wait_for_timeout(random.randint(3000, 5000))
            except RuntimeError as e:
                if "403_FORBIDDEN" in str(e):
                    print("🛑 [GNR] 403 차단 감지 -> 안전을 위해 즉시 중단합니다.")
                    break
            except Exception as e:
                print(f"⚠️ [GNR] {item['ko_name']} 오류: {e}")

        for idx, item in enumerate(dph_samples, 1):
            try:
                print(f"\n[DPH {idx}/{len(dph_samples)}] {item['ko_name']} ({item['id']})")
                entries = fetch_dph_permit_history(page, item)
                if entries:
                    history[item["id"]] = entries
                    save_inspection_history(history)
                    updated += 1
                    v_cnt = sum(len(e.get("violations", [])) for e in entries)
                    print(f"✅ [DPH] {item['ko_name']} -> {len(entries)}회 이력 / 누적 위반 {v_cnt}건 확보")
                else:
                    print(f"⏭️ [DPH] {item['ko_name']} -> 상세 이력 없음")
                page.wait_for_timeout(random.randint(3000, 5000))
            except RuntimeError as e:
                if "403_FORBIDDEN" in str(e):
                    print("🛑 [DPH] 403 차단 감지 -> 안전을 위해 즉시 중단합니다.")
                    break
            except Exception as e:
                print(f"⚠️ [DPH] {item['ko_name']} 오류: {e}")

        browser.close()

    if updated > 0:
        subprocess.run(
            [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "sync_all_restaurants.py"), "--sync-only"],
            check=True,
        )
        print(f"\n🎉 이번 배치 {updated}곳 상세 이력 수집 및 restaurants.json 평균/통계 동기화 완료!")
    else:
        print("\nℹ️ 새로 업데이트된 상세 이력이 없습니다.")

if __name__ == "__main__":
    main()
