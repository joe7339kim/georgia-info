import json
import random
from playwright.sync_api import sync_playwright
from safe_io import safe_write_json

MASTER_FILE = "raw_data/master_restaurants.json"
REST_FILE = "data/restaurants.json"
GNR_BASE = "https://" + "inspections.myhealthdepartment" + ".com/gwinnett-ga"

# 방금 fetch_permits_from_sitemap.py로 추가된 40곳의 UUID 목록
NEW_UUIDS = {
    "35A628FA-6F1D-4330-9F45-F0EE15348C6B", "E14DDE95-9DE3-4F25-BD1F-D12A1EC00BCE",
    "5782693F-D853-4B8F-8B28-2A4931641169", "A559FA14-BB85-4B23-9B94-B6D50E5B4D89",
    "4B1BE99E-5ABE-4E76-9B98-6FDD6F37FAA0", "842A2F9D-A4F0-4699-A86B-41E5428B0169",
    "C655DA0D-B319-47BA-94EA-A05A21E8D1AD", "0302062B-AE61-4818-BFB0-995563BD9B9D",
    "817BF40C-CE95-4298-8CB8-8D126AAAB179", "8C0EDC23-4118-421A-A5D3-D59C9938C14A",
    "9F75AAF0-BC02-4E8A-BCA7-E1C195CF0526", "25975C41-22DE-48B8-980A-EE8BFB704774",
    "F9CB0010-664C-46F7-8F74-7E79BB1238FD", "4B266FAB-D9C7-4E6E-89FD-7F79D4BC0D53",
    "07458274-4FE9-4026-9C2D-CF31063A80F0", "9A7AAA1E-85DC-4FCE-B8B2-2157DC5DE351",
    "741F8446-6B79-4478-9174-AEFBAE39015D", "34D2A9A8-3CBF-4CB0-B415-3BE166B1C761",
    "9655F5FB-DE4F-4D97-A1F1-E92FEF7EB8D0", "7F4034BB-EECB-4F78-9847-C8237AB0406C",
    "42EAD1B2-11D3-4DDF-9084-789EC273EBD0", "7D69FBE2-18EF-445D-BE1D-7D051B5F221D",
    "9E0B9725-CDE3-4691-AE3B-2C26ECC856EB", "C65A6C84-52E8-4D2D-9A54-0CCA8CBE9588",
    "D8EFD684-9FB5-4592-B85D-7EA805888DB3", "9BA6CB95-AB20-4338-A15B-8DB556D7B448",
    "90583CF5-30CE-4556-934A-E076EDCA9A38", "A73C9D80-20D3-49E7-A108-CEFE6EDCEBC4",
    "099F42CA-ACF7-40D3-BEFB-6B183E88EA30", "88F2EE03-49CB-469C-8559-51886C998BAC",
    "EB65E261-CA1D-49CC-BA9F-18A31569DA8E", "B6459A9B-D372-49A8-A854-C8F0F0DA4D9D",
    "BC47A151-1AF7-462A-B57E-93E2AE37ABB9", "8CA19D1E-FF91-4D09-BF44-8348B9138053",
    "1604F43E-7EDC-40A6-AEC7-C580F2C0EAA8", "2353448D-DF91-4A27-AAE2-9BCF456FAA00",
    "74DC86CF-B4F7-499F-B4C0-E1D6478EFAA5", "D21D6942-3DF4-4D18-AE33-61370C316B62",
    "D070D621-3AC3-412F-92B9-77D8B704E85B", "EE35080A-A905-45B4-9681-2FE32BCF5BF4",
}

def main():
    with open(MASTER_FILE, encoding="utf-8") as f:
        master_rows = json.load(f)
    with open(REST_FILE, encoding="utf-8") as f:
        rest_rows = json.load(f)

    rest_by_id = {str(r.get("id")): r for r in rest_rows if r.get("id")}
    targets = [r for r in master_rows if str(r.get("permit_number", "")).upper() in NEW_UUIDS]
    print(f"🔍 신규 추출 UUID {len(targets)}건 귀넷 보건국 실존 여부 검증 시작...")

    valid_cnt = 0
    invalid_cnt = 0

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            ignore_https_errors=True,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        )
        page = context.new_page()

        for idx, row in enumerate(targets, 1):
            pid = row["permit_number"].upper()
            ko = row["ko_name"]
            rid = row["id"]
            county = str(row.get("county", "")).lower()

            # 귀넷 외 카운티(DeKalb, Fulton 등)는 GNR URL 대상이 아님
            if county != "gwinnett":
                row["permit_number"] = ""
                if rid in rest_by_id:
                    rest_by_id[rid]["permit_number"] = ""
                invalid_cnt += 1
                print(f"[{idx}/{len(targets)}] 🧹 비귀넷({county}) 내부 UUID 제거: {ko}")
                continue

            test_url = f"{GNR_BASE}/permit/?permitID={pid.lower()}"
            try:
                page.goto(test_url, timeout=25000, wait_until="domcontentloaded")
                page.wait_for_timeout(random.randint(2500, 3500))
                body = page.inner_text("body")
                if "403 Forbidden" in body:
                    print("🛑 403 차단 감지 -> 안전 중단")
                    break

                # 실제 보건국 리포트 페이지에는 'Permit Type' 또는 'Inspections List' / 점수가 표시됨
                is_real = ("Permit Type" in body or "Inspections List" in body or "Current Inspections" in body) and ("No inspections" not in body)
            except Exception:
                is_real = False

            if is_real:
                valid_cnt += 1
                print(f"[{idx}/{len(targets)}] ✅ 실제 귀넷 보건국 permitID 확인: {ko} -> {pid}")
            else:
                invalid_cnt += 1
                row["permit_number"] = ""
                if rid in rest_by_id:
                    rest_by_id[rid]["permit_number"] = ""
                    rest_by_id[rid]["report_url"] = GNR_BASE
                print(f"[{idx}/{len(targets)}] 🧹 KrudAlert 내부 UUID 원복(비움): {ko}")

            safe_write_json(MASTER_FILE, master_rows)
            safe_write_json(REST_FILE, rest_rows)

        browser.close()

    print(f"\n🎉 검증 완료! 실제 보건국 permitID: {valid_cnt}곳 / 내부 UUID 원복: {invalid_cnt}곳")

if __name__ == "__main__":
    main()
