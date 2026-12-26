from playwright.sync_api import sync_playwright
from sync_all_restaurants import crawl_gwinnett

def main():
    targets = [
        {
            "ko_name": "스시 유카 (상호검색)",
            "en_name": "Sushi Yuka",
            "search_keyword": "Yuka",
            "city": "Suwanee",
            "county": "Gwinnett",
            "address": "1197 Old Peachtree Rd NW, Suwanee, GA 30024",
            "phone": "",
        },
        {
            "ko_name": "스시 유카 (번지검색)",
            "en_name": "Sushi Yuka",
            "search_keyword": "1197 Old Peachtree",
            "city": "Suwanee",
            "county": "Gwinnett",
            "address": "1197 Old Peachtree Rd NW, Suwanee, GA 30024",
            "phone": "",
        },
    ]

    restaurants = [
        {
            **t,
            "score_or_grade": "",
            "dining_metrics": {"history": ""},
            "dining_metrics_en": {"history": ""},
            "ai_summary": {"detailed_report": ""},
            "ai_summary_en": {"detailed_report": ""},
        }
        for t in targets
    ]

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        crawl_gwinnett(page, targets, restaurants)
        browser.close()

    print("\n=== [귀넷 보건국 GNR 조회 결과] ===")
    for r in restaurants:
        print(f"• {r['ko_name']} ({r['search_keyword']}) -> 점수: {r.get('score_or_grade') or '미확인'} | 상세: {r.get('raw_details', '없음')}")

if __name__ == "__main__":
    main()
