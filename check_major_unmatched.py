import random
from playwright.sync_api import sync_playwright

BRANDS = [
    "Paris Baguette",
    "White Windmill",
    "Tous Les Jours",
    "Mozart",
    "Caffebene",
    "So Kong Dong",
    "Jaws"
]

def main():
    url = "https://" + "inspections.myhealthdepartment" + ".com/gwinnett-ga"
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            ignore_https_errors=True,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        )
        page = context.new_page()
        page.goto(url, timeout=30000, wait_until="networkidle")
        page.wait_for_timeout(2500)

        for b in BRANDS:
            inp = page.get_by_placeholder("Search...").first
            inp.fill("")
            inp.fill(b)
            page.get_by_role("button", name="Search").first.click()
            page.wait_for_timeout(random.randint(4000, 5500))

            body = page.inner_text("body")
            cards = body.split("View Inspection")
            print(f"\n=== 검색어: [{b}] (결과 {max(0, len(cards)-1)}건) ===")
            for c in cards[:-1]:
                lines = [ln.strip() for ln in c.strip().split("\n") if ln.strip()]
                print("  ->", " | ".join(lines[-5:]))

        browser.close()

if __name__ == "__main__":
    main()
