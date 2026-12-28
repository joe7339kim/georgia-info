import re
from playwright.sync_api import sync_playwright

def inspect_gnr_detail():
    print("🔍 귀넷 보건국 상세 페이지 URL 및 내부 데이터 확인 중...")
    url = "https://" + "inspections.myhealthdepartment" + ".com/gwinnett-ga"
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            ignore_https_errors=True,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        )
        page = context.new_page()
        page.goto(url, timeout=30000, wait_until="domcontentloaded")
        page.wait_for_timeout(3000)

        inp = page.get_by_placeholder("Search...").first
        inp.fill("SUPER HIBACHI BUFFET")
        page.get_by_role("button", name="Search").first.click()
        page.wait_for_timeout(5000)

        page.get_by_text("View Inspection").first.click()
        page.wait_for_timeout(4000)

        print("DETAIL_URL:", page.url)
        html = page.content()
        for m in re.finditer(r"(?:permit|facility|license|establishment)[^\"'<>\n]{0,40}", html, re.IGNORECASE):
            print("HTML_MATCH:", m.group(0))

        browser.close()

if __name__ == "__main__":
    inspect_gnr_detail()
