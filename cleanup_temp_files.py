import glob
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# 1. 삭제할 임시 백업 및 비교 파일 패턴
TEMP_PATTERNS = [
    os.path.join(BASE_DIR, "raw_data", "*.bak_*"),
    os.path.join(BASE_DIR, "data", "*.bak_*"),
    os.path.join(BASE_DIR, "data", "live_restaurants.json"),
    os.path.join(BASE_DIR, "raw_data", "live_master_restaurants.csv"),
    os.path.join(BASE_DIR, "raw_data", "new_candidates_osm.csv"),
    os.path.join(BASE_DIR, "raw_data", "osm_ready_to_merge.csv"),
    os.path.join(BASE_DIR, "raw_data", "new_candidates_kr_dir.csv"),
    os.path.join(BASE_DIR, "raw_data", "address_candidates_report.csv"),
    os.path.join(BASE_DIR, "raw_data", "curated_matches.csv"),
]

# 2. 오늘 사용한 1회용 실행 스크립트 (핵심 파이프라인 제외)
ONE_OFF_SCRIPTS = [
    "debug_ga_page.py",
    "crawl_12_fixed.py",
    "fix_counties.py",
    "fix_address_geo.py",
    "apply_gnr_recovered.py",
    "cleanup_5_gwinnett.py",
    "remove_non_korean.py",
    "fix_schools_dups.py",
    "enrich_schools_nces.py",
    "finish_3_schools.py",
    "curate_osm_candidates.py",
    "merge_30_osm_restaurants.py",
    "merge_44_kr_dir.py",
    "fix_2_verified.py",
    "dedup_check_397.py",
    "remove_14_dups.py",
    "restore_and_fix_382.py",
    "restore_scores_145.py",
    "restore_all_143.py",
    "restore_exact_143.py",
    "sync_from_live_143.py",
    "sync_compare_live.py",
]

def main():
    deleted = 0

    for pattern in TEMP_PATTERNS:
        for path in glob.glob(pattern):
            if os.path.isfile(path):
                os.remove(path)
                deleted += 1
                print(f"🗑️ 임시 데이터 삭제: {os.path.relpath(path, BASE_DIR)}")

    for script in ONE_OFF_SCRIPTS:
        path = os.path.join(BASE_DIR, script)
        if os.path.isfile(path):
            os.remove(path)
            deleted += 1
            print(f"🗑️ 1회용 스크립트 삭제: {script}")

    # 자기 자신(cleanup_temp_files.py)도 정리 완료 후 자동 삭제
    self_path = os.path.abspath(__file__)
    if os.path.isfile(self_path):
        os.remove(self_path)
        deleted += 1
        print("🗑️ cleanup_temp_files.py 자동 정리 완료")

    print(f"\n✨ 총 {deleted}개의 임시 파일 정리 완료! (핵심 데이터 및 재사용 파이프라인 100% 보존됨)")

if __name__ == "__main__":
    main()
