import json, os, re, shutil

BASE_DIR = r"C:\JOE\georgia-info"
DINING_PATH = os.path.join(BASE_DIR, "data", "dining.json")
SAMPLE_PATH = os.path.join(BASE_DIR, "sample_data.json")

# 백업에서 원본 복구 후 정밀 재필터링
shutil.copy2(DINING_PATH + ".bak", DINING_PATH)
shutil.copy2(SAMPLE_PATH + ".bak", SAMPLE_PATH)

with open(DINING_PATH, "r", encoding="utf-8") as f:
    dining = json.load(f)

EXCLUDE_KEYWORDS = [
    "mediterranean", "mexican", "mex mex", "frontera", "chipotle", "taco", "burrito",
    "pizza", "domino", "mcdonald", "burger king", "wendy", "subway", "panda express",
    "chick-fil-a", "popeyes", "kfc", "waffle house", "ihop", "denny", "applebee",
    "chili's", "olive garden", "red lobster", "outback", "longhorn", "panera",
    "starbucks", "dunkin", "zaxby", "bojangles", "arbys", "arby's", "sonic",
    "dairy queen", "thai", "vietnamese", "pho", "indian", "curry", "italian",
    "greek", "cantina", "hibachi", "shogun", "benihana", "kura", "sarku",
    "teriyaki madness", "bonefish", "porterhouse", "lolita", "cabo's"
]

# 철자 변형(bibimbab) 및 한식 상호(golmok, daejang 등) 모두 포함
KOREAN_ALLOW_KEYWORDS = [
    "korean", "k-bbq", "kbbq", "kimchi", "bulgogi", "galbi", "kalbi",
    "bibimbap", "bibimbab", "golmok", "daejang", "tofu", "soondubu", "sundubu",
    "seoul", "gangnam", "kang nam", "busan", "pusan", "jeju", "han", "chosun",
    "jang su", "jangsu", "yet tuh", "yettuh", "ari ", "bonchon", "bb.q",
    "pelicana", "choong man", "cm chicken", "thank u chicken", "tous les jours",
    "paris baguette", "shilla", "lotte", "h mart", "hmart", "mega mart",
    "assiblaza", "assi", "9292", "678", "iron age", "breakers", "honey pig",
    "dae bak", "daebak", "myung ga", "so kong dong", "bcd", "stone bowl",
    "cupbop", "hanshin", "paik", "hong kong banjum", "yup dduk", "sulbing",
    "snowflake", "cafe blue", "white windmill", "mozart", "tree story",
    "hansel", "boba theory", "gong cha", "tiger sugar", "umaido", "jinya",
    "sushi cafe", "pocha", "gogi", "samgyup", "gopchang", "makchang", "kimbap",
    "gimbap", "tteok", "dduk", "bingsu", "sul", "soju", "mandu", "jjigae"
]

def is_korean_dining(item):
    ko_name = str(item.get("ko_name", "")).strip()
    en_name = str(item.get("en_name", "")).strip()
    combined_lower = f"{ko_name.lower()} {en_name.lower()}"

    for ex in EXCLUDE_KEYWORDS:
        if ex in combined_lower:
            return False

    if re.search(r"[가-힣]", ko_name):
        return True

    for allow in KOREAN_ALLOW_KEYWORDS:
        if allow in combined_lower:
            return True

    return False

kept = []
for item in dining:
    if is_korean_dining(item):
        kept.append(item)

with open(DINING_PATH, "w", encoding="utf-8") as f:
    json.dump(kept, f, ensure_ascii=False, indent=2)

with open(SAMPLE_PATH, "r", encoding="utf-8") as f:
    sample = json.load(f)

non_dining = [item for item in sample if item.get("category") != "dining"]
merged = non_dining + kept

with open(SAMPLE_PATH, "w", encoding="utf-8") as f:
    json.dump(merged, f, ensure_ascii=False, indent=2)

print(f"✅ 최종 정제 완료: 한인 식당 {len(kept)}곳 유지 (전체 {len(merged)}건)")
for k in kept:
    print(f" - [{k.get('city')}] {k.get('ko_name')} / {k.get('en_name')}")
