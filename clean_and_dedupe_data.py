import json
import os
import re
import shutil
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# 루트 또는 data/ 폴더 내의 sample_data.json 자동 탐색
CANDIDATE_PATHS = [
    os.path.join(BASE_DIR, "data", "sample_data.json"),
    os.path.join(BASE_DIR, "sample_data.json"),
]
SAMPLE_PATH = next((p for p in CANDIDATE_PATHS if os.path.exists(p)), None)

if not SAMPLE_PATH:
    raise FileNotFoundError("sample_data.json 파일을 찾을 수 없습니다.")

BACKUP_DIR = os.path.join(BASE_DIR, "backup")
os.makedirs(BACKUP_DIR, exist_ok=True)
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
backup_path = os.path.join(BACKUP_DIR, f"sample_data_{timestamp}.json")
shutil.copy2(SAMPLE_PATH, backup_path)
print(f"대상 파일: {SAMPLE_PATH}")
print(f"백업 완료: {backup_path}")

with open(SAMPLE_PATH, "r", encoding="utf-8") as f:
    data = json.load(f)

print(f"정제 전 전체 데이터: {len(data)}건")

# 1. 파싱 오류(상호명 자리에 주소/홍보문구/단순 주코드가 들어간 항목) 필터링
INVALID_NAMES = {
    "ga", "atlanta", "duluth", "suwanee", "buford", "norcross", "doraville",
    "100세 시대를 함께 열어갑니다", "healing one at a time",
    "다정하고 친숙한 환경으로 아이들을 편안하게~",
}
ADDRESS_AS_NAME_RE = re.compile(
    r"^\d+\s+[A-Za-z0-9\s\.,#-]+(?:AL|GA|NC|SC|TN|FL|VA|TX|CA|NY)\s+\d{5}$", re.I
)

def is_noisy_item(item):
    ko = str(item.get("ko_name", "")).strip()
    en = str(item.get("en_name", "")).strip()
    if ko.lower() in INVALID_NAMES or en.lower() in INVALID_NAMES:
        return True
    if ADDRESS_AS_NAME_RE.match(ko) or ADDRESS_AS_NAME_RE.match(en):
        return True
    return False

cleaned_list = []
removed_noise = 0
for item in data:
    if is_noisy_item(item):
        removed_noise += 1
        print(f"  [노이즈 제거] [{item.get('id')}] {item.get('ko_name')}")
        continue
    cleaned_list.append(item)

# 2. 식당 중복 판별용 정규화 함수
def normalize_street(addr):
    s = str(addr).lower()
    # 쉼표, Suite/Unit 호수, 그리고 도시명/주/우편번호를 모두 잘라내어 순수 번지+도로명만 추출
    s = re.split(
        r",|\bsuite\b|\bste\b|\bunit\b|\bbldg\b|\bbuilding\b|#|\b(duluth|suwanee|johns creek|alpharetta|buford|cumming|norcross|doraville|chamblee|atlanta|lawrenceville|lilburn|snellville|tucker|decatur|sandy springs|roswell)\b",
        s,
    )[0]
    s = s.replace("-", " ")
    s = re.sub(
        r"\b(road|rd|boulevard|blvd|highway|hwy|drive|dr|street|st|avenue|ave|parkway|pkwy|lane|ln|nw|ne|sw|se|north|south|east|west)\b",
        "",
        s,
    )
    return re.sub(r"[^a-z0-9]", "", s)

def normalize_brand(name):
    s = str(name).lower()
    s = re.sub(r"\([^)]*\)", "", s)
    s = re.sub(
        r"\b(korean|restaurant|bbq|bar|grill|house|cafe|bakery|chicken|tofu|duluth|suwanee|buford|johns creek|alpharetta|cumming)\b",
        "",
        s,
    )
    return re.sub(r"[^a-z0-9가-힣]", "", s)

def item_richness_score(item):
    score = 0
    s_grade = str(item.get("score_or_grade", ""))
    if re.search(r"\d{2,3}", s_grade):
        score += 100
    if item.get("raw_details"):
        score += 50
    ko = str(item.get("ko_name", "")).strip()
    en = str(item.get("en_name", "")).strip()
    if ko and ko != en and re.search(r"[가-힣]", ko):
        score += 30
    if item.get("official_url"):
        score += 10
    return score

def merge_two_restaurants(primary, secondary):
    p_ko = str(primary.get("ko_name", "")).strip()
    p_en = str(primary.get("en_name", "")).strip()
    s_ko = str(secondary.get("ko_name", "")).strip()
    if (not re.search(r"[가-힣]", p_ko) or p_ko == p_en) and re.search(r"[가-힣]", s_ko):
        primary["ko_name"] = s_ko
    if not primary.get("official_url") and secondary.get("official_url"):
        primary["official_url"] = secondary["official_url"]
    if not primary.get("raw_details") and secondary.get("raw_details"):
        primary["raw_details"] = secondary["raw_details"]
    return primary

restaurants = [x for x in cleaned_list if x.get("category") == "restaurant"]
grouped = {}
deduped_count = 0

for r in restaurants:
    city_key = str(r.get("city", "")).strip().lower()
    street_key = normalize_street(r.get("address", ""))
    brand_en = normalize_brand(r.get("en_name", ""))
    brand_ko = normalize_brand(r.get("ko_name", ""))

    matched_key = None
    for k in grouped.keys():
        k_city, k_street, k_brand_en, k_brand_ko = k
        if city_key != k_city or street_key != k_street:
            continue
        if (
            brand_en
            and k_brand_en
            and (brand_en == k_brand_en or brand_en in k_brand_en or k_brand_en in brand_en)
        ) or (brand_ko and k_brand_ko and len(brand_ko) >= 2 and brand_ko == k_brand_ko):
            matched_key = k
            break

    if matched_key:
        grouped[matched_key].append(r)
    else:
        grouped[(city_key, street_key, brand_en, brand_ko)] = [r]

merged_restaurants = []
for group in grouped.values():
    if len(group) == 1:
        merged_restaurants.append(group[0])
    else:
        group.sort(key=item_richness_score, reverse=True)
        best = group[0]
        for dup in group[1:]:
            best = merge_two_restaurants(best, dup)
            deduped_count += 1
            print(
                f"  [중복 병합] '{dup.get('en_name')}' ({dup.get('id')}) -> '{best.get('en_name')}' ({best.get('id')})"
            )
        merged_restaurants.append(best)

merged_id_map = {item["id"]: item for item in merged_restaurants}
seen_ids = set()
result_data = []

for item in cleaned_list:
    if item.get("category") != "restaurant":
        result_data.append(item)
    else:
        iid = item["id"]
        if iid in merged_id_map and iid not in seen_ids:
            result_data.append(merged_id_map[iid])
            seen_ids.add(iid)

with open(SAMPLE_PATH, "w", encoding="utf-8") as f:
    json.dump(result_data, f, ensure_ascii=False, indent=2)

print("\n데이터 정제 완료!")
print(f"  - 파싱 노이즈 제거: {removed_noise}건")
print(f"  - 중복 식당 병합: {deduped_count}건")
print(f"  - 최종 데이터 건수: {len(result_data)}건 (기존 {len(data)}건)")
