import csv
import json
import os
import re
from difflib import SequenceMatcher

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REPORT_CSV = os.path.join(BASE_DIR, "raw_data", "address_candidates_report.csv")
REST_JSON = os.path.join(BASE_DIR, "data", "restaurants.json")
CURATED_CSV = os.path.join(BASE_DIR, "raw_data", "curated_matches.csv")

def extract_suite(text):
    m = re.search(r"\b(?:ste|suite|unit|apt|#)\s*([a-z0-9-]+)\b", str(text), re.I)
    return m.group(1).lower() if m else ""

def clean_tokens(text):
    stop = {"inc", "llc", "corp", "restaurant", "cafe", "grill", "bbq", "the", "and", "of", "ga"}
    words = re.findall(r"[a-z0-9]+", str(text).lower())
    return {w for w in words if len(w) >= 2 and w not in stop}

def extract_candidate_name(snippet):
    # GNR 스니펫에서 영문 상호명 부분만 자동 추출해 new_search_keyword 초안 생성
    s = re.sub(r"^.*?Inspections List\s+", "", str(snippet)).strip()
    m = re.match(r"^([A-Za-z0-9\s&'.-]+?)\s+\d{2,5}\s+", s)
    return m.group(1).strip() if m else ""

def main():
    if not os.path.exists(REPORT_CSV):
        print("❌ address_candidates_report.csv 파일이 없습니다.")
        return

    with open(REST_JSON, "r", encoding="utf-8") as f:
        restaurants = json.load(f)

    already_scored_kws = {
        r["search_keyword"].strip().lower()
        for r in restaurants
        if "/" in str(r.get("score_or_grade", "")) and r.get("search_keyword")
    }

    with open(REPORT_CSV, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    grouped = {}
    for row in rows:
        key = (row["ko_name"], row["address"])
        grouped.setdefault(key, []).append(row)

    curated_rows = []
    for (ko_name, addr), candidates in grouped.items():
        target_suite = extract_suite(addr)
        target_tokens = clean_tokens(candidates[0]["en_name"] + " " + candidates[0]["current_keyword"])

        scored_cands = []
        for c in candidates:
            snip = c["health_dept_raw_snippet"]
            snip_low = snip.lower()

            if any(kw in snip_low for kw in already_scored_kws if len(kw) >= 5):
                continue

            score = 0
            reasons = []

            cand_suite = extract_suite(snip)
            if target_suite and cand_suite and target_suite == cand_suite:
                score += 60
                reasons.append(f"호수일치({target_suite})")

            snip_tokens = clean_tokens(snip)
            overlap = target_tokens & snip_tokens
            if overlap:
                score += 30 * len(overlap)
                reasons.append(f"단어일치({','.join(overlap)})")

            sim = SequenceMatcher(None, candidates[0]["en_name"].lower(), snip_low[:80]).ratio()
            score += int(sim * 20)

            scored_cands.append((score, reasons, c))

        if not scored_cands:
            scored_cands = [(0, ["이웃매장제외후_잔여없음"], c) for c in candidates]

        scored_cands.sort(key=lambda x: x[0], reverse=True)
        best_score, best_reasons, best_cand = scored_cands[0]

        if (len(scored_cands) == 1 and best_score >= 20) or best_score >= 50:
            status = "AUTO_READY"
        else:
            status = "REVIEW_NEEDED"

        suggested_kw = extract_candidate_name(best_cand["health_dept_raw_snippet"])

        curated_rows.append({
            "approve": "Y" if status == "AUTO_READY" else "",
            "status": status,
            "confidence_score": best_score,
            "match_reason": " + ".join(best_reasons) if best_reasons else "단순주소후보",
            "total_candidates": len(candidates),
            "county": best_cand["county"],
            "city": best_cand["city"],
            "ko_name": ko_name,
            "en_name": best_cand["en_name"],
            "address": addr,
            "new_search_keyword": suggested_kw,
            "best_snippet": best_cand["health_dept_raw_snippet"],
        })

    fieldnames = [
        "approve", "status", "confidence_score", "match_reason", "total_candidates",
        "county", "city", "ko_name", "en_name", "address", "new_search_keyword", "best_snippet"
    ]
    with open(CURATED_CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(curated_rows)

    auto_cnt = sum(1 for r in curated_rows if r["status"] == "AUTO_READY")
    rev_cnt = sum(1 for r in curated_rows if r["status"] == "REVIEW_NEEDED")
    print(f"✅ 선별 완료: 총 {len(curated_rows)}곳 분석 -> 자동 추천(AUTO_READY): {auto_cnt}곳 / 수동 확인 필요(REVIEW_NEEDED): {rev_cnt}곳")
    print(f"📄 결과 파일: {CURATED_CSV}")

if __name__ == "__main__":
    main()
