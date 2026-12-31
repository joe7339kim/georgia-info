import re
import subprocess
import sys
from fetch_detailed_inspections import GNR_ITEM_TITLES_KO
from sync_all_restaurants import load_inspection_history, save_inspection_history

def clean_comment_ko(text):
    s = str(text or "").strip()
    if not s:
        return s

    # 1. (PF), (Pf), (P), (피) 태그 제거
    s = re.sub(r"\s*\((?:PF|Pf|P|C|피)\)\s*\.?", " ", s)

    # 2. 문장 끝 행정 꼬리표 및 잘린 오역('코레', '새로운 위반', 'COS') 제거
    s = re.sub(r"(?:\s*COS\b[\s:-]*|\s*새로운\s*위반\.?|\s*반복\s*위반\.?|\s*코레\b\.?)+", " ", s)

    # 3. 중복된 '시정 조치: ... \n• 현장 시정 조치: ...' 정리
    lines = [ln.strip() for ln in s.splitlines() if ln.strip()]
    if len(lines) >= 2 and lines[-1].startswith("• 현장 시정 조치:"):
        ca_body = lines[-1].replace("• 현장 시정 조치:", "").strip()
        prev_joined = "\n".join(lines[:-1])
        prev_joined = re.sub(r"시정\s*조치\s*:\s*.*$", "", prev_joined).strip()
        s = f"{prev_joined}\n• 현장 시정 조치: {ca_body}" if prev_joined else f"• 현장 시정 조치: {ca_body}"
    else:
        s = "\n".join(lines)

    # 4. 다중 공백 및 마침표 정리
    s = re.sub(r"[ \t]{2,}", " ", s)
    s = re.sub(r"\s+\.", ".", s).strip()
    return s

def main():
    history = load_inspection_history()
    fixed_count = 0

    for rest_id, entries in history.items():
        if not isinstance(entries, list):
            continue
        for entry in entries:
            for v in entry.get("violations") or []:
                if not isinstance(v, dict):
                    continue
                # 미매핑된 '위생 점검 항목 (5-2)' 제목 보정
                t_ko = str(v.get("title_ko") or "")
                m_item = re.search(r"위생\s*점검\s*항목\s*\(([0-9A-Z-]+)\)", t_ko)
                if m_item and m_item.group(1) in GNR_ITEM_TITLES_KO:
                    new_t = GNR_ITEM_TITLES_KO[m_item.group(1)]
                    if "[반복 위반]" in t_ko:
                        new_t += " [반복 위반]"
                    v["title_ko"] = new_t
                    fixed_count += 1

                # 본문 노이즈 클리닝
                old_c = str(v.get("comment_ko") or "")
                new_c = clean_comment_ko(old_c)
                if new_c != old_c:
                    v["comment_ko"] = new_c
                    fixed_count += 1

    save_inspection_history(history)
    print(f"✅ inspection_history.json 총 {fixed_count}개 항목 텍스트 정제 완료!")

    subprocess.run([sys.executable, "sync_all_restaurants.py", "--sync-only"], check=True)

if __name__ == "__main__":
    main()
