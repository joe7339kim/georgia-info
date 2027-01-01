import json
import os
import random
import re
import sys
from playwright.sync_api import sync_playwright
from safe_io import safe_write_json

MASTER_FILE = "raw_data/master_restaurants.json"
REST_FILE = "data/restaurants.json"
GNR_URL = "https://" + "inspections.myhealthdepartment" + ".com/gwinnett-ga"
GA_URL = "https://" + "ga.healthinspections" + ".us/stateofgeorgia/"

UUID_RE = re.compile(
    r"permitID=([0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12})",
    re.IGNORECASE,
)
FSP_RE = re.compile(
    r"\b((?:FSP|FS)[-\s]?\d{3}[-\s]?\d{4,7}|(?!770|678|470|404|706|912|478|229)\d{3}-\d{3,6})\b",
    re.IGNORECASE,
)

def extract_num(addr):
    m = re.match(r"^\d+", str(addr or "").strip())
    return m.group(0) if m else ""

def parse_slug_name(notes):
    m = re.search(r"\(([a-z0-9-]+)\)", str(notes or ""))
    if not m:
        return ""
    slug = m.group(1)
    parts = re.split(r"-\d{1,6}-", slug, maxsplit=1)
    name = parts[0].replace("-", " ").strip().upper()
    return name if len(name) >= 3 else ""

def build_queries(row):
    raw = [
        row.get("health_exact_name"),
        parse_slug_name(row.get("notes")),
        row.get("search_keyword"),
        row.get("en_name"),
    ]
    seen = set()
    out = []
    for q in raw:
        cleaned = re.sub(r"[^A-Za-z0-9\s&'-]", " ", str(q or "")).strip()
        cleaned = " ".join(cleaned.split())
        if len(cleaned) >= 3 and cleaned.upper() not in seen:
            seen.add(cleaned.upper())
            out.append(cleaned)
    return out

def norm_text(s):
    return re.sub(r"[^a-z0-9]", "", str(s or "").lower())

def is_card_match(chunk, snum, queries, city=""):
    c_up = chunk.upper()
    if snum and not re.search(rf"\b{re.escape(snum)}\b", c_up):
        return False
    c_norm = norm_text(chunk)
    for q in queries:
        qn = norm_text(q)
        if len(qn) >= 4 and qn in c_norm:
            return True
        words = [w for w in re.split(r"[\s&'-]+", q.upper()) if len(w) >= 3 and w not in {"THE", "AND", "INC", "LLC", "USA"}]
        if words and all(re.search(rf"\b{re.escape(w)}", c_up) for w in words[:2]):
            return True
    return False

def search_gnr(page, targets, master_rows, rest_rows, rest_by_id, used_permits):
    if not targets:
        return 0

    captured = {"pid": ""}
    def on_req(req):
        m = UUID_RE.search(req.url)
        if m:
            captured["pid"] = m.group(1).upper()

    page.on("request", on_req)
    page.goto(GNR_URL, timeout=30000, wait_until="domcontentloaded")
    page.wait_for_timeout(3500)
    if "403 Forbidden" in page.inner_text("body"):
        print("🛑 [GNR] 403 차단 감지 -> 안전 중단")
        return 0

    filled = 0
    for idx, row in enumerate(targets, 1):
        rid = row["id"]
        ko = row["ko_name"]
        snum = extract_num(row.get("address", ""))
        queries = build_queries(row)
        search_list = list(dict.fromkeys([q for q in [queries[0] if queries else "", snum] if q]))
        found_pid = ""

        for q in search_list:
            try:
                inp = page.locator("input[type='text'], input[type='search']").first
                inp.wait_for(state="visible", timeout=12000)
                inp.fill("")
                inp.fill(q)
                btn = page.locator("button:has-text('Search'), button[aria-label*='search' i]").first
                if btn.count() > 0:
                    btn.click()
                else:
                    inp.press("Enter")
                page.wait_for_timeout(random.randint(4500, 6500))
            except Exception:
                page.goto(GNR_URL, timeout=30000, wait_until="domcontentloaded")
                page.wait_for_timeout(3500)
                continue

            body = page.inner_text("body")
            if "403 Forbidden" in body:
                print("🛑 [GNR] 403 차단 감지 -> 안전 중단")
                return filled

            cards = body.split("View Inspection")
            matched_idx = -1
            for c_idx, card in enumerate(cards[:-1]):
                if is_card_match(card[-600:], snum, queries, row.get("city", "")):
                    matched_idx = c_idx
                    break

            if matched_idx != -1:
                captured["pid"] = ""
                btns = page.get_by_text("View Inspection")
                if btns.count() > matched_idx:
                    b = btns.nth(matched_idx)
                    href = b.get_attribute("href") or ""
                    m = UUID_RE.search(href)
                    if m:
                        captured["pid"] = m.group(1).upper()
                    else:
                        b.click()
                        page.wait_for_timeout(3500)
                        m2 = UUID_RE.search(page.url) or UUID_RE.search(page.content())
                        if m2 and not captured["pid"]:
                            captured["pid"] = m2.group(1).upper()

                cand = captured["pid"]
                if cand and len(cand) == 36 and cand not in used_permits:
                    found_pid = cand

                page.goto(GNR_URL, timeout=30000, wait_until="domcontentloaded")
                page.wait_for_timeout(3000)
                if found_pid:
                    break

        if found_pid:
            used_permits.add(found_pid)
            row["permit_number"] = found_pid
            if rid in rest_by_id:
                rest_by_id[rid]["permit_number"] = found_pid
                rest_by_id[rid]["report_url"] = f"{GNR_URL}/permit/?permitID={found_pid.lower()}"
            safe_write_json(MASTER_FILE, master_rows)
            safe_write_json(REST_FILE, rest_rows)
            filled += 1
            print(f"[GNR {idx}/{len(targets)}] ✅ {ko} -> {found_pid}")
        else:
            print(f"[GNR {idx}/{len(targets)}] ⏭️ 미매칭: {ko} ({queries[0] if queries else ''})")
    return filled



def search_ga_dph(page, targets, master_rows, rest_rows, rest_by_id, used_permits):
    if not targets:
        return 0
    page.goto(GA_URL, timeout=30000, wait_until="domcontentloaded")
    page.wait_for_timeout(3500)
    if "403 Forbidden" in page.inner_text("body"):
        print("🛑 [GA DPH] 403 차단 감지 -> 안전 중단")
        return 0

    filled = 0
    for idx, row in enumerate(targets, 1):
        rid = row["id"]
        ko = row["ko_name"]
        snum = extract_num(row.get("address", ""))
        queries = build_queries(row)
        found_pid = ""

        for q in queries[:2]:
            try:
                page.goto(GA_URL, timeout=30000, wait_until="domcontentloaded")
                page.wait_for_timeout(2000)
                if "403 Forbidden" in page.inner_text("body"):
                    print("🛑 [GA DPH] 403 차단 감지 -> 안전 중단")
                    return filled

                inp = page.get_by_placeholder("Name or zip code of establishment")
                inp.fill("")
                inp.fill(q)
                page.get_by_role("button", name="Search").first.click()
                page.wait_for_timeout(random.randint(4500, 6500))
                body = page.inner_text("body")
                if "403 Forbidden" in body:
                    print("🛑 [GA DPH] 403 차단 감지 -> 안전 중단")
                    return filled

                blocks = body.split("Last Inspection Score:")
                for b_idx in range(len(blocks) - 1):
                    prev_tail = re.split(r"Last Inspection Date:\s*[\d-]+", blocks[b_idx])[-1]
                    header = prev_tail[-450:]
                    if is_card_match(header, snum, queries, row.get("city", "")):
                        m_lbl = re.search(r"Permit\s*Number\s*:\s*([A-Z0-9-]{6,20})", header, re.I)
                        m_fsp = FSP_RE.search(header)
                        cand = (m_lbl.group(1) if m_lbl else (m_fsp.group(1) if m_fsp else "")).strip().upper()
                        if cand and cand not in used_permits:
                            found_pid = cand
                            break
                if found_pid:
                    break
            except Exception as e:
                print(f"⚠️ [GA {idx}/{len(targets)}] 일시 지연: {e}")
                page.wait_for_timeout(4000)

        if found_pid:
            used_permits.add(found_pid)
            row["permit_number"] = found_pid
            if rid in rest_by_id:
                rest_by_id[rid]["permit_number"] = found_pid
            safe_write_json(MASTER_FILE, master_rows)
            safe_write_json(REST_FILE, rest_rows)
            filled += 1
            print(f"[GA {idx}/{len(targets)}] ✅ {ko} -> {found_pid}")
        else:
            print(f"[GA {idx}/{len(targets)}] ⏭️ 미매칭: {ko} ({queries[0] if queries else ''})")
    return filled

def main():
    limit = 40
    only_gnr = "--gnr" in sys.argv
    only_dph = "--dph" in sys.argv
    for arg in sys.argv:
        if arg.startswith("--limit="):
            limit = int(arg.split("=")[1])

    with open(MASTER_FILE, encoding="utf-8") as f:
        master_rows = json.load(f)
    with open(REST_FILE, encoding="utf-8") as f:
        rest_rows = json.load(f)

    rest_by_id = {str(r.get("id")): r for r in rest_rows if r.get("id")}
    used_permits = {
        str(r.get("permit_number", "")).strip().upper()
        for r in master_rows
        if str(r.get("permit_number", "")).strip()
    }

    targets = [
        r for r in master_rows
        if not str(r.get("permit_number", "")).strip()
        and "/" in str(r.get("verified_score", ""))
        and str(r.get("regulator", "")).upper() != "GDA"
        and str(r.get("verification_status", "")).lower() != "deleted"
    ]

    gnr_targets = [r for r in targets if str(r.get("county", "")).lower() == "gwinnett"]
    dph_targets = [r for r in targets if str(r.get("county", "")).lower() != "gwinnett"]

    if only_gnr:
        dph_targets = []
    if only_dph:
        gnr_targets = []

    gnr_targets = gnr_targets[:limit]
    dph_targets = dph_targets[:limit]

    print(f"🚀 퍼밋 미보유 40곳 조회 시작 (이번 배치 -> GNR: {len(gnr_targets)}곳 / GA DPH: {len(dph_targets)}곳)")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            ignore_https_errors=True,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        )
        page = context.new_page()
        c1 = search_gnr(page, gnr_targets, master_rows, rest_rows, rest_by_id, used_permits)
        c2 = search_ga_dph(page, dph_targets, master_rows, rest_rows, rest_by_id, used_permits)
        browser.close()

    print(f"\n🎉 완료! 신규 퍼밋번호 확보: GNR {c1}곳 + GA DPH {c2}곳 = 총 {c1 + c2}곳")

if __name__ == "__main__":
    main()
