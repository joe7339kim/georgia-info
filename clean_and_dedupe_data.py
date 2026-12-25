import json
import os
import re
import shutil
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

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

# 2. 식당 및 병원 중복 판별용 정규화 함수
def normalize_street(addr):
    s = str(addr).lower()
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

def extract_num(addr):
    m = re.match(r"^\s*(\d+)", str(addr))
    return m.group(1) if m else ""

def normalize_brand(name):
    s = str(name).lower()
    s = re.sub(r"\([^)]*\)", "", s)
    s = re.sub(
        r"\b(korean|restaurant|bbq|bar|grill|house|cafe|bakery|chicken|tofu|clinic|medical|center|dental|duluth|suwanee|buford|johns creek|alpharetta|cumming)\b",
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
    if not str(item.get("id", "")).startswith("ref-"):
        score += 5
    return score

def merge_two_items(primary, secondary):
    p_ko = str(primary.get("ko_name", "")).strip()
    p_en = str(primary.get("en_name", "")).strip()
    s_ko = str(secondary.get("ko_name", "")).strip()
    s_en = str(secondary.get("en_name", "")).strip()

    if (not re.search(r"[가-힣]", p_ko) or p_ko == p_en) and re.search(r"[가-힣]", s_ko):
        primary["ko_name"] = s_ko
    if (re.search(r"[가-힣]", p_en) or not p_en) and s_en and not re.search(r"[가-힣]", s_en):
        primary["en_name"] = s_en
    if not primary.get("address") and secondary.get("address"):
        primary["address"] = secondary["address"]
    if not primary.get("official_url") and secondary.get("official_url"):
        primary["official_url"] = secondary["official_url"]
    if not primary.get("raw_details") and secondary.get("raw_details"):
        primary["raw_details"] = secondary["raw_details"]
    return primary

# [개선] 식당(restaurant)과 병원(hospital) 모두 중복 병합 대상에 포함
target_items = [x for x in cleaned_list if x.get("category") in ("restaurant", "hospital")]
grouped = {}
deduped_count = 0

for r in target_items:
    cat_key = str(r.get("category", "")).strip().lower()
    city_key = str(r.get("city", "")).strip().lower()
    street_key = normalize_street(r.get("address", ""))
    num_key = extract_num(r.get("address", ""))
    brand_en = normalize_brand(r.get("en_name", ""))
    brand_ko = normalize_brand(r.get("ko_name", ""))

    matched_key = None
    for k in grouped.keys():
        k_cat, k_city, k_street, k_num, k_brand_en, k_brand_ko = k
        if cat_key != k_cat or city_key != k_city:
            continue
        if brand_en and k_brand_en and len(brand_en) >= 3 and len(k_brand_en) >= 3:
            if brand_en not in k_brand_en and k_brand_en not in brand_en:
                continue

        # 조건 1: 같은 거리(street_key) + 상호명 유사
        same_street = bool(street_key and street_key == k_street)
        name_similar = bool(
            (brand_en and k_brand_en and len(brand_en) >= 3 and (brand_en == k_brand_en or brand_en in k_brand_en or k_brand_en in brand_en)) or
            (brand_ko and k_brand_ko and len(brand_ko) >= 2 and (brand_ko == k_brand_ko or brand_ko in k_brand_ko or k_brand_ko in brand_ko))
        )

        # 조건 2: 한쪽 주소가 누락되었거나 번지수만 같더라도, 같은 도시 내에서 브랜드명이 정확히 일치하는 경우
        exact_brand_same_num = bool(
            (not num_key or not k_num or num_key == k_num) and
            ((brand_en and k_brand_en and len(brand_en) >= 4 and brand_en == k_brand_en) or
             (brand_ko and k_brand_ko and len(brand_ko) >= 3 and brand_ko == k_brand_ko))
        )

        if (same_street and name_similar) or exact_brand_same_num:
            matched_key = k
            break

    if matched_key:
        grouped[matched_key].append(r)
    else:
        grouped[(cat_key, city_key, street_key, num_key, brand_en, brand_ko)] = [r]

merged_items = []
for group in grouped.values():
    if len(group) == 1:
        merged_items.append(group[0])
    else:
        group.sort(key=item_richness_score, reverse=True)
        best = group[0]
        for dup in group[1:]:
            best = merge_two_items(best, dup)
            deduped_count += 1
            print(
                f"  [중복 병합] '{dup.get('ko_name')}' ({dup.get('id')}) -> '{best.get('ko_name')}' ({best.get('id')})"
            )
        merged_items.append(best)

merged_id_map = {item["id"]: item for item in merged_items}
seen_ids = set()
result_data = []

for item in cleaned_list:
    if item.get("category") not in ("restaurant", "hospital"):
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
print(f"  - 중복 업소 병합: {deduped_count}건")
print(f"  - 최종 데이터 건수: {len(result_data)}건 (기존 {len(data)}건)")
