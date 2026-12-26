"use client";

import React, { useState, useMemo, useEffect, useRef } from "react";
import { allInfoData as rawData } from '../../data';
import {
  CATEGORIES,
  CITIES,
  SPECIALTIES,
  SCHOOL_LEVELS,
  extractNumericScore,
  parseDateTimestamp,
  matchSchoolLevel,
  matchMedicalSpecialty,
  buildShareText,
} from "../lib/infoHelpers";
import HomeDashboard from "../components/HomeDashboard";
import ItemCard from "../components/ItemCard";
import DetailModal from "../components/DetailModal";
import ReportModal from "../components/ReportModal";

export default function Home() {
  const [lang, setLang] = useState("ko");
  const [selectedCategories, setSelectedCategories] = useState<string[]>([]);
  const [selectedCities, setSelectedCities] = useState<string[]>([]);
  const [selectedSpecialties, setSelectedSpecialties] = useState<string[]>([]);
  const [selectedSchoolLevels, setSelectedSchoolLevels] = useState<string[]>([]);
  const [openDropdown, setOpenDropdown] = useState<string | null>(null);
  const [sortBy, setSortBy] = useState("recent");
  const [searchQuery, setSearchQuery] = useState("");
  const [visibleCount, setVisibleCount] = useState(10);
  const [showTopBtn, setShowTopBtn] = useState(false);
  const [selectedItem, setSelectedItem] = useState<any>(null);
  const [favorites, setFavorites] = useState<string[]>([]);
  const [onlyFavorites, setOnlyFavorites] = useState(false);
  const [onlyScored, setOnlyScored] = useState(false);
  const [browseAll, setBrowseAll] = useState(false);
  const [copiedToast, setCopiedToast] = useState("");
  const [showScoreTip, setShowScoreTip] = useState(false);
  const scoreTipTimerRef = useRef<any>(null);
  const [reportModalOpen, setReportModalOpen] = useState(false);
  const [reportPresetItem, setReportPresetItem] = useState<any>(null);

  const isKo = lang === "ko";

  const showToast = (msg: string) => {
    setCopiedToast(msg);
    setTimeout(() => setCopiedToast(""), 2200);
  };

  const triggerScoreTip = () => {
    setShowScoreTip(true);
    if (scoreTipTimerRef.current) clearTimeout(scoreTipTimerRef.current);
    scoreTipTimerRef.current = setTimeout(() => setShowScoreTip(false), 2000);
  };

  useEffect(() => {
    try {
      const saved = localStorage.getItem("georgia_info_favs");
      if (saved) setFavorites(JSON.parse(saved));
    } catch {}

    const handleScroll = () => setShowTopBtn(window.scrollY > 300);
    const handleClickOutside = (e: any) => {
      if (!e.target.closest("[data-dropdown-zone]")) setOpenDropdown(null);
    };
    window.addEventListener("scroll", handleScroll);
    document.addEventListener("mousedown", handleClickOutside);
    document.addEventListener("touchstart", handleClickOutside);
    return () => {
      window.removeEventListener("scroll", handleScroll);
      document.removeEventListener("mousedown", handleClickOutside);
      document.removeEventListener("touchstart", handleClickOutside);
    };
  }, []);

  useEffect(() => {
    setVisibleCount(10);
  }, [
    selectedCategories,
    selectedCities,
    selectedSpecialties,
    selectedSchoolLevels,
    searchQuery,
    sortBy,
    onlyFavorites,
    onlyScored,
    browseAll,
  ]);

  const toggleFavorite = (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    setFavorites((prev) => {
      const exists = prev.includes(id);
      const next = exists ? prev.filter((item) => item !== id) : [...prev, id];
      try {
        localStorage.setItem("georgia_info_favs", JSON.stringify(next));
      } catch {}
      showToast(
        exists
          ? isKo
            ? "즐겨찾기에서 해제되었습니다."
            : "Removed from saved."
          : isKo
          ? "★ 즐겨찾기에 저장되었습니다."
          : "★ Saved to favorites."
      );
      return next;
    });
  };
  const handleCopyAddress = (address: string) => {
    if (navigator.clipboard) {
      navigator.clipboard.writeText(address);
      showToast(isKo ? "📋 주소가 복사되었습니다." : "📋 Address copied.");
    }
  };

  const handleShareItem = async (item: any) => {
    const formattedText = buildShareText(item, lang);
    const toastMsg = isKo
      ? "💬 카톡 공유용 상세 정보가 복사되었습니다!"
      : "💬 Detailed info copied for sharing!";
    try {
      await navigator.clipboard.writeText(formattedText);
      showToast(toastMsg);
    } catch {
      const textarea = document.createElement("textarea");
      textarea.value = formattedText;
      document.body.appendChild(textarea);
      textarea.select();
      document.execCommand("copy");
      document.body.removeChild(textarea);
      showToast(toastMsg);
    }
  };

  const toggleCategory = (id: string) => {
    setSelectedCategories((prev) => {
      const next = prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id];
      if (!next.includes("hospital")) setSelectedSpecialties([]);
      if (!next.includes("school")) setSelectedSchoolLevels([]);
      if (next.length > 0 && !next.includes("restaurant")) setOnlyScored(false);
      return next;
    });
  };

  const toggleCity = (id: string) => {
    setSelectedCities((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const toggleSpecialty = (id: string) => {
    setSelectedSpecialties((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const toggleSchoolLevel = (id: string) => {
    setSelectedSchoolLevels((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const resetAllFilters = () => {
    setSelectedCategories([]);
    setSelectedCities([]);
    setSelectedSpecialties([]);
    setSelectedSchoolLevels(["high"]);
    setSearchQuery("");
    setOnlyFavorites(false);
    setOnlyScored(false);
    setBrowseAll(false);
  };

  const dashboardStats = useMemo(() => {
    let diningTotal = 0;
    let diningScored = 0;
    let hospitalTotal = 0;
    let schoolTotal = 0;
    const scoredList: any[] = [];

    for (const item of rawData as any[]) {
      if (item.category === "restaurant") {
        diningTotal++;
        if (extractNumericScore(item) !== null) {
          diningScored++;
          scoredList.push(item);
        }
      } else if (item.category === "hospital") {
        hospitalTotal++;
      } else if (item.category === "school") {
        schoolTotal++;
      }
    }

    const recentScored = [...scoredList]
      .sort((a, b) => parseDateTimestamp(b.updated_date) - parseDateTimestamp(a.updated_date))
      .slice(0, 4);

    return {
      total: (rawData as any[]).length,
      diningTotal,
      diningScored,
      hospitalTotal,
      schoolTotal,
      recentScored,
    };
  }, []);

  const mainCityIds = useMemo(
    () => new Set(CITIES.filter((c) => c.id !== "OTHER_OUTSIDE").map((c) => c.id)),
    []
  );

  // 👇 도시·지역 드롭다운용 실시간 건수 계산
  const cityCounts = useMemo(() => {
    const counts: Record<string, number> = { ALL: 0, OTHER_OUTSIDE: 0 };
    const q = searchQuery.toLowerCase().trim();

    for (const item of rawData as any[]) {
      if (onlyFavorites && !favorites.includes(item.id)) continue;
      if (onlyScored && (item.category !== "restaurant" || extractNumericScore(item) === null)) {
        continue;
      }
      if (selectedCategories.length > 0 && !selectedCategories.includes(item.category)) {
        continue;
      }
      if (item.category === "hospital" && !matchMedicalSpecialty(item, selectedSpecialties)) {
        continue;
      }
      if (
        selectedCategories.includes("school") &&
        item.category === "school" &&
        !matchSchoolLevel(item, selectedSchoolLevels)
      ) {
        continue;
      }
      if (
        q &&
        !item.ko_name.toLowerCase().includes(q) &&
        !item.en_name.toLowerCase().includes(q) &&
        !item.city_ko.toLowerCase().includes(q) &&
        !item.city.toLowerCase().includes(q) &&
        !(item.raw_details && item.raw_details.toLowerCase().includes(q)) &&
        !(item.school_metrics && item.school_metrics.cluster.toLowerCase().includes(q))
      ) {
        continue;
      }

      counts.ALL++;
      if (mainCityIds.has(item.city)) {
        counts[item.city] = (counts[item.city] || 0) + 1;
      } else {
        counts.OTHER_OUTSIDE++;
      }
    }
    return counts;
  }, [
    selectedCategories,
    selectedSpecialties,
    selectedSchoolLevels,
    searchQuery,
    onlyFavorites,
    onlyScored,
    favorites,
    mainCityIds,
  ]);

  const filteredItems = useMemo(() => {
    const list = (rawData as any[]).filter((item) => {
      if (onlyFavorites && !favorites.includes(item.id)) return false;
      if (onlyScored && (item.category !== "restaurant" || extractNumericScore(item) === null)) {
        return false;
      }
      const matchCat =
        selectedCategories.length === 0 || selectedCategories.includes(item.category);
      const matchCity =
        selectedCities.length === 0 ||
        selectedCities.includes(item.city) ||
        (selectedCities.includes("OTHER_OUTSIDE") && !mainCityIds.has(item.city));
      const matchSpec =
        item.category !== "hospital" || matchMedicalSpecialty(item, selectedSpecialties);
      const matchLevel =
        !selectedCategories.includes("school") ||
        item.category !== "school" ||
        matchSchoolLevel(item, selectedSchoolLevels);
      const q = searchQuery.toLowerCase().trim();
      const matchSearch =
        !q ||
        item.ko_name.toLowerCase().includes(q) ||
        item.en_name.toLowerCase().includes(q) ||
        item.city_ko.toLowerCase().includes(q) ||
        item.city.toLowerCase().includes(q) ||
        (item.raw_details && item.raw_details.toLowerCase().includes(q)) ||
        (item.school_metrics && item.school_metrics.cluster.toLowerCase().includes(q));
      return matchCat && matchCity && matchSpec && matchLevel && matchSearch;
    });

    return [...list].sort((a, b) => {
      if (sortBy === "score_desc" || sortBy === "score_asc") {
        const sa = extractNumericScore(a);
        const sb = extractNumericScore(b);
        if (sa === null && sb === null) {
          return parseDateTimestamp(b.updated_date) - parseDateTimestamp(a.updated_date);
        }
        if (sa === null) return 1;
        if (sb === null) return -1;
        return sortBy === "score_desc" ? sb - sa : sa - sb;
      }
      if (sortBy === "recent") {
        return parseDateTimestamp(b.updated_date) - parseDateTimestamp(a.updated_date);
      }
      const nameA = isKo ? a.ko_name : a.en_name;
      const nameB = isKo ? b.ko_name : b.en_name;
      return nameA.localeCompare(nameB);
    });
  }, [
    selectedCategories,
    selectedCities,
    selectedSpecialties,
    selectedSchoolLevels,
    searchQuery,
    sortBy,
    isKo,
    onlyFavorites,
    onlyScored,
    favorites,
    mainCityIds,
  ]);

  const visibleItems = filteredItems.slice(0, visibleCount);
  const showMedicalBar = selectedCategories.includes("hospital");
  const showSchoolBar = selectedCategories.includes("school");
  const hasActiveFilters =
    onlyFavorites ||
    onlyScored ||
    selectedCategories.length > 0 ||
    selectedCities.length > 0 ||
    selectedSpecialties.length > 0 ||
    (showSchoolBar && selectedSchoolLevels.length > 0);

  const isHomeDashboard = !browseAll && !searchQuery.trim() && !hasActiveFilters;
  return (
    <div className="min-h-screen bg-[#F9F8F4] text-gray-900 pb-20">
      {openDropdown && (
        <div
          onClick={() => setOpenDropdown(null)}
          className="fixed inset-0 z-20 bg-transparent"
        />
      )}

      {copiedToast && (
        <div className="fixed bottom-20 left-1/2 -translate-x-1/2 bg-gray-900/95 text-white text-xs font-semibold px-4 py-2.5 rounded-full shadow-lg z-50 transition">
          {copiedToast}
        </div>
      )}

      <header className="max-w-3xl mx-auto pt-6 px-4">
        <div className="flex items-center justify-between mb-4">
          {!isHomeDashboard ? (
            <button
              onClick={resetAllFilters}
              className="inline-flex items-center gap-1 px-3 py-1 rounded-full bg-white border border-gray-200 shadow-sm text-xs font-semibold text-gray-700 hover:bg-gray-50 transition"
            >
              {isKo ? "← 홈으로" : "← Home"}
            </button>
          ) : (
            <div />
          )}

          <div className="inline-flex rounded-full bg-white p-1 shadow-sm border border-gray-200">
            <button
              onClick={() => setLang("ko")}
              className={`px-3 py-1 rounded-full text-xs font-semibold transition ${
                isKo ? "bg-gray-900 text-white" : "text-gray-600"
              }`}
            >
              한국어
            </button>
            <button
              onClick={() => setLang("en")}
              className={`px-3 py-1 rounded-full text-xs font-semibold transition ${
                !isKo ? "bg-gray-900 text-white" : "text-gray-600"
              }`}
            >
              English
            </button>
          </div>
        </div>

        <div className="text-center mb-4">
          <p className="text-xs font-bold tracking-widest text-emerald-700 mb-1">
            GWINNETT · FULTON · FORSYTH
          </p>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-gray-900">
            {isKo ? "조지아 한인 생활정보" : "Georgia Local Info Guide"}
          </h1>
          <p className="text-sm text-gray-500 mt-1">
            {isKo
              ? "식당 위생, 학교·학군, 병원·의료를 한 화면에서 찾아보세요."
              : "Search restaurant inspections, schools, and hospitals in one place."}
          </p>
        </div>
      </header>

      <div className="sticky top-0 z-30 bg-[#F9F8F4]/95 backdrop-blur-sm border-b border-gray-200/70 py-3 mb-4">
        <div className="max-w-3xl mx-auto px-4">
          <div className="flex flex-wrap sm:flex-nowrap items-center gap-2">
            <div className="relative w-full sm:flex-1 min-w-0">
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder={
                  isKo
                    ? "상호, 학교, 진료과, 도시 검색..."
                    : "Search name, school, specialty, city..."
                }
                className="w-full pl-3.5 pr-9 py-2.5 rounded-xl bg-white border border-gray-200 shadow-sm text-sm focus:outline-none focus:ring-2 focus:ring-emerald-600"
              />
              {searchQuery && (
                <button
                  onClick={() => setSearchQuery("")}
                  aria-label="Clear search"
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 w-5 h-5 rounded-full bg-gray-200 text-gray-600 hover:bg-gray-300 flex items-center justify-center text-xs font-bold"
                >
                  ×
                </button>
              )}
            </div>
            <div className="flex items-center gap-2 shrink-0">
              <div className="relative" data-dropdown-zone="true">
                <button
                  onClick={() => setOpenDropdown(openDropdown === "cat" ? null : "cat")}
                  className={`px-3 py-2.5 rounded-xl border text-xs font-semibold flex items-center gap-1.5 shadow-sm transition ${
                    selectedCategories.length > 0
                      ? "bg-gray-900 text-white border-gray-900"
                      : "bg-white text-gray-700 border-gray-200 hover:bg-gray-50"
                  }`}
                >
                  {isKo ? "카테고리" : "Topics"}
                  {selectedCategories.length > 0 && (
                    <span className="bg-emerald-500 text-white text-[10px] px-1.5 py-0.2 rounded-full">
                      {selectedCategories.length}
                    </span>
                  )}
                  <span className="text-[10px]">▼</span>
                </button>

                {openDropdown === "cat" && (
                  <div className="absolute left-0 sm:right-0 sm:left-auto mt-1.5 w-44 bg-white rounded-xl shadow-lg border border-gray-200 py-1.5 z-50">
                    <button
                      onClick={() => {
                        setSelectedCategories([]);
                        setSelectedSpecialties([]);
                      }}
                      className="w-full px-3.5 py-2 text-left text-xs flex items-center justify-between hover:bg-gray-50 border-b border-gray-100"
                    >
                      <span
                        className={
                          selectedCategories.length === 0
                            ? "font-bold text-gray-900"
                            : "text-gray-600"
                        }
                      >
                        {isKo ? "전체" : "All Topics"}
                      </span>
                      <span
                        className={
                          selectedCategories.length === 0
                            ? "text-emerald-600 font-bold"
                            : "text-gray-300"
                        }
                      >
                        {selectedCategories.length === 0 ? "✓" : "○"}
                      </span>
                    </button>
                    {CATEGORIES.map((cat) => {
                      const checked = selectedCategories.includes(cat.id);
                      return (
                        <button
                          key={cat.id}
                          onClick={() => toggleCategory(cat.id)}
                          className="w-full px-3.5 py-2 text-left text-xs flex items-center justify-between hover:bg-gray-50"
                        >
                          <span className={checked ? "font-bold text-gray-900" : "text-gray-700"}>
                            {isKo ? cat.ko : cat.en}
                          </span>
                          <span className={checked ? "text-emerald-600 font-bold" : "text-gray-300"}>
                            {checked ? "✓" : "○"}
                          </span>
                        </button>
                      );
                    })}
                  </div>
                )}
              </div>

              <div className="relative" data-dropdown-zone="true">
                <button
                  onClick={() => setOpenDropdown(openDropdown === "city" ? null : "city")}
                  className={`px-3 py-2.5 rounded-xl border text-xs font-semibold flex items-center gap-1.5 shadow-sm transition ${
                    selectedCities.length > 0
                      ? "bg-emerald-700 text-white border-emerald-700"
                      : "bg-white text-gray-700 border-gray-200 hover:bg-gray-50"
                  }`}
                >
                  {isKo ? "도시·지역" : "Cities"}
                  {selectedCities.length > 0 && (
                    <span className="bg-white text-emerald-800 text-[10px] px-1.5 py-0.2 rounded-full font-bold">
                      {selectedCities.length}
                    </span>
                  )}
                  <span className="text-[10px]">▼</span>
                </button>

                {openDropdown === "city" && (
                  <div className="absolute right-0 mt-1.5 w-52 max-h-64 overflow-y-auto bg-white rounded-xl shadow-lg border border-gray-200 py-1.5 z-50">
                    <button
                      onClick={() => setSelectedCities([])}
                      className="w-full px-3.5 py-2 text-left text-xs flex items-center justify-between hover:bg-gray-50 border-b border-gray-100"
                    >
                      <span
                        className={
                          selectedCities.length === 0
                            ? "font-bold text-emerald-800"
                            : "text-gray-600"
                        }
                      >
                        {isKo ? "전체 지역" : "All Areas"}{" "}
                        <span className="text-[11px] font-normal text-gray-400">
                          ({cityCounts.ALL || 0})
                        </span>
                      </span>
                      <span
                        className={
                          selectedCities.length === 0
                            ? "text-emerald-600 font-bold"
                            : "text-gray-300"
                        }
                      >
                        {selectedCities.length === 0 ? "✓" : "○"}
                      </span>
                    </button>
                    {CITIES.map((city) => {
                      const checked = selectedCities.includes(city.id);
                      const count = cityCounts[city.id] || 0;
                      return (
                        <button
                          key={city.id}
                          onClick={() => toggleCity(city.id)}
                          className={`w-full px-3.5 py-2 text-left text-xs flex items-center justify-between hover:bg-gray-50 ${
                            city.id === "OTHER_OUTSIDE" ? "border-t border-gray-100 mt-1 pt-2" : ""
                          }`}
                        >
                          <span
                            className={
                              checked
                                ? "font-bold text-emerald-800"
                                : count === 0
                                ? "text-gray-400"
                                : "text-gray-700"
                            }
                          >
                            {isKo ? city.ko : city.en}{" "}
                            <span className="text-[11px] font-normal text-gray-400">
                              ({count})
                            </span>
                          </span>
                          <span className={checked ? "text-emerald-600 font-bold" : "text-gray-300"}>
                            {checked ? "✓" : "○"}
                          </span>
                        </button>
                      );
                    })}
                  </div>
                )}
              </div>
              {showMedicalBar && (
                <div className="relative" data-dropdown-zone="true">
                  <button
                    onClick={() => setOpenDropdown(openDropdown === "spec" ? null : "spec")}
                    className={`px-3 py-2.5 rounded-xl border text-xs font-semibold flex items-center gap-1.5 shadow-sm transition ${
                      selectedSpecialties.length > 0
                        ? "bg-purple-700 text-white border-purple-700"
                        : "bg-purple-50 text-purple-800 border-purple-200 hover:bg-purple-100"
                    }`}
                  >
                    {isKo ? "진료과" : "Specialty"}
                    {selectedSpecialties.length > 0 && (
                      <span className="bg-white text-purple-800 text-[10px] px-1.5 py-0.2 rounded-full font-bold">
                        {selectedSpecialties.length}
                      </span>
                    )}
                    <span className="text-[10px]">▼</span>
                  </button>

                  {openDropdown === "spec" && (
                    <div className="absolute right-0 mt-1.5 w-48 max-h-64 overflow-y-auto bg-white rounded-xl shadow-lg border border-gray-200 py-1.5 z-50">
                      <button
                        onClick={() => setSelectedSpecialties([])}
                        className="w-full px-3.5 py-2 text-left text-xs flex items-center justify-between hover:bg-gray-50 border-b border-gray-100"
                      >
                        <span
                          className={
                            selectedSpecialties.length === 0
                              ? "font-bold text-purple-800"
                              : "text-gray-600"
                          }
                        >
                          {isKo ? "전체 진료과" : "All Specialties"}
                        </span>
                        <span
                          className={
                            selectedSpecialties.length === 0
                              ? "text-purple-600 font-bold"
                              : "text-gray-300"
                          }
                        >
                          {selectedSpecialties.length === 0 ? "✓" : "○"}
                        </span>
                      </button>
                      {SPECIALTIES.map((sp) => {
                        const checked = selectedSpecialties.includes(sp.id);
                        return (
                          <button
                            key={sp.id}
                            onClick={() => toggleSpecialty(sp.id)}
                            className="w-full px-3.5 py-2 text-left text-xs flex items-center justify-between hover:bg-gray-50"
                          >
                            <span
                              className={checked ? "font-bold text-purple-800" : "text-gray-700"}
                            >
                              {isKo ? sp.ko : sp.en}
                            </span>
                            <span
                              className={checked ? "text-purple-600 font-bold" : "text-gray-300"}
                            >
                              {checked ? "✓" : "○"}
                            </span>
                          </button>
                        );
                      })}
                    </div>
                  )}
                </div>
              )}

              {showSchoolBar && (
                <div className="relative" data-dropdown-zone="true">
                  <button
                    onClick={() => setOpenDropdown(openDropdown === "level" ? null : "level")}
                    className={`px-3 py-2.5 rounded-xl border text-xs font-semibold flex items-center gap-1.5 shadow-sm transition ${
                      selectedSchoolLevels.length > 0
                        ? "bg-blue-700 text-white border-blue-700"
                        : "bg-blue-50 text-blue-800 border-blue-200 hover:bg-blue-100"
                    }`}
                  >
                    {isKo ? "학교급" : "Grade Level"}
                    {selectedSchoolLevels.length > 0 && (
                      <span className="bg-white text-blue-800 text-[10px] px-1.5 py-0.2 rounded-full font-bold">
                        {selectedSchoolLevels.length}
                      </span>
                    )}
                    <span className="text-[10px]">▼</span>
                  </button>

                  {openDropdown === "level" && (
                    <div className="absolute right-0 mt-1.5 w-44 bg-white rounded-xl shadow-lg border border-gray-200 py-1.5 z-50">
                      <button
                        onClick={() => setSelectedSchoolLevels([])}
                        className="w-full px-3.5 py-2 text-left text-xs flex items-center justify-between hover:bg-gray-50 border-b border-gray-100"
                      >
                        <span
                          className={
                            selectedSchoolLevels.length === 0
                              ? "font-bold text-blue-800"
                              : "text-gray-600"
                          }
                        >
                          {isKo ? "전체 학교급" : "All Levels"}
                        </span>
                        <span
                          className={
                            selectedSchoolLevels.length === 0
                              ? "text-blue-600 font-bold"
                              : "text-gray-300"
                          }
                        >
                          {selectedSchoolLevels.length === 0 ? "✓" : "○"}
                        </span>
                      </button>
                      {SCHOOL_LEVELS.map((lv) => {
                        const checked = selectedSchoolLevels.includes(lv.id);
                        return (
                          <button
                            key={lv.id}
                            onClick={() => toggleSchoolLevel(lv.id)}
                            className="w-full px-3.5 py-2 text-left text-xs flex items-center justify-between hover:bg-gray-50"
                          >
                            <span
                              className={checked ? "font-bold text-blue-800" : "text-gray-700"}
                            >
                              {isKo ? lv.ko : lv.en}
                            </span>
                            <span
                              className={checked ? "text-blue-600 font-bold" : "text-gray-300"}
                            >
                              {checked ? "✓" : "○"}
                            </span>
                          </button>
                        );
                      })}
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
          {hasActiveFilters && (
            <div className="flex flex-wrap items-center gap-1.5 mt-2">
              {onlyFavorites && (
                <button
                  onClick={() => setOnlyFavorites(false)}
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-amber-500 text-white text-[11px] font-semibold hover:bg-amber-600"
                >
                  {isKo ? "★ 찜한 목록만" : "★ Saved only"}
                  <span className="text-amber-100 ml-0.5">×</span>
                </button>
              )}
              {selectedCategories.map((catId) => {
                const found = CATEGORIES.find((c) => c.id === catId);
                return (
                  <button
                    key={catId}
                    onClick={() => toggleCategory(catId)}
                    className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-gray-900 text-white text-[11px] font-medium hover:bg-gray-700"
                  >
                    {found ? (isKo ? found.ko : found.en) : catId}
                    <span className="text-gray-400 ml-0.5">×</span>
                  </button>
                );
              })}
              {selectedCities.map((cityId) => {
                const found = CITIES.find((c) => c.id === cityId);
                return (
                  <button
                    key={cityId}
                    onClick={() => toggleCity(cityId)}
                    className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-emerald-700 text-white text-[11px] font-medium hover:bg-emerald-800"
                  >
                    {found ? (isKo ? found.ko : found.en) : cityId}
                    <span className="text-emerald-200 ml-0.5">×</span>
                  </button>
                );
              })}
              {selectedSpecialties.map((spId) => {
                const found = SPECIALTIES.find((s) => s.id === spId);
                return (
                  <button
                    key={spId}
                    onClick={() => toggleSpecialty(spId)}
                    className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-purple-700 text-white text-[11px] font-medium hover:bg-purple-800"
                  >
                    {found ? (isKo ? found.ko : found.en) : spId}
                    <span className="text-purple-200 ml-0.5">×</span>
                  </button>
                );
              })}
              {showSchoolBar &&
                selectedSchoolLevels.map((lvId) => {
                  const found = SCHOOL_LEVELS.find((l) => l.id === lvId);
                  return (
                    <button
                      key={lvId}
                      onClick={() => toggleSchoolLevel(lvId)}
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-blue-700 text-white text-[11px] font-medium hover:bg-blue-800"
                    >
                      {found ? (isKo ? found.ko : found.en) : lvId}
                      <span className="text-blue-200 ml-0.5">×</span>
                    </button>
                  );
                })}
              <button
                onClick={resetAllFilters}
                className="text-[11px] text-gray-500 underline ml-1 hover:text-gray-800"
              >
                {isKo ? "전체 해제" : "Clear all"}
              </button>
            </div>
          )}
        </div>
      </div>

      <main className="max-w-3xl mx-auto px-4">
        {isHomeDashboard ? (
          <HomeDashboard
            lang={lang}
            stats={dashboardStats}
            favoritesCount={favorites.length}
            onSelectCategory={(cat) => setSelectedCategories([cat])}
            onSelectCity={(city) => setSelectedCities([city])}
            onSelectScoredDining={() => {
              setSelectedCategories(["restaurant"]);
              setOnlyScored(true);
            }}
            onSelectFavorites={() => setOnlyFavorites(true)}
            onBrowseAll={() => setBrowseAll(true)}
            onSelectItem={(item) => setSelectedItem(item)}
            onOpenReport={() => {
              setReportPresetItem(null);
              setReportModalOpen(true);
            }}
          />
        ) : (
          <>
            <div className="flex items-center justify-between mb-3 gap-2">
              <div className="flex items-center gap-1.5 min-w-0">
                <p className="text-xs text-gray-500 whitespace-nowrap">
                  {isKo ? `총 ${filteredItems.length}곳` : `${filteredItems.length}`}
                </p>

                <button
                  onClick={() => setOnlyFavorites((prev) => !prev)}
                  className={`px-2 py-1 rounded-full text-xs font-semibold border transition flex items-center gap-1 whitespace-nowrap ${
                    onlyFavorites
                      ? "bg-amber-500 text-white border-amber-500 shadow-sm"
                      : "bg-white text-gray-700 border-gray-200 hover:bg-amber-50"
                  }`}
                >
                  <span className={onlyFavorites ? "text-white" : "text-amber-500"}>★</span>
                  {isKo ? `찜 (${favorites.length})` : `Saved (${favorites.length})`}
                </button>

                {(selectedCategories.length === 0 || selectedCategories.includes("restaurant")) && (
                  <div className="relative inline-flex">
                    <button
                      onClick={() => setOnlyScored((prev) => !prev)}
                      onMouseEnter={triggerScoreTip}
                      onMouseLeave={() => setShowScoreTip(false)}
                      className={`px-2 py-1 rounded-full text-xs font-semibold border transition whitespace-nowrap ${
                        onlyScored
                          ? "bg-emerald-700 text-white border-emerald-700 shadow-sm"
                          : "bg-white text-gray-700 border-gray-200 hover:bg-emerald-50"
                      }`}
                    >
                      {isKo ? (
                        <>
                          <span className="sm:hidden">✅ 점수 공개만</span>
                          <span className="hidden sm:inline">✅ 위생점수 공개만</span>
                        </>
                      ) : (
                        <>
                          <span className="sm:hidden">✅ With Score</span>
                          <span className="hidden sm:inline">✅ Scored Dining Only</span>
                        </>
                      )}
                    </button>
                    {showScoreTip && (
                      <div className="absolute left-1/2 -translate-x-1/2 bottom-full mb-1.5 px-2.5 py-1.5 rounded-lg bg-gray-900/95 text-white text-[11px] font-medium whitespace-nowrap shadow-md pointer-events-none z-50">
                        {isKo
                          ? "보건국 위생점수가 공개된 식당만 표시합니다"
                          : "Shows only restaurants with published health scores"}
                      </div>
                    )}
                  </div>
                )}
              </div>

              <div className="relative sm:hidden shrink-0" data-dropdown-zone="true">
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    setOpenDropdown(openDropdown === "sort" ? null : "sort");
                  }}
                  className="px-2.5 py-1 rounded-lg bg-white border border-gray-200 shadow-sm text-xs font-semibold text-gray-800 flex items-center gap-1 whitespace-nowrap"
                >
                  {isKo ? "정렬: " : "Sort: "}
                  {sortBy === "recent"
                    ? isKo
                      ? "최신순"
                      : "Recent"
                    : sortBy === "name"
                    ? isKo
                      ? "이름순"
                      : "Name"
                    : sortBy === "score_desc"
                    ? isKo
                      ? "점수 높은순"
                      : "Score High"
                    : isKo
                    ? "점수 낮은순"
                    : "Score Low"}
                  <span className="text-[9px] text-gray-500">▼</span>
                </button>

                {openDropdown === "sort" && (
                  <div
                    onClick={(e) => e.stopPropagation()}
                    className="absolute right-0 mt-1.5 w-36 bg-white rounded-xl shadow-lg border border-gray-200 py-1 z-50"
                  >
                    {[
                      { id: "recent", ko: "최신순", en: "Recent" },
                      { id: "name", ko: "이름순", en: "Name" },
                      ...(selectedCategories.length === 0 ||
                      selectedCategories.includes("restaurant")
                        ? [
                            { id: "score_desc", ko: "점수 높은순 ↓", en: "Score High ↓" },
                            { id: "score_asc", ko: "점수 낮은순 ↑", en: "Score Low ↑" },
                          ]
                        : []),
                    ].map((opt) => (
                      <button
                        key={opt.id}
                        onMouseDown={(e) => {
                          e.preventDefault();
                          e.stopPropagation();
                          setSortBy(opt.id);
                          setOpenDropdown(null);
                        }}
                        className="w-full px-3 py-2 text-left text-xs flex items-center justify-between hover:bg-gray-50"
                      >
                        <span
                          className={
                            sortBy === opt.id ? "font-bold text-gray-900" : "text-gray-700"
                          }
                        >
                          {isKo ? opt.ko : opt.en}
                        </span>
                        {sortBy === opt.id && (
                          <span className="text-emerald-600 font-bold">✓</span>
                        )}
                      </button>
                    ))}
                  </div>
                )}
              </div>

              <div className="hidden sm:flex items-center gap-1 text-xs shrink-0">
                <button
                  onClick={() => setSortBy("recent")}
                  className={`px-2 py-1 rounded-lg transition ${
                    sortBy === "recent" ? "bg-gray-200 font-bold text-gray-900" : "text-gray-500"
                  }`}
                >
                  {isKo ? "최신순" : "Recent"}
                </button>
                <button
                  onClick={() => setSortBy("name")}
                  className={`px-2 py-1 rounded-lg transition ${
                    sortBy === "name" ? "bg-gray-200 font-bold text-gray-900" : "text-gray-500"
                  }`}
                >
                  {isKo ? "이름순" : "Name"}
                </button>
                {(selectedCategories.length === 0 || selectedCategories.includes("restaurant")) && (
                  <button
                    onClick={() =>
                      setSortBy(sortBy === "score_desc" ? "score_asc" : "score_desc")
                    }
                    className={`px-2 py-1 rounded-lg transition ${
                      sortBy === "score_desc" || sortBy === "score_asc"
                        ? "bg-emerald-100 font-bold text-emerald-900"
                        : "text-gray-500 hover:text-gray-800"
                    }`}
                  >
                    {sortBy === "score_asc"
                      ? isKo
                        ? "점수 낮은순 ↑"
                        : "Score Low ↑"
                      : isKo
                      ? "점수 높은순 ↓"
                      : "Score High ↓"}
                  </button>
                )}
              </div>
            </div>
            {filteredItems.length === 0 ? (
              <div className="bg-white rounded-2xl border border-gray-200 p-10 text-center space-y-3">
                <p className="text-sm font-semibold text-gray-700">
                  {onlyFavorites && favorites.length === 0
                    ? isKo
                      ? "아직 찜한 장소가 없습니다. 카드 오른쪽의 별표(☆)를 눌러 저장해 보세요."
                      : "No saved places yet. Tap the star (☆) on any card to save it."
                    : isKo
                    ? "선택하신 조건에 맞는 결과가 없습니다."
                    : "No matching results found."}
                </p>
                <button
                  onClick={resetAllFilters}
                  className="px-4 py-2 rounded-xl bg-gray-900 text-white text-xs font-semibold hover:bg-gray-800 transition"
                >
                  {isKo ? "홈으로 돌아가기" : "Back to Home"}
                </button>
              </div>
            ) : (
              <div className="space-y-3">
                {visibleItems.map((item, idx) => (
                  <ItemCard
                    key={`${item.id}-${idx}`}
                    item={item}
                    lang={lang}
                    isFav={favorites.includes(item.id)}
                    onSelect={setSelectedItem}
                    onToggleFavorite={toggleFavorite}
                  />
                ))}
              </div>
            )}

            {visibleCount < filteredItems.length && (
              <div className="mt-6 text-center">
                <button
                  onClick={() => setVisibleCount((prev) => prev + 10)}
                  className="w-full sm:w-auto px-8 py-3 rounded-2xl bg-white border border-gray-300 shadow-sm text-sm font-bold text-gray-800 hover:bg-gray-50 transition"
                >
                  {isKo
                    ? `더 보기 (${visibleItems.length} / ${filteredItems.length})`
                    : `Load More (${visibleItems.length} / ${filteredItems.length})`}
                </button>
              </div>
            )}

            <div className="mt-10 pt-6 border-t border-gray-200/80 text-center space-y-2">
              <p className="text-xs text-gray-500">
                {isKo
                  ? "찾으시는 한인 식당이나 병원이 없나요? 정보를 알려주시면 검토 후 반영합니다."
                  : "Missing a local Korean restaurant or clinic? Let us know!"}
              </p>
              <button
                onClick={() => {
                  setReportPresetItem(null);
                  setReportModalOpen(true);
                }}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-full bg-white border border-gray-300 shadow-sm text-xs font-semibold text-gray-700 hover:bg-emerald-50 hover:border-emerald-300 hover:text-emerald-800 transition"
              >
                {isKo ? "✍️ 신규 업소·정보 제보하기" : "✍️ Submit New Place / Feedback"}
              </button>
            </div>
          </>
        )}
      </main>

      {showTopBtn && (
        <button
          onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })}
          className="fixed bottom-6 right-6 w-11 h-11 rounded-full bg-gray-900 text-white shadow-lg flex items-center justify-center text-base font-bold hover:bg-gray-800 transition z-40"
          title="Top"
        >
          ↑
        </button>
      )}

      <DetailModal
        item={selectedItem}
        lang={lang}
        isFav={selectedItem ? favorites.includes(selectedItem.id) : false}
        onClose={() => setSelectedItem(null)}
        onToggleFavorite={toggleFavorite}
        onCopyAddress={handleCopyAddress}
        onShareItem={handleShareItem}
        onOpenReport={(item) => {
          setReportPresetItem(item);
          setReportModalOpen(true);
        }}
      />

      <ReportModal
        isOpen={reportModalOpen}
        presetItem={reportPresetItem}
        lang={lang}
        onClose={() => setReportModalOpen(false)}
        onToast={showToast}
      />
    </div>
  );
}
