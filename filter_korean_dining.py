import json, os, re, shutil

BASE_DIR = r"C:\JOE\georgia-info"
DINING_PATH = os.path.join(BASE_DIR, "data", "dining.json")
SAMPLE_PATH = os.path.join(BASE_DIR, "sample_data.json")

# 안전 백업 생성
shutil.copy2(DINING_PATH, DINING_PATH + ".bak")
shutil.copy2(SAMPLE_PATH, SAMPLE_PATH + ".bak")

# 1) 무조건 제외할 비한인 업종/프랜차이즈 키워드
EXCLUDE_KEYWORDS = [
    "mediterranean", "mexican", "chipotle", "taco", "burrito", "pizza", "domino",
    "mcdonald", "burger king", "wendy", "subway", "panda express", "chick-fil-a",
    "popeyes", "kfc", "waffle house", "ihop", "denny", "applebee", "chili's",
    "olive garden", "red lobster", "outback", "longhorn", "panera", "starbucks",
    "dunkin", "zaxby", "bojangles", "arbys", "arby's", "sonic", "dairy queen",
    "thai", "vietnamese", "pho", "indian", "curry", "italian", "greek", "cantina",
    "hibachi", "shogun", "benihana", "kura", "sarku", "teriyaki madness"
]

# 2) 한인 업소/한식 대표 영문 키워드 (한글 상호가 없더라도 유지할 대상)
KOREAN_ALLOW_KEYWORDS = [
    "korean", "k-bbq", "kbbq", "kimchi", "bulgogi", "galbi", "kalbi", "bibimbap",
    "tofu", "soondubu", "sundubu", "seoul", "gangnam", "kang nam", "busan", "pusan",
    "jeju", "han", "chosun", "jang su", "jangsu", "yet tuh", "yettuh", "ari ",
    "bonchon", "bb.q", "pelicana", "choong man", "cm chicken", "thank u chicken",
    "tous les jours", "paris baguette", "shilla", "lotte", "h mart", "hmart",
    "mega mart", "assiblaza", "assi", "9292", "678", "iron age", "breakers",
    "honey pig", "dae bak", "daebak", "myung ga", "so kong dong", "bcd",
    "stone bowl", "cupbop", "hanshin", "paik", "hong kong banjum", "yup dduk",
    "sulbing", "snowflake", "cafe blue", "white windmill", "mozart", "tree story",
    "hansel", "boba theory", "gong cha", "tiger sugar", "umaido", "jinya"
]

def is_korean_dining(item):
    name_ko = str(item.get("name", ""))
    name_en = str(item.get("name_en", "")).lower()
    full_text = f"{name_ko.lower()} {name_en}"

    # 제외 키워드가 포함되어 있으면 탈락
    for ex in EXCLUDE_KEYWORDS:
        if ex in full_text:
            return False

    # 한글 상호명이 명확히 매핑된 경우 유지 (단, 단순 음차만 된 일반 식당 제외)
    if re.search(r"[가-힣]", name_ko) and "(" not in name_ko:
        return True

    # 한인/한식 허용 키워드가 포함된 경우 유지
    for allow in KOREAN_ALLOW_KEYWORDS:
        if allow in full_text:
            return True

    return False

with open(DINING_PATH, "r", encoding="utf-8") as f:
    dining = json.load(f)

kept = []
removed = []

for item in dining:
    if is_korean_dining(item):
        kept.append(item)
    else:
        removed.append(f"{item.get('name')} ({item.get('city')})")

with open(DINING_PATH, "w", encoding="utf-8") as f:
    json.dump(kept, f, ensure_ascii=False, indent=2)

# sample_data.json 업데이트
with open(SAMPLE_PATH, "r", encoding="utf-8") as f:
    sample = json.load(f)

non_dining = [item for item in sample if item.get("category") != "dining"]
merged = non_dining + kept

with open(SAMPLE_PATH, "w", encoding="utf-8") as f:
    json.dump(merged, f, ensure_ascii=False, indent=2)

print(f"✅ 정제 완료: {len(dining)}곳 -> 한인 식당 {len(kept)}곳 유지 ({len(removed)}곳 제외됨)")
print("--- 제외된 비한인 식당 목록 ---")
for r in removed[:25]:
    print(" -", r)
if len(removed) > 25:
    print(f" ... 외 {len(removed) - 25}곳")
