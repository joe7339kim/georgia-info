from datetime import datetime
import json
import os
import random
import re
import sys
from playwright.sync_api import sync_playwright
from safe_io import safe_write_json

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MASTER_JSON = os.path.join(BASE_DIR, "raw_data", "master_restaurants.json")
DATA_DIR = os.path.join(BASE_DIR, "data")
OUT_REST_JSON = os.path.join(DATA_DIR, "restaurants.json")
OUT_HISTORY_JSON = os.path.join(DATA_DIR, "inspection_history.json")
MAX_HISTORY_PER_ITEM = 10

CITY_KO_MAP = {
    "Duluth": "둘루스", "Suwanee": "스와니", "Johns Creek": "존스크릭",
    "Alpharetta": "알파레타", "Cumming": "커밍", "Buford": "뷰포드",
    "Sugar Hill": "슈가힐", "Lawrenceville": "로렌스빌", "Norcross": "노크로스",
    "Peachtree Corners": "피치트리코너스", "Doraville": "도라빌", "Chamblee": "챔블리",
    "Atlanta": "애틀랜타", "Dunwoody": "던우디", "Roswell": "로즈웰",
    "Marietta": "마리에타", "Smyrna": "스머나", "Canton": "캔턴",
    "Woodstock": "우드스탁", "Gainesville": "게인스빌", "Braselton": "브래즐턴",
    "Dacula": "다큘라", "Lilburn": "릴번", "Snellville": "스넬빌",
    "Tucker": "터커", "Decatur": "디케이터", "Stone Mountain": "스톤마운틴",
    "Lithonia": "리소니아", "Morrow": "모로우", "Riverdale": "리버데일",
    "Forest Park": "포레스트파크", "East Point": "이스트포인트",
    "Union City": "유니온시티", "Douglasville": "더글러스빌",
    "Fayetteville": "페이엣빌", "Stockbridge": "스톡브리지", "Mulberry": "멀베리",
    "Columbus": "콜럼버스", "Savannah": "사바나", "Augusta": "어거스타",
    "Macon": "메이컨", "Warner Robins": "워너로빈스", "Hinesville": "하인즈빌",
    "LaGrange": "라그레인지", "Dalton": "달튼", "Dawsonville": "도슨빌",
    "Martinez": "마르티네즈", "West Point": "웨스트포인트",
}

GENERIC_WORDS = {
    "korean", "restaurant", "bbq", "bar", "grill", "house", "cafe", "bakery",
    "chicken", "tofu", "the", "and", "inc", "llc", "of", "in", "at",
    "hibachi", "chinese", "sushi", "buffet", "food", "kitchen",
    "suwanee", "duluth", "buford", "johns", "creek", "alpharetta", "doraville", "atlanta"
}

PERMIT_REGEX = re.compile(
    r"\b((?:FSP|FS)[-\s]?\d{3}[-\s]?\d{4,7}|(?!770|678|470|404|706|912|478|229)\d{3}-\d{3,6})\b",
    re.IGNORECASE,
)
GNR_UUID_REGEX = re.compile(
    r"permitID=([0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12})",
    re.IGNORECASE,
)

ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def extract_permit_number(text):
    if not text:
        return ""
    s = str(text)
    m_gnr = GNR_UUID_REGEX.search(s)
    if m_gnr:
        return m_gnr.group(1).upper()
    m_labeled = re.search(r"Permit\s*Number\s*:\s*([A-Z0-9-]{6,20})", s, re.IGNORECASE)
    if m_labeled:
        val = m_labeled.group(1).strip().upper()
        if val not in {"FOOD", "TOURIST", "SWIMMING"}:
            return val
    m = PERMIT_REGEX.search(s)
    return m.group(1).strip().upper() if m else ""


def extract_num(addr):
    m = re.match(r"^\s*(\d+)", str(addr))
    return m.group(1) if m else ""

def to_clean_str(val):
    if isinstance(val, list):
        val = val[0] if val else ""
    return str(val or "").strip()

def get_core_tokens(name):
    words = re.findall(r"[a-z0-9]+", str(name).lower())
    return [w for w in words if len(w) >= 2 and w not in GENERIC_WORDS]

def default_ym():
    return datetime.now().strftime("%Y-%m")

def parse_raw_details(raw_details):
    if isinstance(raw_details, list):
        raw_details = " ".join(str(x) for x in raw_details if x is not None)
    s = " ".join(str(raw_details or "").split())
    if not s:
        return {"exact_name": "", "permit_number": "", "phone": "", "score": None, "grade": ""}

    cleaned = re.sub(r"^.*?(?:Inspections List|Current Inspections)\s*", "", s, flags=re.IGNORECASE).strip()
    name_part = re.split(
        r"(?:\s+\d{1,6}\s+[A-Za-z0-9\s.#-]*?(?:Rd|Road|St|Street|Blvd|Boulevard|Ave|Avenue|Hwy|Highway|Pkwy|Parkway|Dr|Drive|Ln|Lane|Way|Cir|Circle|Ct|Court|Pl|Place|Ter|Terrace|Trl|Trail|Loop|Sq|Xing|Commons|Plaza|(?:US|GA|SR|I)[-\s]?\d+)\b|Phone Number:|Permit Type:|Permit Number:|MOST RECENT INSPECTION|\|)",
        cleaned,
        maxsplit=1,
        flags=re.IGNORECASE,
    )[0].strip()

    if len(re.findall(r"[A-Za-z]", name_part)) < 2 or re.match(r"^\d{2,3}\s*[ABCU]?\b", name_part):
        name_part = ""

    m_phone = re.search(r"(?:\+?1[-.\s]?)?\(?(\d{3})\)?[-.\s]?(\d{3})[-.\s]?(\d{4})", s)
    phone_10 = f"{m_phone.group(1)}{m_phone.group(2)}{m_phone.group(3)}" if m_phone else ""
    permit = extract_permit_number(s)

    return {
        "exact_name": name_part,
        "permit_number": permit,
        "phone": phone_10,
    }


def to_iso_date(date_str):
    s = str(date_str or "").strip()
    if ISO_DATE_RE.match(s):
        return s
    m_num = re.match(r"^(\d{1,2})-(\d{1,2})-(\d{4})$", s)
    if m_num:
        return f"{m_num.group(3)}-{int(m_num.group(1)):02d}-{int(m_num.group(2)):02d}"
    for fmt in ("%B %d, %Y", "%b %d, %Y"):
        try:
            return datetime.strptime(s, fmt).strftime("%Y-%m-%d")
        except ValueError:
            pass
    return ""



def is_verified_match(block_text, city, street_num, search_kw, exact_name="", permit_num=""):
    b_low = block_text.lower()
    b_compact = re.sub(r"[^a-z0-9]", "", b_low)

    if permit_num:
        p_clean = re.sub(r"[^a-z0-9]", "", permit_num.strip().lower())
        if len(p_clean) >= 6 and p_clean in b_compact:
            return True

    if exact_name:
        ex_low = exact_name.strip().lower()
        ex_compact = re.sub(r"[^a-z0-9]", "", ex_low)
        name_ok = (ex_low in b_low) or (len(ex_compact) >= 4 and ex_compact in b_compact)
        if not name_ok:
            return False
        if street_num and re.search(rf"\b{re.escape(street_num)}\b", b_low):
            return True
        if city and city.lower() in b_low:
            return True
        return False

    if city.lower() not in b_low:
        return False
    if not street_num or not re.search(rf"\b{re.escape(street_num)}\b", b_low):
        return False
    tokens = get_core_tokens(search_kw)
    if not tokens:
        return False
    stems = [t[:-1] if len(t) >= 5 and t.endswith("s") else t for t in tokens]
    kw_compact = "".join(stems)
    word_match = all(re.search(rf"\b{re.escape(st)}", b_low) for st in stems)
    compact_match = len(kw_compact) >= 4 and (kw_compact in b_compact)
    return word_match or compact_match


def load_inspection_history():
    if not os.path.exists(OUT_HISTORY_JSON):
        return {}
    try:
        with open(OUT_HISTORY_JSON, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_inspection_history(history):
    safe_write_json(OUT_HISTORY_JSON, history)


def parse_score_grade(score_str):
    m = re.match(r"^\s*(\d{2,3})\s*/\s*([ABCU])\s*$", str(score_str or ""))
    if not m:
        return None, None
    return int(m.group(1)), m.group(2)

def build_default_summary(score, violations=None):
    v_list = violations or []
    if len(v_list) > 0:
        return (
            f"정기 점검 결과 총 {len(v_list)}건의 위반/시정 사항이 기록되었습니다.",
            f"{len(v_list)} violation(s) cited.",
        )
    if isinstance(score, int) and score >= 100:
        return (
            "해당 점검에서 지적된 위반 사항이 없습니다.",
            "No violations cited during this inspection.",
        )
    return (
        "세부 감점 조항은 하단 보건국 원본 리포트에서 확인하실 수 있습니다.",
        "Detailed violation notes could not be auto-extracted; please check the official report below.",
    )

def record_score_history(history, item_id, score, grade, insp_date, violations=None):
    if history is None or not item_id:
        return []
    entries = list(history.get(item_id, []))
    sum_ko, sum_en = build_default_summary(score, violations)
    for existing in entries:
        if existing.get("date") == insp_date and existing.get("score") == score:
            if violations and not existing.get("violations"):
                existing["violations"] = violations
            existing.setdefault("inspection_type", "Routine")
            existing.setdefault("violation_count", len(existing.get("violations") or []))
            if not existing.get("summary_ko"):
                existing["summary_ko"] = sum_ko
            if not existing.get("summary_en"):
                existing["summary_en"] = sum_en
            existing.setdefault("violations", [])
            history[item_id] = entries
            return entries

    new_entry = {
        "date": insp_date,
        "score": score,
        "grade": grade,
        "inspection_type": "Routine",
        "violation_count": len(violations or []),
        "summary_ko": sum_ko,
        "summary_en": sum_en,
        "violations": list(violations or []),
    }
    entries.append(new_entry)
    entries.sort(key=lambda e: str(e.get("date", "")), reverse=True)
    history[item_id] = entries[:MAX_HISTORY_PER_ITEM]
    return history[item_id]

def build_report_url(county, permit_number, is_gda=False):
    if is_gda:
        return "https://agr.georgia" + ".gov/LicenseSearch"
    p = str(permit_number or "").strip()
    if str(county or "").strip().lower() == "gwinnett":
        base_gnr = "https://inspections.myhealthdepartment" + ".com/gwinnett-ga"
        if re.match(r"^[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}$", p):
            return f"{base_gnr}/permit/?permitID={p.lower()}"
        return base_gnr
    return "https://ga.healthinspections" + ".us/stateofgeorgia/"

def extract_specialty(item):
    one_line = str(item.get("ai_summary", {}).get("one_line", ""))
    if "·" in one_line:
        return one_line.split("·", 1)[1].strip()
    hist_spec = str(item.get("dining_metrics", {}).get("history", "")).split("·")[0].strip()
    return "" if hist_spec == "정기점검" else hist_spec


def refresh_scored_summaries(item, score, grade, insp_date, trend_ko="", trend_en=""):
    spec = extract_specialty(item)
    if isinstance(item.get("dining_metrics"), dict):
        item["dining_metrics"]["history"] = f"정기점검 · 최신 {score}점 ({grade}등급){trend_ko}"
    if isinstance(item.get("dining_metrics_en"), dict):
        item["dining_metrics_en"]["history"] = f"Latest Inspection: {score} ({grade}){trend_en}"

    phone_line = f"• 전화번호: {item['phone']}\n" if item.get("phone") else ""
    spec_line_ko = f"• 업종: {spec}\n" if spec else ""
    spec_line_en = f"• Category: {spec}\n" if spec else ""

    if isinstance(item.get("ai_summary"), dict):
        item["ai_summary"]["detailed_report"] = (
            f"• 최신 검사 점수: {score} / {grade}\n"
            f"• 검사 일자: {insp_date}\n"
            f"{spec_line_ko}"
            f"{phone_line}"
            f"• 등록 주소: {item['address']}"
        )
    if isinstance(item.get("ai_summary_en"), dict):
        item["ai_summary_en"]["detailed_report"] = (
            f"• Latest Score: {score} / {grade}\n"
            f"• Inspection Date: {insp_date}\n"
            f"{spec_line_en}"
            f"• Address: {item['address']}"
        )


def enrich_restaurant_metrics(item, history=None, fallback_date=""):
    is_gda = "GDA" in str(item.get("score_or_grade", "")) or str(item.get("status_color", "")) == "blue"
    item["report_url"] = build_report_url(item.get("county"), item.get("permit_number"), is_gda=is_gda)

    item_id = item.get("id")
    entries = list((history or {}).get(item_id, []))
    cur_sc, cur_gr = parse_score_grade(item.get("score_or_grade", ""))
    cur_dt = str(item.get("updated_date", "")).strip()
    fb_dt = str(fallback_date or "").strip()

    if not is_gda and entries:
        best_dt = cur_dt if ISO_DATE_RE.match(cur_dt) else (fb_dt if ISO_DATE_RE.match(fb_dt) else "")
        for e in entries:
            e_dt = str(e.get("date", "")).strip()
            if not ISO_DATE_RE.match(e_dt):
                e["date"] = best_dt
        entries.sort(key=lambda e: str(e.get("date", "")), reverse=True)

        top_e = entries[0]
        top_dt = str(top_e.get("date", "")).strip()
        top_sc = top_e.get("score")
        top_gr = str(top_e.get("grade", "")).strip()
        if isinstance(top_sc, int) and top_gr:
            effective_dt = top_dt if ISO_DATE_RE.match(top_dt) else (
                cur_dt if ISO_DATE_RE.match(cur_dt) else (fb_dt if ISO_DATE_RE.match(fb_dt) else "")
            )
            top_e["date"] = effective_dt
            item["score_or_grade"] = f"{top_sc} / {top_gr}"
            item["score_or_grade_en"] = f"{top_sc} / {top_gr}"
            item["status_color"] = "green" if top_sc >= 90 else ("yellow" if top_sc >= 80 else "red")
            item["updated_date"] = effective_dt
            cur_sc, cur_gr, cur_dt = top_sc, top_gr, effective_dt
            refresh_scored_summaries(item, cur_sc, cur_gr, cur_dt or "확인 중")

    if not is_gda and cur_sc is not None:
        if not ISO_DATE_RE.match(cur_dt):
            cur_dt = fb_dt if ISO_DATE_RE.match(fb_dt) else ""
            item["updated_date"] = cur_dt
        refresh_scored_summaries(item, cur_sc, cur_gr or "A", cur_dt or "확인 중")

        if not any(e.get("date") == cur_dt and e.get("score") == cur_sc for e in entries):
            sum_ko, sum_en = build_default_summary(cur_sc, [])
            entries.insert(0, {
                "date": cur_dt,
                "score": cur_sc,
                "grade": cur_gr or "A",
                "inspection_type": "Routine",
                "violation_count": 0,
                "summary_ko": sum_ko,
                "summary_en": sum_en,
                "violations": [],
            })

    if not is_gda and entries:
        for e in entries:
            v_list = e.get("violations") if isinstance(e.get("violations"), list) else []
            e.setdefault("inspection_type", "Routine")
            e["violation_count"] = len(v_list)
            sum_ko, sum_en = build_default_summary(e.get("score"), v_list)
            if not e.get("summary_ko"):
                e["summary_ko"] = sum_ko
            if not e.get("summary_en"):
                e["summary_en"] = sum_en
            e.setdefault("violations", [])
        if history is not None and item_id:
            history[item_id] = entries[:MAX_HISTORY_PER_ITEM]


    valid_scores = [int(e["score"]) for e in entries if isinstance(e.get("score"), int)]
    item["inspection_count"] = len(valid_scores)
    item["avg_score"] = round(sum(valid_scores) / len(valid_scores), 1) if valid_scores else None

    one_year_ago = datetime.now().year - 1
    cutoff_prefix = f"{one_year_ago}-{datetime.now().strftime('%m-%d')}"
    item["has_recent_fail"] = any(
        isinstance(e.get("score"), int)
        and e["score"] <= 79
        and str(e.get("date", "")) >= cutoff_prefix
        for e in entries
    )

    latest_summary = []
    if entries:
        latest = entries[0]
        for v in latest.get("violations") or []:
            if isinstance(v, dict):
                t = v.get("title_ko") or v.get("title_en") or ""
                if t:
                    latest_summary.append(str(t))
            elif isinstance(v, str) and v.strip():
                latest_summary.append(v.strip())
    item["latest_violations_summary"] = latest_summary[:3]

def apply_score_update(item, score, grade, insp_date, raw_text, history=None, violations=None):
    if isinstance(raw_text, list):
        raw_text = "\n".join(str(x) for x in raw_text if x is not None)
    raw_text = str(raw_text or "")
    insp_date = to_iso_date(insp_date)
    new_score_str = f"{score} / {grade}"

    parsed = parse_raw_details(raw_text)
    if parsed["permit_number"] and not item.get("permit_number"):
        item["permit_number"] = parsed["permit_number"]
    if parsed["exact_name"] and not item.get("health_exact_name"):
        item["health_exact_name"] = parsed["exact_name"]

    detected_permit = extract_permit_number(raw_text)
    if detected_permit and not item.get("permit_number"):
        item["permit_number"] = detected_permit

    old_date = str(item.get("updated_date", "")).strip()
    if (
        re.match(r"^\d{4}-\d{2}-\d{2}$", old_date)
        and re.match(r"^\d{4}-\d{2}-\d{2}$", insp_date)
        and insp_date < old_date
    ):
        return False

    if (
        str(item.get("score_or_grade", "")).strip() == new_score_str
        and old_date == insp_date
    ):
        return False

    old_score, old_grade = parse_score_grade(item.get("score_or_grade", ""))
    if old_score is not None:
        if history is not None:
            record_score_history(history, item.get("id"), old_score, old_grade or "A", old_date or insp_date)
        if old_score != score or old_date != insp_date:
            item["prev_score"] = old_score
            item["prev_date"] = old_date

    entries = record_score_history(history, item.get("id"), score, grade, insp_date, violations=violations)
    diff = None
    if len(entries) >= 2 and isinstance(entries[1].get("score"), int):
        diff = score - entries[1]["score"]
    elif item.get("prev_score") is not None:
        try:
            diff = score - int(item["prev_score"])
        except Exception:
            diff = None

    if diff is None:
        trend_ko = ""
        trend_en = ""
    elif diff > 0:
        trend_ko = f" · 직전 대비 ▲+{diff}점"
        trend_en = f" · ▲+{diff} vs prev"
    elif diff < 0:
        trend_ko = f" · 직전 대비 ▼{diff}점"
        trend_en = f" · ▼{diff} vs prev"
    else:
        trend_ko = " · 변동 없음"
        trend_en = " · No change"

    item["score_or_grade"] = new_score_str
    item["score_or_grade_en"] = new_score_str
    item["status_color"] = "green" if score >= 90 else ("yellow" if score >= 80 else "red")
    item["updated_date"] = insp_date
    if raw_text and raw_text.strip():
        item["raw_details"] = raw_text.strip()

    one_line = item.get("ai_summary", {}).get("one_line", "")
    if "·" in one_line:
        spec = one_line.split("·", 1)[1].strip()
    else:
        hist_spec = item["dining_metrics"]["history"].split("·")[0].strip()
        spec = "" if hist_spec == "정기점검" else hist_spec
    item["dining_metrics"]["history"] = f"정기점검 · 최신 {score}점 ({grade}등급){trend_ko}"
    if violations:
        item["dining_metrics"]["deduction"] = " / ".join(violations[:3])
        item["dining_metrics_en"]["deduction"] = " / ".join(violations[:3])
    else:
        item["dining_metrics"]["deduction"] = f"{item['county']} 보건국 공식 검증"
        item["dining_metrics_en"]["deduction"] = f"Verified by {item['county']} Health Dept"
    item["dining_metrics_en"]["history"] = f"Latest Inspection: {score} ({grade}){trend_en}"

    phone_line = f"• 전화번호: {item['phone']}\n" if item.get("phone") else ""
    spec_line_ko = f"• 업종: {spec}\n" if spec else ""
    spec_line_en = f"• Category: {spec}\n" if spec else ""
    item["ai_summary"]["detailed_report"] = (
        f"• 최신 검사 점수: {score} / {grade}\n"
        f"• 검사 일자: {insp_date}\n"
        f"{spec_line_ko}"
        f"{phone_line}"
        f"• 등록 주소: {item['address']}"
    )
    item["ai_summary_en"]["detailed_report"] = (
        f"• Latest Score: {score} / {grade}\n"
        f"• Inspection Date: {insp_date}\n"
        f"{spec_line_en}"
        f"• Address: {item['address']}"
    )
    enrich_restaurant_metrics(item, history=history)
    return True


def load_or_sync_restaurants():
    with open(MASTER_JSON, "r", encoding="utf-8") as f:
        records = json.load(f)

    existing_by_id = {}
    existing_by_ko = {}
    existing_by_en = {}
    if os.path.exists(OUT_REST_JSON):
        with open(OUT_REST_JSON, "r", encoding="utf-8") as f:
            for old in json.load(f):
                if old.get("id"):
                    existing_by_id[old["id"]] = old
                snum = extract_num(old.get("address", ""))
                existing_by_ko[(old.get("ko_name", "").strip(), snum)] = old
                existing_by_en[(old.get("en_name", "").strip().lower(), snum)] = old

    history = load_inspection_history()
    restaurants = []
    master_updated = False
    ym_now = default_ym()
    for idx, row in enumerate(records, 1):
        status = str(row.get("verification_status") or "").strip().lower()
        regulator = str(row.get("regulator") or "").strip().upper()
        if status == "deleted" or regulator == "DELETE":
            continue

        ko_name = to_clean_str(row.get("ko_name"))
        en_name = to_clean_str(row.get("en_name"))
        kw = to_clean_str(row.get("search_keyword"))
        city = to_clean_str(row.get("city"))
        county = to_clean_str(row.get("county"))
        addr = to_clean_str(row.get("address"))
        spec = to_clean_str(row.get("specialty"))
        phone = to_clean_str(row.get("phone"))
        exact_name = to_clean_str(row.get("health_exact_name"))
        permit_num = to_clean_str(row.get("permit_number")).upper()
        m_idx = int(row.get("master_index") or idx)
        rec_id = str(row.get("id") or f"dph-rest-{city.lower().replace(' ', '')}-{m_idx:03d}")

        city_ko = CITY_KO_MAP.get(city, city)
        is_gwinnett = (county.lower() == "gwinnett")
        is_gda = (regulator == "GDA" or status == "gda_verified")

        snum = extract_num(addr)
        prev = existing_by_id.get(rec_id) or existing_by_ko.get((ko_name, snum)) or existing_by_en.get((en_name.lower(), snum))

        v_date = to_clean_str(row.get("verified_date"))
        if prev and "/" in str(prev.get("score_or_grade", "")) and not is_gda:
            prev["id"] = rec_id
            prev["ko_name"] = ko_name
            prev["en_name"] = en_name
            prev["city"] = city
            prev["city_ko"] = city_ko
            prev["county"] = county
            prev["address"] = addr
            prev["search_keyword"] = kw
            prev["health_exact_name"] = exact_name or prev.get("health_exact_name", "")
            prev["permit_number"] = permit_num or prev.get("permit_number", "")
            prev["phone"] = phone
            enrich_restaurant_metrics(prev, history=history, fallback_date=v_date)
            restaurants.append(prev)
            if prev.get("permit_number") and not permit_num:
                row["permit_number"] = prev["permit_number"]
                master_updated = True
            if prev.get("health_exact_name") and not exact_name:
                row["health_exact_name"] = prev["health_exact_name"]
                master_updated = True
            if "/" in str(prev.get("score_or_grade", "")):
                if row.get("verified_score") != prev["score_or_grade"]:
                    row["verified_score"] = prev["score_or_grade"]
                    master_updated = True
                if ISO_DATE_RE.match(str(prev.get("updated_date", ""))) and row.get("verified_date") != prev["updated_date"]:
                    row["verified_date"] = prev["updated_date"]
                    master_updated = True
            continue

        detail_lines = [f"• 업소명: {ko_name}", f"• 업종: {spec}"]
        if phone:
            detail_lines.append(f"• 전화번호: {phone}")
        detail_lines.append(f"• 등록 주소: {addr}")

        if is_gda:
            badge_ko = "농무부 GDA 관할"
            badge_en = "GA Dept. of Agriculture"
            badge_color = "blue"
            hist_ko = f"{spec} · 조지아 농무부(GDA) 식품안전국 관할"
            hist_en = f"{spec} · Regulated by GA Dept. of Agriculture"
            ded_ko = "일반 식당(DPH)이 아닌 농무부 소매식품 허가 업소"
            ded_en = "Retail food establishment licensed under GDA"
            tip_ko = "떡집·반찬·정육·마트 등은 조지아 보건국(DPH) 점수제 대신 농무부(GDA) 정기 위생점검 대상입니다."
            tip_en = "Bakeries, rice cake shops, banchan, and grocers are inspected by GDA rather than County Health Dept."
        else:
            badge_ko = "귀넷 보건국 조회" if is_gwinnett else "주정부 DPH 조회"
            badge_en = "Gwinnett Health" if is_gwinnett else "GA DPH"
            badge_color = "green"
            hist_ko = f"{spec} · {'귀넷 보건국 관할' if is_gwinnett else '조지아 DPH 관할'}"
            hist_en = f"{spec} · {'GNR Health' if is_gwinnett else 'GA DPH'}"
            ded_ko = "하단 보건국 공식 조회 링크 확인"
            ded_en = "Check official health report below"
            tip_ko = "하단 보건국 공식 조회 버튼으로 최신 위생점수를 확인하세요."
            tip_en = "Click Official Health Report below for the latest inspection score."

        item = {
            "id": rec_id,
            "category": "restaurant",
            "category_label": "식당 위생",
            "city": city,
            "city_ko": city_ko,
            "county": county,
            "en_name": en_name,
            "ko_name": ko_name,
            "search_keyword": kw,
            "health_exact_name": exact_name,
            "permit_number": permit_num,
            "phone": phone,
            "address": addr,
            "score_or_grade": badge_ko,
            "score_or_grade_en": badge_en,
            "status_color": badge_color,
            "updated_date": v_date if ISO_DATE_RE.match(v_date) else "",
            "dining_metrics": {
                "history": hist_ko,
                "deduction": ded_ko,
                "cos": "해당 없음",
                "repeat": "해당 없음",
            },
            "dining_metrics_en": {
                "history": hist_en,
                "deduction": ded_en,
                "cos": "N/A",
                "repeat": "N/A",
            },
            "ai_summary": {
                "one_line": f"{city_ko}({county}) 소재 한인 업소 · {spec}",
                "detailed_report": "\n".join(detail_lines),
                "tip": tip_ko,
            },
            "ai_summary_en": {
                "one_line": f"Korean dining in {city} ({county} County) · {spec}",
                "detailed_report": f"• Name: {en_name}\n• Category: {spec}\n• Address: {addr}",
                "tip": tip_en,
            },
        }

        v_score = str(row.get("verified_score") or "").strip()
        sc, gr = parse_score_grade(v_score)
        if not is_gda and sc is not None and gr:
            apply_score_update(item, sc, gr, v_date, f"{exact_name or en_name} | {addr} | {v_score}", history=history)

        enrich_restaurant_metrics(item, history=history, fallback_date=v_date)

        restaurants.append(item)

    active_ids = {str(r.get("id")) for r in restaurants if r.get("id")}
    for hid in [k for k in list(history.keys()) if k not in active_ids]:
        history.pop(hid, None)

    save_inspection_history(history)
    if master_updated:
        safe_write_json(MASTER_JSON, records)    
    return restaurants

def crawl_gwinnett(page, targets, restaurants, history=None):
    if not targets:
        return 0
    url = "https://" + "inspections.myhealthdepartment" + ".com/gwinnett-ga"
    page.goto(url, timeout=30000, wait_until="domcontentloaded")
    page.wait_for_timeout(3000)

    if "403 Forbidden" in page.inner_text("body"):
        print("🛑 [GNR] 403 Forbidden 방화벽 차단이 감지되었습니다. 차단 연장을 막기 위해 귀넷 조회를 즉시 중단합니다.")
        return 0

    uuid_re = re.compile(r"^[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}$")
    count = 0
    consecutive_403 = 0
    max_consecutive_403 = 3

    for idx, item in enumerate(targets, 1):
        city, snum = item["city"], extract_num(item["address"])
        exact_name = to_clean_str(item.get("health_exact_name"))
        permit_num = to_clean_str(item.get("permit_number"))
        raw_query = exact_name if exact_name else to_clean_str(item.get("search_keyword"))
        kw = re.sub(r"[^A-Za-z0-9\s&'-]", " ", raw_query).strip()
        matched = False
        hit_403 = False

        # 1순위: 귀넷 UUID 허가번호 직링크 조회
        if uuid_re.match(permit_num):
            try:
                permit_url = f"{url}/permit/?permitID={permit_num.lower()}"
                page.goto(permit_url, timeout=30000, wait_until="domcontentloaded")
                page.wait_for_timeout(random.randint(2500, 4000))
                p_body = page.inner_text("body")
                if "403 Forbidden" in p_body:
                    hit_403 = True
                else:
                    consecutive_403 = 0
                    m = re.search(r"([A-Za-z]+\s+\d{1,2},\s+\d{4})\s*\|\s*(\d{2,3})\s*([ABCU])\b", " ".join(p_body.split()))
                    if m and 50 <= int(m.group(2)) <= 100:
                        changed = apply_score_update(item, int(m.group(2)), m.group(3), m.group(1), p_body[:500], history=history)
                        matched = True
                        if changed:
                            count += 1
                            safe_write_json(OUT_REST_JSON, restaurants)
                            if history is not None:
                                save_inspection_history(history)
                            print(f"[GNR {idx}/{len(targets)}] ✅(허가ID) {item['ko_name']} ({city}) -> {item['score_or_grade']} [{m.group(1)}] (갱신)")
                        else:
                            print(f"[GNR {idx}/{len(targets)}] ✓(허가ID) {item['ko_name']} ({city}) -> {item['score_or_grade']} [{m.group(1)}] (변동 없음)")
            except Exception as e:
                print(f"⚠️ [GNR {idx}/{len(targets)}] 허가ID 직조회 지연 -> 상호명 폴백: {e}")

        # 2순위 (폴백): UUID 미보유 또는 직조회 미매칭 시 상호명 검색
        if not matched and not hit_403 and kw:
            for attempt in range(2):
                try:
                    page.goto(url, timeout=30000, wait_until="domcontentloaded")
                    page.wait_for_timeout(2500)
                    if "403 Forbidden" in page.inner_text("body"):
                        hit_403 = True
                        if consecutive_403 + 1 >= max_consecutive_403:
                            break
                        print(f"⏸️ [GNR {idx}/{len(targets)}] 403 일시 제한 감지 -> 60초 대기 후 복구...")
                        page.wait_for_timeout(60000)
                        continue

                    inp = page.get_by_placeholder("Search...").first
                    inp.fill("")
                    inp.fill(kw)
                    page.get_by_role("button", name="Search").first.click()
                    page.wait_for_timeout(random.randint(4500, 7500))

                    body_text = page.inner_text("body")
                    if "403 Forbidden" in body_text:
                        hit_403 = True
                        continue

                    hit_403 = False
                    consecutive_403 = 0
                    cards = body_text.split("View Inspection")
                    for card in cards[:-1]:
                        chunk = card[-600:]
                        if is_verified_match(chunk, city, snum, kw, exact_name=exact_name, permit_num=permit_num):
                            m = re.search(r"([A-Za-z]+\s+\d{1,2},\s+\d{4})\s*\|\s*(\d{2,3})\s*([ABCU])", chunk)
                            if m and 50 <= int(m.group(2)) <= 100:
                                changed = apply_score_update(item, int(m.group(2)), m.group(3), m.group(1), chunk, history=history)
                                matched = True
                                if changed:
                                    count += 1
                                    safe_write_json(OUT_REST_JSON, restaurants)
                                    if history is not None:
                                        save_inspection_history(history)
                                    print(f"[GNR {idx}/{len(targets)}] ✅ {item['ko_name']} ({city}) -> {item['score_or_grade']} [{m.group(1)}] (갱신)")
                                else:
                                    print(f"[GNR {idx}/{len(targets)}] ✓ {item['ko_name']} ({city}) -> {item['score_or_grade']} [{m.group(1)}] (변동 없음)")
                                break
                    break
                except Exception as e:
                    print(f"⚠️ [GNR {idx}/{len(targets)}] 일시 지연 재시도: {e}")
                    page.wait_for_timeout(5000)

        if hit_403:
            consecutive_403 += 1
            print(f"🛑 [GNR {idx}/{len(targets)}] 연속 403 감지 ({consecutive_403}/{max_consecutive_403})")
            if consecutive_403 >= max_consecutive_403:
                print(f"🛑 [GNR] 연속 {max_consecutive_403}회 403 차단이 감지되어 귀넷 조회를 안전하게 중단합니다.")
                break
            continue

        if not matched:
            print(f"[GNR {idx}/{len(targets)}] ⏭️ 미매칭 건너뜀: {item['ko_name']} ({kw})")
    return count

def crawl_state_ga(page, targets, restaurants, history=None):
    if not targets:
        return 0
    url = "https://" + "ga.healthinspections" + ".us/stateofgeorgia/"
    page.goto(url, timeout=30000, wait_until="domcontentloaded")
    page.wait_for_timeout(3000)

    if "403 Forbidden" in page.inner_text("body"):
        print("🛑 [GA DPH] 403 Forbidden 방화벽 차단이 감지되었습니다. 차단 연장을 막기 위해 GA DPH 조회를 즉시 중단합니다.")
        return 0

    count = 0
    for idx, item in enumerate(targets, 1):
        city, snum = item["city"], extract_num(item["address"])
        exact_name = to_clean_str(item.get("health_exact_name"))
        permit_num = to_clean_str(item.get("permit_number"))
        raw_query = exact_name if exact_name else to_clean_str(item.get("search_keyword"))
        kw = re.sub(r"[^A-Za-z0-9\s&'-]", " ", raw_query).strip()
        matched = False

        try:
            page.goto(url, timeout=30000, wait_until="domcontentloaded")
            page.wait_for_timeout(2000)
            if "403 Forbidden" in page.inner_text("body"):
                print(f"🛑 [GA {idx}/{len(targets)}] 조회 중 403 차단 감지 -> 즉시 중단합니다.")
                break

            body_after = ""
            # 1순위: 허가번호(permit_number)가 있으면 Additional Search Filters 열어서 직접 검색
            if permit_num:
                try:
                    toggle = page.locator("text=/Additional Search Filters/i").first
                    if toggle.count() > 0:
                        toggle.click()
                        page.wait_for_timeout(1000)
                    p_inp = page.locator("#permit_number, input[name*='permit' i], input[id*='permit' i]").first
                    p_inp.wait_for(state="visible", timeout=4000)
                    p_inp.fill("")
                    p_inp.fill(permit_num)
                    page.get_by_role("button", name="Search").first.click()
                    page.wait_for_timeout(random.randint(4500, 6500))
                    body_after = page.inner_text("body")
                    if "403 Forbidden" in body_after:
                        print(f"🛑 [GA {idx}/{len(targets)}] 허가번호 검색 직후 403 차단 감지 -> 즉시 중단합니다.")
                        break
                except Exception:
                    body_after = ""

            # 2순위 (폴백): 허가번호 검색 결과 없으면 기존 상호명 검색
            if "Last Inspection Score:" not in body_after and kw:
                inp = page.get_by_placeholder("Name or zip code of establishment")
                inp.fill("")
                inp.fill(kw)
                page.get_by_role("button", name="Search").first.click()
                page.wait_for_timeout(random.randint(5500, 8500))
                body_after = page.inner_text("body")
                if "403 Forbidden" in body_after:
                    print(f"🛑 [GA {idx}/{len(targets)}] 상호명 검색 직후 403 차단 감지 -> 즉시 중단합니다.")
                    break

            blocks = body_after.split("Last Inspection Score:")
            for b_idx in range(len(blocks) - 1):
                header_part = blocks[b_idx][-500:]
                score_part = blocks[b_idx + 1][:150]
                if is_verified_match(header_part, city, snum, kw, exact_name=exact_name, permit_num=permit_num):
                    ms = re.search(r"^\s*(\d{2,3})", score_part)
                    if ms and 50 <= int(ms.group(1)) <= 100:
                        sc = int(ms.group(1))
                        gr = "A" if sc >= 90 else ("B" if sc >= 80 else "C")
                        md = re.search(r"Last Inspection Date:\s*([\d-]+)", score_part)
                        dt = md.group(1) if md else default_ym()
                        changed = apply_score_update(item, sc, gr, dt, header_part + " | " + score_part, history=history)
                        matched = True
                        if changed:
                            count += 1
                            safe_write_json(OUT_REST_JSON, restaurants)
                            if history is not None:
                                save_inspection_history(history)
                            print(f"[GA {idx}/{len(targets)}] ✅ {item['ko_name']} ({city}) -> {sc} / {gr} [{dt}] (갱신)")
                        else:
                            print(f"[GA {idx}/{len(targets)}] ✓ {item['ko_name']} ({city}) -> {sc} / {gr} [{dt}] (변동 없음)")
                        break
        except Exception as e:
            print(f"⚠️ [GA {idx}/{len(targets)}] 조회 참고: {e}")

        if not matched:
            print(f"[GA {idx}/{len(targets)}] ⏭️ 미매칭 건너뜀: {item['ko_name']} ({kw})")
    return count

def main():
    only_new = "--only-new" in sys.argv
    only_exact = "--only-exact" in sys.argv
    only_scored = "--only-scored" in sys.argv
    sync_only = "--sync-only" in sys.argv
    county_filter = ""
    limit = 0
    offset = 0
    for arg in sys.argv:
        if arg.startswith("--limit="):
            limit = int(arg.split("=")[1])
        if arg.startswith("--offset="):
            offset = int(arg.split("=")[1])
        if arg.startswith("--county="):
            county_filter = arg.split("=", 1)[1].strip().lower()

    os.makedirs(DATA_DIR, exist_ok=True)
    restaurants = load_or_sync_restaurants()

    safe_write_json(OUT_REST_JSON, restaurants)

    gda_count = sum(1 for r in restaurants if "GDA" in str(r.get("score_or_grade", "")))
    total_scored = sum(1 for r in restaurants if "/" in str(r.get("score_or_grade", "")))

    if sync_only:
        print(f"✅ 동기화 완료! (총 {len(restaurants)}곳 / 점수 확보: {total_scored}곳 / 농무부 GDA 지정: {gda_count}곳)")
        return

    valid = [
        r for r in restaurants
        if (r.get("permit_number") or r.get("health_exact_name") or (r.get("search_keyword") and get_core_tokens(r["search_keyword"])))
        and "GDA" not in str(r.get("score_or_grade", ""))
        and (not only_new or "조회" in str(r.get("score_or_grade", "")))
    ]

    if only_scored:
        valid = [r for r in valid if "/" in str(r.get("score_or_grade", ""))]
    if only_exact:
        valid = [r for r in valid if r.get("health_exact_name") or r.get("permit_number")]
    if county_filter:
        if county_filter == "others":
            valid = [r for r in valid if r.get("county", "").strip().lower() != "gwinnett"]
        else:
            valid = [r for r in valid if r.get("county", "").strip().lower() == county_filter]
    if offset > 0:
        valid = valid[offset:]
    if limit > 0:
        valid = valid[:limit]

    gnr_targets = [r for r in valid if r.get("county", "").lower() == "gwinnett"]
    ga_targets = [r for r in valid if r.get("county", "").lower() != "gwinnett"]

    print(f"🚀 통합 안전 크롤링 시작 (귀넷 GNR: {len(gnr_targets)}곳 / 주정부 GA: {len(ga_targets)}곳 / GDA 제외: {gda_count}곳)")
    history = load_inspection_history()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            ignore_https_errors=True,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        )
        page = context.new_page()
        c1 = crawl_gwinnett(page, gnr_targets, restaurants, history=history)
        c2 = crawl_state_ga(page, ga_targets, restaurants, history=history)
        browser.close()

    total_scored = sum(1 for r in restaurants if "/" in str(r.get("score_or_grade", "")))
    print(f"\n🎉 통합 갱신 완료! (GNR: {c1}곳, GA: {c2}곳 / 전체 점수 공개 식당: {total_scored}곳 / GDA 지정: {gda_count}곳)")


if __name__ == "__main__":
    main()
