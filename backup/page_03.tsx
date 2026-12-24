"use client";

import React, { useState, useMemo, useEffect, useRef } from "react";
import rawData from "../../sample_data.json";

const h = React.createElement;

export default function Home() {
  const [lang, setLang] = useState("ko");
  const [selectedCategories, setSelectedCategories] = useState([]);
  const [selectedCities, setSelectedCities] = useState([]);
  const [openDropdown, setOpenDropdown] = useState(null);
  const [sortBy, setSortBy] = useState("recent");
  const [searchQuery, setSearchQuery] = useState("");
  const [visibleCount, setVisibleCount] = useState(10);
  const [showTopBtn, setShowTopBtn] = useState(false);
  const [selectedItem, setSelectedItem] = useState(null);
  const filterBarRef = useRef(null);

  useEffect(() => {
    const handleScroll = () => setShowTopBtn(window.scrollY > 300);
    const handleClickOutside = (e) => {
      if (filterBarRef.current && !filterBarRef.current.contains(e.target)) {
        setOpenDropdown(null);
      }
    };
    window.addEventListener("scroll", handleScroll);
    document.addEventListener("mousedown", handleClickOutside);
    return () => {
      window.removeEventListener("scroll", handleScroll);
      document.removeEventListener("mousedown", handleClickOutside);
    };
  }, []);

  useEffect(() => {
    setVisibleCount(10);
  }, [selectedCategories, selectedCities, searchQuery, sortBy]);

  const toggleCategory = (id) => {
    setSelectedCategories((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const toggleCity = (id) => {
    setSelectedCities((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const filteredItems = useMemo(() => {
    const list = rawData.filter((item) => {
      const matchCat =
        selectedCategories.length === 0 || selectedCategories.includes(item.category);
      const matchCity =
        selectedCities.length === 0 || selectedCities.includes(item.city);
      const q = searchQuery.toLowerCase().trim();
      const matchSearch =
        !q ||
        item.ko_name.toLowerCase().includes(q) ||
        item.en_name.toLowerCase().includes(q) ||
        item.city_ko.toLowerCase().includes(q) ||
        item.city.toLowerCase().includes(q) ||
        (item.school_metrics && item.school_metrics.cluster.toLowerCase().includes(q));
      return matchCat && matchCity && matchSearch;
    });

    return [...list].sort((a, b) => {
      if (sortBy === "recent") return b.updated_date.localeCompare(a.updated_date);
      const nameA = lang === "ko" ? a.ko_name : a.en_name;
      const nameB = lang === "ko" ? b.ko_name : b.en_name;
      return nameA.localeCompare(nameB);
    });
  }, [selectedCategories, selectedCities, searchQuery, sortBy, lang]);
  const visibleItems = filteredItems.slice(0, visibleCount);

  const getBadgeStyle = (color) => {
    if (color === "green") return "bg-emerald-50 text-emerald-700 border-emerald-200";
    if (color === "yellow") return "bg-amber-50 text-amber-700 border-amber-200";
    if (color === "blue") return "bg-blue-50 text-blue-700 border-blue-200";
    if (color === "purple") return "bg-purple-50 text-purple-700 border-purple-200";
    return "bg-gray-100 text-gray-700 border-gray-200";
  };

  const getCategoryLabel = (cat, defaultKo) => {
    if (lang === "ko") return defaultKo;
    if (cat === "restaurant") return "Dining Health";
    if (cat === "school") return "Schools";
    if (cat === "hospital") return "Hospitals";
    return cat;
  };

  const categories = [
    { id: "restaurant", ko: "식당 위생", en: "Dining" },
    { id: "school", ko: "학교·학군", en: "Schools" },
    { id: "hospital", ko: "병원·의료", en: "Hospitals" },
  ];

  const cities = [
    { id: "Duluth", ko: "둘루스", en: "Duluth" },
    { id: "Johns Creek", ko: "존스크릭", en: "Johns Creek" },
    { id: "Suwanee", ko: "스와니", en: "Suwanee" },
    { id: "Sugar Hill", ko: "슈가힐", en: "Sugar Hill" },
    { id: "Buford", ko: "뷰포드", en: "Buford" },
    { id: "Braselton", ko: "브래즐턴", en: "Braselton" },
    { id: "Cumming", ko: "커밍", en: "Cumming" },
    { id: "Alpharetta", ko: "알파레타", en: "Alpharetta" },
  ];

  const hasActiveFilters = selectedCategories.length > 0 || selectedCities.length > 0;

  return h(
    "div",
    { className: "min-h-screen bg-[#F9F8F4] text-gray-900 pb-20" },
    h(
      "header",
      { className: "max-w-3xl mx-auto pt-6 px-4" },
      h(
        "div",
        { className: "flex justify-end mb-4" },
        h(
          "div",
          { className: "inline-flex rounded-full bg-white p-1 shadow-sm border border-gray-200" },
          h(
            "button",
            {
              onClick: () => setLang("ko"),
              className: `px-3 py-1 rounded-full text-xs font-semibold transition ${
                lang === "ko" ? "bg-gray-900 text-white" : "text-gray-600"
              }`,
            },
            "한국어"
          ),
          h(
            "button",
            {
              onClick: () => setLang("en"),
              className: `px-3 py-1 rounded-full text-xs font-semibold transition ${
                lang === "en" ? "bg-gray-900 text-white" : "text-gray-600"
              }`,
            },
            "English"
          )
        )
      ),
      h(
        "div",
        { className: "text-center mb-4" },
        h("p", { className: "text-xs font-bold tracking-widest text-emerald-700 mb-1" }, "GWINNETT · FULTON · FORSYTH"),
        h(
          "h1",
          { className: "text-2xl sm:text-3xl font-extrabold text-gray-900" },
          lang === "ko" ? "조지아 한인 생활정보" : "Georgia Local Info Guide"
        ),
        h(
          "p",
          { className: "text-sm text-gray-500 mt-1" },
          lang === "ko"
            ? "식당 위생, 학교·학군, 병원·의료를 한 화면에서 찾아보세요."
            : "Search restaurant inspections, schools, and hospitals in one place."
        )
      )
    ),
    h(
      "div",
      {
        ref: filterBarRef,
        className: "sticky top-0 z-30 bg-[#F9F8F4]/95 backdrop-blur-sm border-b border-gray-200/70 py-3 mb-4",
      },
      h(
        "div",
        { className: "max-w-3xl mx-auto px-4" },
        h(
          "div",
          { className: "flex items-center gap-2" },
          h("input", {
            type: "text",
            value: searchQuery,
            onChange: (e) => setSearchQuery(e.target.value),
            placeholder: lang === "ko" ? "상호, 학교, 도시 검색..." : "Search name, school, city...",
            className:
              "flex-1 min-w-0 px-3.5 py-2.5 rounded-xl bg-white border border-gray-200 shadow-sm text-sm focus:outline-none focus:ring-2 focus:ring-emerald-600",
          }),
          h(
            "div",
            { className: "relative shrink-0" },
            h(
              "button",
              {
                onClick: () => setOpenDropdown(openDropdown === "cat" ? null : "cat"),
                className: `px-3 py-2.5 rounded-xl border text-xs font-semibold flex items-center gap-1.5 shadow-sm transition ${
                  selectedCategories.length > 0
                    ? "bg-gray-900 text-white border-gray-900"
                    : "bg-white text-gray-700 border-gray-200 hover:bg-gray-50"
                }`,
              },
              lang === "ko" ? "카테고리" : "Topics",
              selectedCategories.length > 0 &&
                h("span", { className: "bg-emerald-500 text-white text-[10px] px-1.5 py-0.2 rounded-full" }, selectedCategories.length),
              h("span", { className: "text-[10px]" }, "▼")
            ),
            openDropdown === "cat" &&
              h(
                "div",
                {
                  className:
                    "absolute right-0 mt-1.5 w-44 bg-white rounded-xl shadow-lg border border-gray-200 py-1.5 z-50",
                },
                h(
                  "button",
                  {
                    onClick: () => setSelectedCategories([]),
                    className:
                      "w-full px-3.5 py-2 text-left text-xs flex items-center justify-between hover:bg-gray-50 border-b border-gray-100",
                  },
                  h(
                    "span",
                    { className: selectedCategories.length === 0 ? "font-bold text-gray-900" : "text-gray-600" },
                    lang === "ko" ? "전체" : "All Topics"
                  ),
                  h(
                    "span",
                    { className: selectedCategories.length === 0 ? "text-emerald-600 font-bold" : "text-gray-300" },
                    selectedCategories.length === 0 ? "✓" : "○"
                  )
                ),
                categories.map((cat) => {
                  const checked = selectedCategories.includes(cat.id);
                  return h(
                    "button",
                    {
                      key: cat.id,
                      onClick: () => toggleCategory(cat.id),
                      className:
                        "w-full px-3.5 py-2 text-left text-xs flex items-center justify-between hover:bg-gray-50",
                    },
                    h("span", { className: checked ? "font-bold text-gray-900" : "text-gray-700" }, lang === "ko" ? cat.ko : cat.en),
                    h("span", { className: checked ? "text-emerald-600 font-bold" : "text-gray-300" }, checked ? "✓" : "○")
                  );
                })
              )
          ),
          h(
            "div",
            { className: "relative shrink-0" },
            h(
              "button",
              {
                onClick: () => setOpenDropdown(openDropdown === "city" ? null : "city"),
                className: `px-3 py-2.5 rounded-xl border text-xs font-semibold flex items-center gap-1.5 shadow-sm transition ${
                  selectedCities.length > 0
                    ? "bg-emerald-700 text-white border-emerald-700"
                    : "bg-white text-gray-700 border-gray-200 hover:bg-gray-50"
                }`,
              },
              lang === "ko" ? "도시·지역" : "Cities",
              selectedCities.length > 0 &&
                h("span", { className: "bg-white text-emerald-800 text-[10px] px-1.5 py-0.2 rounded-full font-bold" }, selectedCities.length),
              h("span", { className: "text-[10px]" }, "▼")
            ),
            openDropdown === "city" &&
              h(
                "div",
                {
                  className:
                    "absolute right-0 mt-1.5 w-44 max-h-64 overflow-y-auto bg-white rounded-xl shadow-lg border border-gray-200 py-1.5 z-50",
                },
                h(
                  "button",
                  {
                    onClick: () => setSelectedCities([]),
                    className:
                      "w-full px-3.5 py-2 text-left text-xs flex items-center justify-between hover:bg-gray-50 border-b border-gray-100",
                  },
                  h(
                    "span",
                    { className: selectedCities.length === 0 ? "font-bold text-emerald-800" : "text-gray-600" },
                    lang === "ko" ? "전체 지역" : "All Areas"
                  ),
                  h(
                    "span",
                    { className: selectedCities.length === 0 ? "text-emerald-600 font-bold" : "text-gray-300" },
                    selectedCities.length === 0 ? "✓" : "○"
                  )
                ),
                cities.map((city) => {
                  const checked = selectedCities.includes(city.id);
                  return h(
                    "button",
                    {
                      key: city.id,
                      onClick: () => toggleCity(city.id),
                      className:
                        "w-full px-3.5 py-2 text-left text-xs flex items-center justify-between hover:bg-gray-50",
                    },
                    h("span", { className: checked ? "font-bold text-emerald-800" : "text-gray-700" }, lang === "ko" ? city.ko : city.en),
                    h("span", { className: checked ? "text-emerald-600 font-bold" : "text-gray-300" }, checked ? "✓" : "○")
                  );
                })
              )
          )
        ),
        hasActiveFilters &&
          h(
            "div",
            { className: "flex flex-wrap items-center gap-1.5 mt-2.5" },
            selectedCategories.map((catId) => {
              const found = categories.find((c) => c.id === catId);
              return h(
                "button",
                {
                  key: catId,
                  onClick: () => toggleCategory(catId),
                  className:
                    "inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-gray-900 text-white text-[11px] font-medium hover:bg-gray-700",
                },
                found ? (lang === "ko" ? found.ko : found.en) : catId,
                h("span", { className: "text-gray-400 ml-0.5" }, "×")
              );
            }),
            selectedCities.map((cityId) => {
              const found = cities.find((c) => c.id === cityId);
              return h(
                "button",
                {
                  key: cityId,
                  onClick: () => toggleCity(cityId),
                  className:
                    "inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-emerald-700 text-white text-[11px] font-medium hover:bg-emerald-800",
                },
                found ? (lang === "ko" ? found.ko : found.en) : cityId,
                h("span", { className: "text-emerald-200 ml-0.5" }, "×")
              );
            }),
            h(
              "button",
              {
                onClick: () => {
                  setSelectedCategories([]);
                  setSelectedCities([]);
                },
                className: "text-[11px] text-gray-500 underline ml-1 hover:text-gray-800",
              },
              lang === "ko" ? "전체 해제" : "Clear all"
            )
          )
      )
    ),
    h(
      "main",
      { className: "max-w-3xl mx-auto px-4" },
      h(
        "div",
        { className: "flex justify-between items-center mb-3" },
        h(
          "p",
          { className: "text-xs text-gray-500" },
          lang === "ko" ? `총 ${filteredItems.length}곳` : `${filteredItems.length} results`
        ),
        h(
          "div",
          { className: "flex items-center gap-1.5 text-xs" },
          h(
            "button",
            {
              onClick: () => setSortBy("recent"),
              className: `px-2.5 py-1 rounded-lg transition ${
                sortBy === "recent" ? "bg-gray-200 font-bold text-gray-900" : "text-gray-500"
              }`,
            },
            lang === "ko" ? "최신순" : "Recent"
          ),
          h(
            "button",
            {
              onClick: () => setSortBy("name"),
              className: `px-2.5 py-1 rounded-lg transition ${
                sortBy === "name" ? "bg-gray-200 font-bold text-gray-900" : "text-gray-500"
              }`,
            },
            lang === "ko" ? "이름순" : "Name"
          )
        )
      ),
      h(
        "div",
        { className: "space-y-3" },
        visibleItems.map((item) => {
          const metrics = lang === "ko" ? item.school_metrics : item.school_metrics_en;
          const dMetrics = lang === "ko" ? item.dining_metrics : item.dining_metrics_en;
          const hMetrics = lang === "ko" ? item.hospital_metrics : item.hospital_metrics_en;
          const summary = lang === "ko" ? item.ai_summary : item.ai_summary_en;
          const badgeText = lang === "ko" ? item.score_or_grade : item.score_or_grade_en;
          return h(
            "div",
            {
              key: item.id,
              onClick: () => setSelectedItem(item),
              className:
                "bg-white rounded-2xl p-4 sm:p-5 border border-gray-200/80 shadow-sm hover:shadow-md transition cursor-pointer flex justify-between items-start gap-3",
            },
            h(
              "div",
              { className: "space-y-1" },
              h(
                "div",
                { className: "flex items-center gap-1.5 text-xs text-gray-500" },
                h("span", { className: "font-medium text-emerald-700" }, getCategoryLabel(item.category, item.category_label)),
                h("span", null, "·"),
                h("span", null, lang === "ko" ? item.city_ko : item.city),
                h("span", null, "·"),
                h("span", null, item.county)
              ),
              h("h2", { className: "text-lg font-bold text-gray-900" }, lang === "ko" ? item.ko_name : item.en_name),
              h("p", { className: "text-xs text-gray-400" }, lang === "ko" ? item.en_name : item.ko_name),
              metrics &&
                h(
                  "p",
                  { className: "text-xs font-medium text-blue-700 bg-blue-50/70 inline-block px-2 py-0.5 rounded-md mt-1" },
                  `🏫 ${metrics.cluster}`
                ),
              dMetrics &&
                h(
                  "p",
                  { className: "text-xs font-medium text-emerald-800 bg-emerald-50/80 inline-block px-2 py-0.5 rounded-md mt-1" },
                  `📋 ${dMetrics.history}`
                ),
              hMetrics &&
                h(
                  "p",
                  { className: "text-xs font-medium text-purple-800 bg-purple-50/80 inline-block px-2 py-0.5 rounded-md mt-1" },
                  `🚨 ${hMetrics.emergency}`
                ),
              h(
                "p",
                { className: "text-sm text-gray-700 pt-1 line-clamp-2" },
                summary.one_line
              ),
              h(
                "p",
                { className: "text-[11px] text-gray-400 pt-1" },
                lang === "ko"
                  ? `업데이트 ${item.updated_date} · 눌러서 자세히 보기`
                  : `Updated ${item.updated_date} · Click for details`
              )
            ),
            h(
              "span",
              { className: `shrink-0 px-3 py-1 rounded-full text-xs font-bold border ${getBadgeStyle(item.status_color)}` },
              badgeText
            )
          );
        })
      ),
      visibleCount < filteredItems.length &&
        h(
          "div",
          { className: "mt-6 text-center" },
          h(
            "button",
            {
              onClick: () => setVisibleCount((prev) => prev + 10),
              className:
                "w-full sm:w-auto px-8 py-3 rounded-2xl bg-white border border-gray-300 shadow-sm text-sm font-bold text-gray-800 hover:bg-gray-50 transition",
            },
            lang === "ko"
              ? `더 보기 (${visibleItems.length} / ${filteredItems.length})`
              : `Load More (${visibleItems.length} / ${filteredItems.length})`
          )
        )
    ),
    showTopBtn &&
      h(
        "button",
        {
          onClick: () => window.scrollTo({ top: 0, behavior: "smooth" }),
          className:
            "fixed bottom-6 right-6 w-11 h-11 rounded-full bg-gray-900 text-white shadow-lg flex items-center justify-center text-base font-bold hover:bg-gray-800 transition z-40",
          title: "Top",
        },
        "↑"
      ),
    selectedItem &&
      (() => {
        const m = lang === "ko" ? selectedItem.school_metrics : selectedItem.school_metrics_en;
        const dm = lang === "ko" ? selectedItem.dining_metrics : selectedItem.dining_metrics_en;
        const hm = lang === "ko" ? selectedItem.hospital_metrics : selectedItem.hospital_metrics_en;
        const s = lang === "ko" ? selectedItem.ai_summary : selectedItem.ai_summary_en;
        const bText = lang === "ko" ? selectedItem.score_or_grade : selectedItem.score_or_grade_en;
        return h(
          "div",
          {
            onClick: () => setSelectedItem(null),
            className: "fixed inset-0 bg-black/40 flex items-center justify-center p-4 z-50",
          },
          h(
            "div",
            {
              onClick: (e) => e.stopPropagation(),
              className: "bg-white rounded-2xl max-w-lg w-full p-6 shadow-xl space-y-4 max-h-[88vh] overflow-y-auto",
            },
            h(
              "div",
              { className: "flex justify-between items-start gap-2" },
              h(
                "div",
                null,
                h(
                  "span",
                  { className: "text-xs font-semibold text-emerald-700" },
                  `${getCategoryLabel(selectedItem.category, selectedItem.category_label)} · ${
                    lang === "ko" ? selectedItem.city_ko : selectedItem.city
                  } (${selectedItem.county})`
                ),
                h("h3", { className: "text-xl font-bold text-gray-900 mt-0.5" }, lang === "ko" ? selectedItem.ko_name : selectedItem.en_name),
                h("p", { className: "text-xs text-gray-500 mt-0.5" }, selectedItem.address)
              ),
              h(
                "span",
                { className: `px-3 py-1 rounded-full text-xs font-bold border ${getBadgeStyle(selectedItem.status_color)}` },
                bText
              )
            ),
            m &&
              h(
                "div",
                { className: "grid grid-cols-1 sm:grid-cols-2 gap-2.5 bg-blue-50/60 border border-blue-100 rounded-xl p-3.5 text-xs" },
                h(
                  "div",
                  { className: "bg-white p-2.5 rounded-lg border border-blue-100/80" },
                  h("p", { className: "text-gray-400 font-medium mb-0.5" }, lang === "ko" ? "🏫 초·중·고 클러스터" : "🏫 School Cluster"),
                  h("p", { className: "font-bold text-gray-800" }, m.cluster)
                ),
                h(
                  "div",
                  { className: "bg-white p-2.5 rounded-lg border border-blue-100/80" },
                  h("p", { className: "text-gray-400 font-medium mb-0.5" }, lang === "ko" ? "📊 주정부 학업 성취도" : "📊 Academic Proficiency"),
                  h("p", { className: "font-bold text-blue-800" }, m.academics)
                ),
                h(
                  "div",
                  { className: "bg-white p-2.5 rounded-lg border border-blue-100/80" },
                  h("p", { className: "text-gray-400 font-medium mb-0.5" }, lang === "ko" ? "🎓 대입·특화 지표" : "🎓 College & Programs"),
                  h("p", { className: "font-bold text-gray-800" }, m.college_prep)
                ),
                h(
                  "div",
                  { className: "bg-white p-2.5 rounded-lg border border-blue-100/80" },
                  h("p", { className: "text-gray-400 font-medium mb-0.5" }, lang === "ko" ? "🌏 학생 구성 · 지원" : "🌏 Demographics & Support"),
                  h("p", { className: "font-bold text-gray-800" }, m.demographics)
                )
              ),
            dm &&
              h(
                "div",
                { className: "grid grid-cols-1 sm:grid-cols-2 gap-2.5 bg-emerald-50/60 border border-emerald-100 rounded-xl p-3.5 text-xs" },
                h(
                  "div",
                  { className: "bg-white p-2.5 rounded-lg border border-emerald-100/80" },
                  h("p", { className: "text-gray-400 font-medium mb-0.5" }, lang === "ko" ? "📋 검사 유형 · 추이" : "📋 Type & Score History"),
                  h("p", { className: "font-bold text-gray-800" }, dm.history)
                ),
                h(
                  "div",
                  { className: "bg-white p-2.5 rounded-lg border border-emerald-100/80" },
                  h("p", { className: "text-gray-400 font-medium mb-0.5" }, lang === "ko" ? "⚠️ 주요 감점 내역" : "⚠️ Key Deduction"),
                  h("p", { className: "font-bold text-amber-800" }, dm.deduction)
                ),
                h(
                  "div",
                  { className: "bg-white p-2.5 rounded-lg border border-emerald-100/80" },
                  h("p", { className: "text-gray-400 font-medium mb-0.5" }, lang === "ko" ? "✅ 현장 시정 여부" : "✅ Corrected On-Site"),
                  h("p", { className: "font-bold text-emerald-700" }, dm.cos)
                ),
                h(
                  "div",
                  { className: "bg-white p-2.5 rounded-lg border border-emerald-100/80" },
                  h("p", { className: "text-gray-400 font-medium mb-0.5" }, lang === "ko" ? "🔁 반복 위반 여부" : "🔁 Repeat Violation"),
                  h("p", { className: "font-bold text-gray-800" }, dm.repeat)
                )
              ),
            hm &&
              h(
                "div",
                { className: "grid grid-cols-1 sm:grid-cols-2 gap-2.5 bg-purple-50/60 border border-purple-100 rounded-xl p-3.5 text-xs" },
                h(
                  "div",
                  { className: "bg-white p-2.5 rounded-lg border border-purple-100/80" },
                  h("p", { className: "text-gray-400 font-medium mb-0.5" }, lang === "ko" ? "🚨 응급 · 외상 등급" : "🚨 ER & Trauma Level"),
                  h("p", { className: "font-bold text-purple-900" }, hm.emergency)
                ),
                h(
                  "div",
                  { className: "bg-white p-2.5 rounded-lg border border-purple-100/80" },
                  h("p", { className: "text-gray-400 font-medium mb-0.5" }, lang === "ko" ? "🏥 주요 특화 진료" : "🏥 Specialized Centers"),
                  h("p", { className: "font-bold text-gray-800" }, hm.specialties)
                ),
                h(
                  "div",
                  { className: "bg-white p-2.5 rounded-lg border border-purple-100/80" },
                  h("p", { className: "text-gray-400 font-medium mb-0.5" }, lang === "ko" ? "🗣️ 한국어 지원" : "🗣️ Korean Support"),
                  h("p", { className: "font-bold text-emerald-700" }, hm.korean_support)
                ),
                h(
                  "div",
                  { className: "bg-white p-2.5 rounded-lg border border-purple-100/80" },
                  h("p", { className: "text-gray-400 font-medium mb-0.5" }, lang === "ko" ? "⭐ 연방 평가 · 보험" : "⭐ Rating & Insurance"),
                  h("p", { className: "font-bold text-gray-800" }, hm.rating_insurance)
                )
              ),
            h(
              "div",
              { className: "bg-gray-50 rounded-xl p-4 space-y-2 text-sm text-gray-800 whitespace-pre-line" },
              h("p", { className: "font-bold text-gray-900" }, lang === "ko" ? "상세 리포트" : "Detailed Report"),
              h("p", { className: "leading-relaxed" }, s.detailed_report),
              s.tip &&
                h(
                  "p",
                  { className: "pt-2 text-xs text-emerald-900 bg-emerald-50/90 p-3 rounded-lg leading-relaxed" },
                  lang === "ko" ? `💡 지역·정착 팁: ${s.tip}` : `💡 Local Tip: ${s.tip}`
                )
            ),
            h(
              "div",
              { className: "flex justify-between items-center gap-2 pt-1" },
              h(
                "a",
                {
                  href: ["https://google.com", "maps", "search", "?api=1&query=" + encodeURIComponent(selectedItem.address)].join("/"),
                  target: "_blank",
                  rel: "noopener noreferrer",
                  className: "px-4 py-2 rounded-xl bg-emerald-700 text-white text-xs font-semibold hover:bg-emerald-800",
                },
                lang === "ko" ? "📍 구글 지도 길찾기" : "📍 Open in Google Maps"
              ),
              h(
                "button",
                {
                  onClick: () => setSelectedItem(null),
                  className: "px-4 py-2 rounded-xl bg-gray-900 text-white text-xs font-semibold hover:bg-gray-800",
                },
                lang === "ko" ? "닫기" : "Close"
              )
            )
          )
        );
      })()
  );
}
