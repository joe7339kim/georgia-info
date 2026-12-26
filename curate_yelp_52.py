import csv
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_CURATED = os.path.join(BASE_DIR, "raw_data", "yelp_curated_52.csv")

CURATED_52 = [
    # Duluth (27)
    {"ko_name": "주주 시푸드 & 퓨전", "en_name": "JuJu Seafood and Fusion", "search_keyword": "JuJu", "city": "Duluth", "county": "Gwinnett", "address": "2590 Peachtree Industrial Blvd, Duluth, GA 30097", "phone": "(470) 294-1131", "specialty": "한식 · 해산물/퓨전"},
    {"ko_name": "유미 카츠", "en_name": "Yumee Katsu", "search_keyword": "Yumee Katsu", "city": "Duluth", "county": "Gwinnett", "address": "3473 Old Norcross Rd, Duluth, GA 30096", "phone": "", "specialty": "일식 · 돈카츠"},
    {"ko_name": "대발이네 2호점", "en_name": "Daebal House 2", "search_keyword": "Daebal", "city": "Duluth", "county": "Gwinnett", "address": "2550 Pleasant Hill Rd, Duluth, GA 30096", "phone": "(470) 249-1236", "specialty": "한식 · 주점/구이"},
    {"ko_name": "더 크림 카페", "en_name": "The Cream", "search_keyword": "The Cream", "city": "Duluth", "county": "Gwinnett", "address": "3455 Duluth Hwy, Duluth, GA 30096", "phone": "(470) 755-6545", "specialty": "카페 · 베이커리 · 떡집"},
    {"ko_name": "강스테이블", "en_name": "Kang's Table", "search_keyword": "Kang's Table", "city": "Duluth", "county": "Gwinnett", "address": "3312 Peachtree Industrial Blvd, Duluth, GA 30096", "phone": "", "specialty": "한식 · 해산물"},
    {"ko_name": "취하고 포차", "en_name": "Chui Ha Go Pocha", "search_keyword": "Chui Ha Go", "city": "Duluth", "county": "Gwinnett", "address": "3230 Steve Reynolds Blvd, Duluth, GA 30096", "phone": "(678) 395-4762", "specialty": "한식 · 포차/주점"},
    {"ko_name": "광주국수", "en_name": "Gwangju Noodles", "search_keyword": "Gwangju", "city": "Duluth", "county": "Gwinnett", "address": "3675 Satellite Blvd NW, Duluth, GA 30096", "phone": "(470) 292-3347", "specialty": "한식 · 분식/면요리"},
    {"ko_name": "교동짬뽕", "en_name": "Gyodong", "search_keyword": "Gyodong", "city": "Duluth", "county": "Gwinnett", "address": "2570 Pleasant Hill Rd, Duluth, GA 30096", "phone": "", "specialty": "중식 · 중화요리"},
    {"ko_name": "리누 아시안 퓨전", "en_name": "Rinoo", "search_keyword": "Rinoo", "city": "Duluth", "county": "Gwinnett", "address": "3455 Peachtree Industrial Blvd, Duluth, GA 30096", "phone": "(678) 242-8363", "specialty": "월남국수 · 아시안"},
    {"ko_name": "정스키친", "en_name": "Jungs Kitchen", "search_keyword": "Jungs Kitchen", "city": "Duluth", "county": "Gwinnett", "address": "3555 Gwinnett Pl Dr NW, Duluth, GA 30096", "phone": "(470) 522-4803", "specialty": "한식 · 일반"},
    {"ko_name": "하나 한식당", "en_name": "Hana", "search_keyword": "Hana", "city": "Duluth", "county": "Gwinnett", "address": "1160 Old Peachtree Rd NW, Duluth, GA 30097", "phone": "(470) 395-5970", "specialty": "한식 · 일반"},
    {"ko_name": "수라 코리안 비스트로", "en_name": "Sura Korean Bistro", "search_keyword": "Sura", "city": "Duluth", "county": "Gwinnett", "address": "2106 Pleasant Hill Rd, Duluth, GA 30096", "phone": "", "specialty": "한식 · 일반"},
    {"ko_name": "진미가든", "en_name": "Jin Mi Garden", "search_keyword": "Jin Mi", "city": "Duluth", "county": "Gwinnett", "address": "2863 Peachtree Industrial Blvd, Duluth, GA 30097", "phone": "(770) 418-9579", "specialty": "한식 · 일반"},
    {"ko_name": "배고픈 소 코리안 BBQ", "en_name": "Hungry Cow Korean BBQ House", "search_keyword": "Hungry Cow", "city": "Duluth", "county": "Gwinnett", "address": "1590 Pleasant Hill Rd, Duluth, GA 30096", "phone": "(470) 395-8147", "specialty": "한식 · 고기구이"},
    {"ko_name": "포차 55", "en_name": "Pocha 55", "search_keyword": "Pocha 55", "city": "Duluth", "county": "Gwinnett", "address": "2550 Pleasant Hill Rd, Duluth, GA 30096", "phone": "(470) 860-1005", "specialty": "한식 · 포차/주점"},
    {"ko_name": "황소고집", "en_name": "Hwangso Gozip", "search_keyword": "Hwangso", "city": "Duluth", "county": "Gwinnett", "address": "2180 Merchants Way, Duluth, GA 30096", "phone": "", "specialty": "한식 · 고기구이"},
    {"ko_name": "카페 K 라면", "en_name": "Cafe K Ramyun", "search_keyword": "Cafe K", "city": "Duluth", "county": "Gwinnett", "address": "2131 Pleasant Hill Rd, Duluth, GA 30096", "phone": "(943) 240-7918", "specialty": "분식 · 떡볶이"},
    {"ko_name": "시선 이자카야", "en_name": "Sea Sun Izakaya", "search_keyword": "Sea Sun", "city": "Duluth", "county": "Gwinnett", "address": "2400 Satellite Blvd NW, Duluth, GA 30096", "phone": "(678) 395-3079", "specialty": "일식 · 이자카야"},
    {"ko_name": "도토화 캐더링 하우스", "en_name": "To To Wha Catering House", "search_keyword": "To To Wha", "city": "Duluth", "county": "Gwinnett", "address": "2645 N Berkeley Lake Rd, Duluth, GA 30096", "phone": "", "specialty": "반찬 · 캐더링"},
    {"ko_name": "만두 핫팟", "en_name": "Man Doo Hot Pot", "search_keyword": "Man Doo", "city": "Duluth", "county": "Gwinnett", "address": "2550 Pleasant Hill Rd, Duluth, GA 30096", "phone": "(770) 476-8599", "specialty": "한식 · 전골/샤브"},
    {"ko_name": "마산아구찜", "en_name": "Masan Ahgujjim", "search_keyword": "Masan", "city": "Duluth", "county": "Gwinnett", "address": "2550 Pleasant Hill Rd, Duluth, GA 30096", "phone": "", "specialty": "한식 · 해산물/찜"},
    {"ko_name": "K 라멘 카페", "en_name": "k Ramen Cafe", "search_keyword": "Ramen Cafe", "city": "Berkeley Lake", "county": "Gwinnett", "address": "2400 Satellite Blvd, Berkeley Lake, GA 30096", "phone": "(470) 807-4282", "specialty": "분식 · 면요리"},
    {"ko_name": "골목대장", "en_name": "Golmok Daejang", "search_keyword": "Golmok", "city": "Duluth", "county": "Gwinnett", "address": "2605 Pleasant Hill Rd Suite 600A, Duluth, GA 30096", "phone": "(470) 459-5953", "specialty": "한식 · 포차/주점"},
    {"ko_name": "심플리 김치", "en_name": "Simply Kimchi", "search_keyword": "Simply Kimchi", "city": "Duluth", "county": "Gwinnett", "address": "4319 Abbotts Bridge Rd, Duluth, GA 30097", "phone": "(770) 356-9652", "specialty": "반찬 · 캐더링"},
    {"ko_name": "더 반찬", "en_name": "The Banchan", "search_keyword": "The Banchan", "city": "Duluth", "county": "Gwinnett", "address": "3230 Steve Reynolds Blvd, Duluth, GA 30096", "phone": "", "specialty": "반찬 · 캐더링"},
    {"ko_name": "굿윈 티 하우스", "en_name": "Goodwin Tea House & More", "search_keyword": "Goodwin", "city": "Duluth", "county": "Gwinnett", "address": "3455 Peachtree Industrial Blvd, Duluth, GA 30096", "phone": "(470) 294-1171", "specialty": "카페 · 베이커리 · 떡집"},
    {"ko_name": "스노우플레이크 티 하우스", "en_name": "Snowflake Tea House", "search_keyword": "Snowflake", "city": "Duluth", "county": "Gwinnett", "address": "2180 Pleasant Hill Rd, Duluth, GA 30096", "phone": "(678) 475-1560", "specialty": "카페 · 베이커리 · 떡집"},
    # Suwanee (10)
    {"ko_name": "서울설렁탕 (스와니)", "en_name": "Seoul Seolleongtang", "search_keyword": "Seoul Seolleongtang", "city": "Suwanee", "county": "Gwinnett", "address": "1197 Old Peachtree Rd NW, Suwanee, GA 30024", "phone": "(770) 701-4848", "specialty": "한식 · 국밥/탕"},
    {"ko_name": "소주박스", "en_name": "Soju Box", "search_keyword": "Soju Box", "city": "Suwanee", "county": "Gwinnett", "address": "1291 Old Peachtree Rd NW, Suwanee, GA 30024", "phone": "(678) 629-3127", "specialty": "한식 · 포차/주점"},
    {"ko_name": "요기 한식·치킨", "en_name": "Yogi", "search_keyword": "Yogi", "city": "Suwanee", "county": "Gwinnett", "address": "80 Horizon Dr, Suwanee, GA 30024", "phone": "(678) 926-3019", "specialty": "치킨 · 펍"},
    {"ko_name": "또래오래 치킨 (스와니 H마트)", "en_name": "ToreOre Chicken and Joy", "search_keyword": "ToreOre", "city": "Suwanee", "county": "Gwinnett", "address": "2700 Lawrenceville Suwanee Rd NE, Suwanee, GA 30024", "phone": "(770) 932-9517", "specialty": "치킨 · 펍"},
    {"ko_name": "카페 믹스", "en_name": "Cafe Mixx", "search_keyword": "Cafe Mixx", "city": "Suwanee", "county": "Gwinnett", "address": "2925 Lawrenceville-Suwanee Rd, Suwanee, GA 30024", "phone": "(470) 326-5788", "specialty": "카페 · 베이커리 · 떡집"},
    {"ko_name": "푸드투고", "en_name": "Food 2 Go", "search_keyword": "Food 2 Go", "city": "Suwanee", "county": "Gwinnett", "address": "1052 Peachtree Industrial Blvd, Suwanee, GA 30024", "phone": "(678) 714-9696", "specialty": "치킨 · 펍"},
    {"ko_name": "토담", "en_name": "Todam", "search_keyword": "Todam", "city": "Suwanee", "county": "Gwinnett", "address": "3370 Lawrenceville Suwanee Rd, Suwanee, GA 30024", "phone": "(470) 589-1904", "specialty": "한식 · 일반"},
    {"ko_name": "BA 부처 & 그릴 코리안 BBQ", "en_name": "BA Butcher & Grill Korean BBQ", "search_keyword": "BA Butcher", "city": "Suwanee", "county": "Gwinnett", "address": "2850 Lawrenceville-Suwanee Rd, Suwanee, GA 30024", "phone": "(678) 926-3617", "specialty": "한식 · 고기구이"},
    {"ko_name": "모아 K 치킨", "en_name": "Moa K Chicken", "search_keyword": "Moa K", "city": "Suwanee", "county": "Gwinnett", "address": "2700 Lawrenceville-Suwanee Rd, Suwanee, GA 30024", "phone": "(470) 222-1443", "specialty": "치킨 · 펍"},
    {"ko_name": "더 포크스 카페", "en_name": "The Forks USA", "search_keyword": "The Forks", "city": "Suwanee", "county": "Gwinnett", "address": "80 Horizon Dr, Suwanee, GA 30024", "phone": "(678) 804-9567", "specialty": "카페 · 베이커리 · 떡집"},

    # Fulton (Johns Creek, Alpharetta, Roswell, Atlanta - 10)
    {"ko_name": "파파스 덤플링", "en_name": "Papa's Dumpling", "search_keyword": "Papa's Dumpling", "city": "Johns Creek", "county": "Fulton", "address": "11030 Medlock Bridge Rd, Johns Creek, GA 30097", "phone": "(470) 657-5188", "specialty": "중식 · 만두/요리"},
    {"ko_name": "비비큐 & 라이스 (존스크릭)", "en_name": "BBQ + Rice", "search_keyword": "BBQ + Rice", "city": "Johns Creek", "county": "Fulton", "address": "9775 Medlock Bridge Rd, Johns Creek, GA 30097", "phone": "(678) 579-5251", "specialty": "한식 · 퓨전"},
    {"ko_name": "포케락 아시안 그릴 (존스크릭)", "en_name": "Poke Rock Atlanta Bowl & Grill", "search_keyword": "Poke Rock", "city": "Johns Creek", "county": "Fulton", "address": "10990 State Bridge Rd, Johns Creek, GA 30022", "phone": "(678) 549-7564", "specialty": "월남국수 · 아시안"},
    {"ko_name": "미가 한식당 (존스크릭 H마트)", "en_name": "Miga", "search_keyword": "Miga", "city": "Johns Creek", "county": "Fulton", "address": "10820 Abbotts Bridge Rd, Johns Creek, GA 30097", "phone": "(678) 805-8414", "specialty": "한식 · 일반"},
    {"ko_name": "스시 매니아", "en_name": "Sushi Mania", "search_keyword": "Sushi Mania", "city": "Alpharetta", "county": "Fulton", "address": "3719 Old Alabama Rd, Alpharetta, GA 30022", "phone": "(678) 502-7452", "specialty": "일식 · 스시"},
    {"ko_name": "하트 앤 서울 카페", "en_name": "Heart and Seoul Cafe", "search_keyword": "Heart and Seoul", "city": "Roswell", "county": "Fulton", "address": "161 Norcross St, Roswell, GA 30075", "phone": "(678) 526-4933", "specialty": "카페 · 베이커리 · 떡집"},
    {"ko_name": "블라썸 트리", "en_name": "Blossom Tree", "search_keyword": "Blossom Tree", "city": "Atlanta", "county": "Fulton", "address": "64 Peachtree St NW, Atlanta, GA 30303", "phone": "(404) 223-7500", "specialty": "한식 · 퓨전"},
    {"ko_name": "페리카나 치킨 (미드타운)", "en_name": "Pelicana Chicken", "search_keyword": "Pelicana", "city": "Atlanta", "county": "Fulton", "address": "420 14th St NW, Atlanta, GA 30318", "phone": "(404) 464-5968", "specialty": "치킨 · 펍"},
    {"ko_name": "파크 27 코리안 BBQ & 바", "en_name": "Park 27 Korean BBQ and Bar", "search_keyword": "Park 27", "city": "Atlanta", "county": "Fulton", "address": "275 Baker St, Atlanta, GA 30313", "phone": "(404) 390-3009", "specialty": "한식 · 고기구이"},
    {"ko_name": "가자 코리안 바", "en_name": "Gaja Korean Bar", "search_keyword": "Gaja", "city": "Atlanta", "county": "Fulton", "address": "491 Flat Shoals Ave SE, Atlanta, GA 30316", "phone": "(404) 835-2126", "specialty": "한식 · 포차/주점"},

    # Gwinnett 외곽 & Forsyth (8)
    {"ko_name": "인크레드볼 코리안 그릴 (로렌스빌)", "en_name": "Incredbowl Korean Grill", "search_keyword": "Incredbowl", "city": "Lawrenceville", "county": "Gwinnett", "address": "4955 Sugarloaf Pkwy, Lawrenceville, GA 30044", "phone": "(470) 617-4062", "specialty": "한식 · 퓨전"},
    {"ko_name": "인크레드볼 코리안 그릴 (뷰포드)", "en_name": "Incredbowl Korean Grill", "search_keyword": "Incredbowl", "city": "Buford", "county": "Gwinnett", "address": "3350 Buford Dr, Buford, GA 30519", "phone": "(470) 525-5711", "specialty": "한식 · 퓨전"},
    {"ko_name": "BHC 치킨 (뷰포드)", "en_name": "BHC Chicken", "search_keyword": "BHC Chicken", "city": "Buford", "county": "Gwinnett", "address": "2925 Buford Dr, Buford, GA 30519", "phone": "(770) 789-9900", "specialty": "치킨 · 펍"},
    {"ko_name": "오케이 핫도그 (몰 오브 조지아)", "en_name": "Oh K-Dog Mall of Georgia", "search_keyword": "Oh K-Dog", "city": "Buford", "county": "Gwinnett", "address": "3333 Buford Dr, Buford, GA 30519", "phone": "(678) 926-3067", "specialty": "분식 · 떡볶이"},
    {"ko_name": "김치 레드 (피치트리코너스)", "en_name": "Kimchi Red", "search_keyword": "Kimchi Red", "city": "Peachtree Corners", "county": "Gwinnett", "address": "5145 Peachtree Pkwy NW, Peachtree Corners, GA 30092", "phone": "(470) 966-5447", "specialty": "치킨 · 펍"},
    {"ko_name": "비비큐 치킨 (노크로스)", "en_name": "bb.q Chicken Norcross", "search_keyword": "bb q", "city": "Norcross", "county": "Gwinnett", "address": "6110 Oakbrook Pkwy, Norcross, GA 30093", "phone": "(678) 336-9966", "specialty": "치킨 · 펍"},
    {"ko_name": "컵밥 (커밍)", "en_name": "Cupbop", "search_keyword": "Cupbop", "city": "Cumming", "county": "Forsyth", "address": "908 Buford Hwy, Cumming, GA 30041", "phone": "(678) 379-6572", "specialty": "한식 · 퓨전"},
    {"ko_name": "K 바이츠 (커밍)", "en_name": "K Bites", "search_keyword": "K Bites", "city": "Cumming", "county": "Forsyth", "address": "1595 Peachtree Pkwy, Cumming, GA 30041", "phone": "(470) 265-4708", "specialty": "한식 · 퓨전"},
]

fieldnames = ("ko_name", "en_name", "search_keyword", "city", "county", "address", "specialty", "phone")
with open(OUT_CURATED, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(CURATED_52)

print(f"✅ Yelp 정예 신규 한인 업소 {len(CURATED_52)}곳 검수용 CSV 생성 완료 -> {OUT_CURATED}")
