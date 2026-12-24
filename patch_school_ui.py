p = r"C:\JOE\georgia-info\src\app\page.tsx"
with open(p, "r", encoding="utf-8") as f:
    lines = f.readlines()

# 1. 잘못 들어간 452번 줄 부근의 블록을 정확한 '학교급 드롭다운'으로 교체
start_idx = None
end_idx = None
for i, line in enumerate(lines):
    if i > 440 and line.strip() == ",":
        start_idx = i
    if start_idx is not None and i > start_idx and "hasActiveFilters &&" in line:
        # hasActiveFilters 위로 닫는 괄호 2개(), ),) 직전까지가 교체 대상
        for j in range(i - 1, start_idx, -1):
            if lines[j].strip() == "),":
                end_idx = j - 1
                break
        break

dropdown_code = """            ,
            showSchoolBar &&
              h(
                "div",
                { className: "relative" },
                h(
                  "button",
                  {
                    onClick: () => setOpenDropdown(openDropdown === "level" ? null : "level"),
                    className: `px-3 py-2.5 rounded-xl border text-xs font-semibold flex items-center gap-1.5 shadow-sm transition ${
                      selectedSchoolLevels.length > 0
                        ? "bg-blue-700 text-white border-blue-700"
                        : "bg-blue-50 text-blue-800 border-blue-200 hover:bg-blue-100"
                    }`,
                  },
                  lang === "ko" ? "학교급" : "Grade Level",
                  selectedSchoolLevels.length > 0 &&
                    h("span", { className: "bg-white text-blue-800 text-[10px] px-1.5 py-0.2 rounded-full font-bold" }, selectedSchoolLevels.length),
                  h("span", { className: "text-[10px]" }, "▼")
                ),
                openDropdown === "level" &&
                  h(
                    "div",
                    { className: "absolute right-0 mt-1.5 w-44 bg-white rounded-xl shadow-lg border border-gray-200 py-1.5 z-50" },
                    h(
                      "button",
                      {
                        onClick: () => setSelectedSchoolLevels([]),
                        className: "w-full px-3.5 py-2 text-left text-xs flex items-center justify-between hover:bg-gray-50 border-b border-gray-100",
                      },
                      h("span", { className: selectedSchoolLevels.length === 0 ? "font-bold text-blue-800" : "text-gray-600" }, lang === "ko" ? "전체 학교급" : "All Levels"),
                      h("span", { className: selectedSchoolLevels.length === 0 ? "text-blue-600 font-bold" : "text-gray-300" }, selectedSchoolLevels.length === 0 ? "✓" : "○")
                    ),
                    schoolLevels.map((lv) => {
                      const checked = selectedSchoolLevels.includes(lv.id);
                      return h(
                        "button",
                        {
                          key: lv.id,
                          onClick: () => toggleSchoolLevel(lv.id),
                          className: "w-full px-3.5 py-2 text-left text-xs flex items-center justify-between hover:bg-gray-50",
                        },
                        h("span", { className: checked ? "font-bold text-blue-800" : "text-gray-700" }, lang === "ko" ? lv.ko : lv.en),
                        h("span", { className: checked ? "text-blue-600 font-bold" : "text-gray-300" }, checked ? "✓" : "○")
                      );
                    })
                  )
              )
"""

if start_idx is not None and end_idx is not None:
    lines[start_idx:end_idx] = [dropdown_code]

content = "".join(lines)

# 2. 하단 hasActiveFilters 영역에 학교급 선택 칩 및 전체 해제 초기화 추가
target_clear = """            h(
              "button",
              {
                onClick: () => {
                  setSelectedCategories([]);
                  setSelectedCities([]);
                  setSelectedSpecialties([]);
                },
                className: "text-[11px] text-gray-500 underline ml-1 hover:text-gray-800",
              },
              lang === "ko" ? "전체 해제" : "Clear all"
            )"""

replacement_clear = """            showSchoolBar &&
              selectedSchoolLevels.map((lvId) => {
                const found = schoolLevels.find((l) => l.id === lvId);
                return h(
                  "button",
                  {
                    key: lvId,
                    onClick: () => toggleSchoolLevel(lvId),
                    className: "inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-blue-700 text-white text-[11px] font-medium hover:bg-blue-800",
                  },
                  found ? (lang === "ko" ? found.ko : found.en) : lvId,
                  h("span", { className: "text-blue-200 ml-0.5" }, "×")
                );
              }),
            h(
              "button",
              {
                onClick: () => {
                  setSelectedCategories([]);
                  setSelectedCities([]);
                  setSelectedSpecialties([]);
                  setSelectedSchoolLevels(["high"]);
                },
                className: "text-[11px] text-gray-500 underline ml-1 hover:text-gray-800",
              },
              lang === "ko" ? "전체 해제" : "Clear all"
            )"""

assert target_clear in content, "하단 전체 해제 영역을 찾지 못했습니다."
content = content.replace(target_clear, replacement_clear, 1)

with open(p, "w", encoding="utf-8") as f:
    f.write(content)

print("✅ src/app/page.tsx 학교급 드롭다운 및 선택 칩 교정 완료!")
