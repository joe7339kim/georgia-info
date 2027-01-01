import json
import random
import re
from playwright.sync_api import sync_playwright
from safe_io import safe_write_json

MASTER_FILE = "raw_data/master_restaurants.json"
REST_FILE = "data/restaurants.json"
BASE_URL = "https://" + "krudalert" + ".com/ga"

UUID_RE = re.compile(
    r"([0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12})"
)
FSP_RE = re.compile(
    r"\b((?:FSP|FS)[-\s]?\d{3}[-\s]?\d{4,7}|(?!770|678|470|404|706|912|478|229)\d{3}-\d{3,6})\b",
    re.IGNORECASE,
)

def slugify_place(text):
    return re.sub(r"[^a-z0-9]+", "-", str(text or "").strip().lower()).strip("-")

def extract_slug(notes):
    m = re.search(r"\(([a-z0-9-]+)\)", str(notes or ""))
    return m.group(1) if m else ""

def main():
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
        and extract_slug(r.get("notes"))
        and str(r.get("verification_status", "")).lower() != "deleted"
    ]

    print(f"🔎 외부 Sitemap 슬러그 보유 퍼밋 미확보 대상: {len(targets)}곳")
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

        for idx, row in enumerate(targets, 1):
            rid = row["id"]
            ko = row["ko_name"]
            county_slug = slugify_place(row.get("county"))
            city_slug = slugify_place(row.get("city"))
            item_slug = extract_slug(row.get("notes"))

            urls = [f"{BASE_URL}/{county_slug}/{city_slug}/{item_slug}"]
            # 슬러그 끝에 다른 도시명이 붙은 경우 보조 URL 추가
            m_tail = re.search(r"-([a-z]+)$", item_slug)
            if m_tail and m_tail.group(1) != city_slug:
                urls.append(f"{BASE_URL}/{county_slug}/{m_tail.group(1)}/{item_slug}")

            found_pid = ""
            for url in dict.fromkeys(urls):
                try:
                    resp = page.goto(url, timeout=25000, wait_until="domcontentloaded")
                    page.wait_for_timeout(random.randint(2500, 4000))
                    if not resp or resp.status >= 400:
                        continue
                    html = page.content()
                    body = page.inner_text("body")

                    m_uuid = UUID_RE.search(html)
                    m_lbl = re.search(r"Permit\s*(?:Number|ID|#)\s*[:#]?\s*([A-Z0-9-]{6,36})", body, re.I)
                    m_fsp = FSP_RE.search(body)

                    cand = ""
                    if m_uuid:
                        cand = m_uuid.group(1).upper()
                    elif m_lbl:
                        cand = m_lbl.group(1).strip().upper()
                    elif m_fsp:
                        cand = m_fsp.group(1).strip().upper()

                    if cand and cand not in used_permits:
                        found_pid = cand
                        break
                except Exception:
                    continue

            if found_pid:
                used_permits.add(found_pid)
                row["permit_number"] = found_pid
                if rid in rest_by_id:
                    rest_by_id[rid]["permit_number"] = found_pid
                    if len(found_pid) == 36 and str(row.get("county", "")).lower() == "gwinnett":
                        rest_by_id[rid]["report_url"] = f"https://myhealthdepartment.com{found_pid.lower()}"
                safe_write_json(MASTER_FILE, master_rows)
                safe_write_json(REST_FILE, rest_rows)
                filled += 1
                print(f"[{idx}/{len(targets)}] ✅ {ko} -> {found_pid}")
            else:
                print(f"[{idx}/{len(targets)}] ⏭️ 미확인: {ko} ({item_slug})")

        browser.close()

    print(f"\n🎉 완료! 외부 Sitemap 페이지에서 신규 퍼밋번호 {filled}곳 확보 및 양쪽 저장 완료!")

if __name__ == "__main__":
    main()
