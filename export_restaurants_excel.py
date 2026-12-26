import json
import os
import re
from collections import Counter
from datetime import datetime

try:
    import openpyxl
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
except ImportError:
    print("❌ openpyxl 패키지가 필요합니다. 터미널에서 먼저 실행하세요: pip install openpyxl")
    raise SystemExit(1)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REST_JSON = os.path.join(BASE_DIR, "data", "restaurants.json")
OUT_XLSX = os.path.join(BASE_DIR, "raw_data", f"georgia_restaurants_{datetime.now().strftime('%Y%m%d')}.xlsx")


def extract_specialty(item):
    # ai_summary.one_line ("둘루스(Gwinnett) 소재 한인 업소 · 뷔페 · 그릴") 에서 업종 추출
    one_line = item.get("ai_summary", {}).get("one_line", "")
    if "·" in one_line:
        return one_line.split("·", 1)[1].strip()
    return ""


def parse_score_status(item):
    sc = str(item.get("score_or_grade", "")).strip()
    if re.search(r"\b\d{2,3}\b", sc):
        if "/ A" in sc:
            return "점수 확보 (A등급)", sc
        elif "/ B" in sc:
            return "점수 확보 (B등급)", sc
        else:
            return "점수 확보 (C/U등급)", sc
    return "미확보 (관할 조회)", sc


def main():
    with open(REST_JSON, "r", encoding="utf-8") as f:
        restaurants = json.load(f)

    wb = openpyxl.Workbook()

    # =========================================================
    # 시트 1: 전체 식당 명부 (401곳)
    # =========================================================
    ws = wb.active
    ws.title = "전체_식당목록"

    headers = [
        "No", "ID", "한글 상호명", "영문 상호명", "보건국 검색키워드",
        "카운티", "도시(영문)", "도시(한글)", "업종 분류",
        "점수 상태", "위생점수/등급", "최근 검사일", "전화번호", "도로명 주소"
    ]

    # 스타일 정의
    header_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
    header_font = Font(name="맑은 고딕", size=10, bold=True, color="FFFFFF")
    body_font = Font(name="맑은 고딕", size=10, color="111827")
    bold_font = Font(name="맑은 고딕", size=10, bold=True, color="111827")

    fill_grade_a = PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid")   # 연한 초록
    fill_grade_b = PatternFill(start_color="FEF9C3", end_color="FEF9C3", fill_type="solid")   # 연한 노랑
    fill_grade_u = PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid")   # 연한 빨강
    fill_unscored = PatternFill(start_color="F3F4F6", end_color="F3F4F6", fill_type="solid")  # 연한 회색

    thin_side = Side(style="thin", color="D1D5DB")
    cell_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

    # 헤더 작성
    ws.append(headers)
    ws.row_dimensions[1].height = 28
    for col_idx in range(1, len(headers) + 1):
        c = ws.cell(row=1, column=col_idx)
        c.fill = header_fill
        c.font = header_font
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = cell_border

    # 본문 데이터 작성
    status_counter = Counter()
    county_counter = Counter()
    city_counter = Counter()

    for idx, item in enumerate(restaurants, 1):
        status_label, score_val = parse_score_status(item)
        specialty = extract_specialty(item)
        county = item.get("county", "")
        city_en = item.get("city", "")
        city_ko = item.get("city_ko", "")

        status_counter[status_label] += 1
        county_counter[county] += 1
        city_counter[f"{city_ko} ({city_en})"] += 1

        row_values = [
            idx,
            item.get("id", ""),
            item.get("ko_name", ""),
            item.get("en_name", ""),
            item.get("search_keyword", ""),
            county,
            city_en,
            city_ko,
            specialty,
            status_label,
            score_val,
            item.get("updated_date", ""),
            item.get("phone", ""),
            item.get("address", ""),
        ]
        ws.append(row_values)
        row_num = idx + 1
        ws.row_dimensions[row_num].height = 22

        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=row_num, column=col_idx)
            cell.font = bold_font if col_idx in (3, 11) else body_font
            cell.border = cell_border
            if col_idx in (1, 6, 7, 8, 10, 11, 12, 13):
                cell.alignment = Alignment(horizontal="center", vertical="center")
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center")

            # 등급별 배경색 강조 (점수 상태 & 위생점수 셀)
            if col_idx in (10, 11):
                if "A등급" in status_label:
                    cell.fill = fill_grade_a
                elif "B등급" in status_label:
                    cell.fill = fill_grade_b
                elif "C/U등급" in status_label:
                    cell.fill = fill_grade_u
                else:
                    cell.fill = fill_unscored

    # 틀 고정 & 자동 필터
    ws.freeze_panes = "D2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{len(restaurants) + 1}"

    # 보기 좋은 열 너비 고정 세팅
    col_widths = [6, 24, 28, 28, 22, 12, 16, 12, 20, 18, 16, 13, 16, 46]
    for i, w in enumerate(col_widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    # =========================================================
    # 시트 2: 요약 통계 (카운티별 · 도시별 · 점수 확보 현황)
    # =========================================================
    ws_sum = wb.create_sheet(title="요약_통계")
    ws_sum.append(["구분", "항목", "업소 수", "비율(%)"])
    ws_sum.row_dimensions[1].height = 26
    for col_idx in range(1, 5):
        c = ws_sum.cell(row=1, column=col_idx)
        c.fill = header_fill
        c.font = header_font
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = cell_border

    total = len(restaurants)
    summary_rows = [("전체 합계", "등록 식당 총계", total, "100.0%")]
    for st, cnt in status_counter.most_common():
        summary_rows.append(("위생점수 현황", st, cnt, f"{cnt / total * 100:.1f}%"))
    for ct, cnt in county_counter.most_common():
        summary_rows.append(("카운티별 분포", ct, cnt, f"{cnt / total * 100:.1f}%"))
    for ci, cnt in city_counter.most_common(15):
        summary_rows.append(("상위 15개 도시", ci, cnt, f"{cnt / total * 100:.1f}%"))

    for r_idx, r_data in enumerate(summary_rows, 2):
        ws_sum.append(list(r_data))
        ws_sum.row_dimensions[r_idx].height = 21
        for c_idx in range(1, 5):
            c = ws_sum.cell(row=r_idx, column=c_idx)
            c.font = bold_font if r_idx == 2 else body_font
            c.border = cell_border
            c.alignment = Alignment(horizontal="center" if c_idx != 2 else "left", vertical="center")

    for i, w in enumerate([18, 28, 12, 12], 1):
        ws_sum.column_dimensions[get_column_letter(i)].width = w

    wb.save(OUT_XLSX)
    print(f"✅ 엑셀 리포트 생성 완료: {OUT_XLSX}")
    print(f"   • 시트 1 [전체_식당목록]: {total}건 (A/B/U 등급 색상 구분 + 필터 + 틀 고정 적용)")
    print(f"   • 시트 2 [요약_통계]: 위생점수 확보율 및 카운티·도시별 집계")


if __name__ == "__main__":
    main()
