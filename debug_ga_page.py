from playwright.sync_api import sync_playwright

url = "https://" + "ga.healthinspections" + ".us/stateofgeorgia/"
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_context(ignore_https_errors=True).new_page()
    page.goto(url, timeout=30000, wait_until="networkidle")
    page.wait_for_timeout(3000)

    print("=== 현재 페이지의 모든 input placeholder 목록 ===")
    for i in page.locator("input").all():
        print(" -", i.get_attribute("placeholder"), "| type:", i.get_attribute("type"), "| visible:", i.is_visible())

    print("\n=== 페이지 본문 상단 500자 ===")
    print(page.inner_text("body")[:500])
    browser.close()
