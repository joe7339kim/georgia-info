import json, re
from collections import defaultdict

with open("sample_data.json", "r", encoding="utf-8") as f:
    data = json.load(f)

rests = [x for x in data if x.get("category") == "restaurant"]

# 1. 실제 크롤링(raw_details 보유) 업소의 번지 및 정규화 영문명 맵핑
real_by_num = defaultdict(list)
for x in rests:
    if x.get("raw_details"):
        m = re.match(r"^\d+", x.get("address", "").strip())
        num = m.group(0) if m else ""
        real_by_num[num].append(x)

# 2. 동일 번지 내 이름 중복 탐지용 카운터
seen_num_ko = defaultdict(list)
seen_num_en = defaultdict(list)
for x in rests:
    m = re.match(r"^\d+", x.get("address", "").strip())
    num = m.group(0) if m else ""
    ko_norm = re.sub(r"[^가-힣a-z0-9]", "", x.get("ko_name", "").lower())
    en_norm = re.sub(r"[^a-z0-9]", "", x.get("en_name", "").lower())
    if num and ko_norm:
        seen_num_ko[(num, ko_norm)].append(x["id"])
    if num and en_norm:
        seen_num_en[(num, en_norm)].append(x["id"])

# 영문-한글 명백한 불일치 오매핑 의심 키워드 쌍
mismatch_pairs = [
    ("카페베네", "sgdtofu"), ("반찬집", "paik"), ("더베이크", "sushicafe"),
    ("만두랑", "hansel"), ("쉐프장", "ssingpocha"), ("미사리", "chodang"),
    ("탑클라우드", "ironage"), ("커피바이핸드", "bonchon"), ("엄마찬스", "whitewindmill"),
    ("강서설렁탕", "noodlestory"), ("중국집", "cafeblue"), ("새벽집", "yupdduk"),
    ("감빠이", "bonchon"), ("99치킨", "parisbaguette")
]

suspects = []
clean_items = []

for x in rests:
    reasons = []
    score = str(x.get("score_or_grade", ""))
    has_raw = bool(x.get("raw_details"))
    ko_norm = re.sub(r"[^가-힣a-z0-9]", "", x.get("ko_name", "").lower())
    en_norm = re.sub(r"[^a-z0-9]", "", x.get("en_name", "").lower())
    m = re.match(r"^\d+", x.get("address", "").strip())
    num = m.group(0) if m else ""

    # 판정 1: 원문 없는 점수 (가짜 시드 점수 또는 타 매장 점수 오복사)
    if not has_raw and ("점" in score or "/" in score):
        reasons.append("원문없는_가짜/오매핑점수")

    # 판정 2: 한영 상호명 불일치 오매핑
    for ko_k, en_k in mismatch_pairs:
        if ko_k in ko_norm and en_k in en_norm:
            reasons.append("한영상호_불일치오매핑")
            break

    # 판정 3: 동일 번지 내 중복 등록 (원문 없는 쪽을 의심 항목으로 분류)
    if not has_raw:
        if num and ko_norm and len(seen_num_ko[(num, ko_norm)]) > 1:
            reasons.append("동일번지_한글명중복")
        elif num and en_norm and len(seen_num_en[(num, en_norm)]) > 1:
            reasons.append("동일번지_영문명중복")
        else:
            # 실제 크롤링본과 한영 동의어로 겹치는 경우
            alias = {
                "서울순두부": "seoultofu", "곱창쌀롱": "gopchangsalon", "카우와우": "cowwow",
                "페리카나": "pelicana", "허니피그": "honeypig", "서라벌": "seorabeol",
                "장수장": "jangsujang", "미송일식": "sushimisong", "스시모모": "sushimomo",
                "강남일식": "kangnam", "만천홍": "manchun", "한일관": "hanil",
                "케이팩토리": "kfactory", "이자가야ozuri": "ozuri", "오주리이자카야": "ozuri"
            }
            for k_alias, e_alias in alias.items():
                if k_alias in ko_norm:
                    for r_item in real_by_num.get(num, []):
                        if e_alias in re.sub(r"[^a-z0-9]", "", r_item.get("en_name", "").lower()):
                            reasons.append("실제크롤링본과_중복")
                            break

    line = f"[{x['id']}] {x['ko_name']} ({x['en_name']}) | {score} | {x['updated_date']} | {x['address']}"
    if reasons:
        suspects.append(f"{line}  ==> 사유: {', '.join(set(reasons))}")
    else:
        clean_items.append(line)

with open("suspected_fake_items.txt", "w", encoding="utf-8-sig") as f1:
    f1.write(f"=== 가짜·오매핑·중복 의심 식당 목록 (총 {len(suspects)}건) ===\n\n")
    f1.write("\n".join(suspects))

with open("verified_clean_items.txt", "w", encoding="utf-8-sig") as f2:
    f2.write(f"=== 의심 항목을 제외한 정상 식당 목록 (총 {len(clean_items)}건) ===\n\n")
    f2.write("\n".join(clean_items))

print(f"생성 완료! 의심 항목: {len(suspects)}건 / 정상 항목: {len(clean_items)}건")
