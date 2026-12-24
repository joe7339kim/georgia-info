import json, os, re, shutil

BASE_DIR = r"C:\JOE\georgia-info"
DINING_PATH = os.path.join(BASE_DIR, "data", "dining.json")
SAMPLE_PATH = os.path.join(BASE_DIR, "sample_data.json")

# 1) 백업 파일에서 원본 즉시 복구
if os.path.exists(DINING_PATH + ".bak"):
    shutil.copy2(DINING_PATH + ".bak", DINING_PATH)
if os.path.exists(SAMPLE_PATH + ".bak"):
    shutil.copy2(SAMPLE_PATH + ".bak", SAMPLE_PATH)

with open(DINING_PATH, "r", encoding="utf-8") as f:
    dining = json.load(f)

if dining:
    print("📌 확인된 데이터 키 구조:", list(dining[0].keys()))

EXCLUDE_KEYWORDS = [
    "mediterranean", "mexican", "chipotle", "taco", "burrito", "pizza", "domino",
    "mcdonald", "burger king", "wendy", "subway", "panda express", "chick-fil-a",
    "popeyes", "kfc", "waffle house", "ihop", "denny", "applebee", "chili's",
    "olive garden", "red lobster", "outback", "longhorn", "panera", "starbucks",
    "dunkin", "zaxby", "bojangles", "arbys", "arby's", "sonic", "dairy queen",
    "thai", "vietnamese", "pho", "indian", "curry", "italian", "greek", "cantina",
    "hibachi", "shogun", "benihana", "kura", "sarku", "teriyaki madness"
]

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

def get_title_text(item):
    # 상호명에 해당하는 값만 추출 (summary/설명 제외)
    for k in ["title", "title_ko", "title_en", "name", "name_ko", "name_en", "facility_name"]:
        if k in item and item[k]:
            return str(item[k])
    return ""

def is_korean_dining(item):
    # 상호명 관련 필드만 합쳐서 검사
    title_vals = [str(item.get(k, "")) for k in ["title", "title_ko", "title_en", "name", "name_ko", "name_en", "facility_name"]]
    combined = " ".join(title_vals)
    combined_lower = combined.lower()

    for ex in EXCLUDE_KEYWORDS:
        if ex in combined_lower:
            return False

    # 상호명 필드에 한글이 포함된 경우 유지
    if re.search(r"[가-힣]", combined):
        return True

    for allow in KOREAN_ALLOW_KEYWORDS:
        if allow in combined_lower:
            return True

    return False

kept = []
removed = []

for item in dining:
    if is_korean_dining(item):
        kept.append(item)
    else:
        removed.append(f"{get_title_text(item)} ({item.get('city')})")

with open(DINING_PATH, "w", encoding="utf-8") as f:
    json.dump(kept, f, ensure_ascii=False, indent=2)

with open(SAMPLE_PATH, "r", encoding="utf-8") as f:
    sample = json.load(f)

non_dining = [item for item in sample if item.get("category") != "dining"]
merged = non_dining + kept

with open(SAMPLE_PATH, "w", encoding="utf-8") as f:
    json.dump(merged, f, ensure_ascii=False, indent=2)

print(f"✅ 복구 및 정제 완료: {len(dining)}곳 -> 한인 식당 {len(kept)}곳 유지 ({len(removed)}곳 제외됨)")
print("--- 제외된 식당 샘플 ---")
for r in removed[:15]:
    print(" -", r)
