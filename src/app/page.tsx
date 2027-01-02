"use client";

import { allInfoData as rawData } from "../../data";
import React, { useState, useMemo, useEffect, useRef } from "react";
import {
  CITIES,
  extractNumericScore,
  parseDateTimestamp,
  buildShareText,
  isGdaItem,
} from "../lib/infoHelpers";
import HomeDashboard, { QuickThemeFilter } from "../components/HomeDashboard";
import ItemCard from "../components/ItemCard";
import DetailModal from "../components/DetailModal";
import ReportModal from "../components/ReportModal";

type ExtendedThemeFilter = QuickThemeFilter | "rating_gap" | "recent_fail";

export default function Home() {
  const [lang, setLang] = useState("ko");
  const [selectedCities, setSelectedCities] = useState<string[]>([]);
  const [themeFilter, setThemeFilter] = useState<ExtendedThemeFilter>("all");
  const [openDropdown, setOpenDropdown] = useState<string | null>(null);
  const [sortBy, setSortBy] = useState("recent");
  const [searchQuery, setSearchQuery] = useState("");
  const [visibleCount, setVisibleCount] = useState(12);
  const [showTopBtn, setShowTopBtn] = useState(false);
  const [selectedItem, setSelectedItem] = useState<any>(null);
  const [favorites, setFavorites] = useState<string[]>([]);
  const [onlyFavorites, setOnlyFavorites] = useState(false);
  const [browseAll, setBrowseAll] = useState(false);
  const [copiedToast, setCopiedToast] = useState("");
  const [reportModalOpen, setReportModalOpen] = useState(false);
  const [reportPresetItem, setReportPresetItem] = useState<any>(null);
  const filterScrollRef = useRef<HTMLDivElement | null>(null);

  const isKo = lang === "ko";

  const restaurantData = useMemo(
    () => (rawData as any[]).filter((item) => item.category === "restaurant"),
    []
  );

  const showToast = (msg: string) => {
    setCopiedToast(msg);
    setTimeout(() => setCopiedToast(""), 2200);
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
    setVisibleCount(12);
  }, [selectedCities, themeFilter, searchQuery, sortBy, onlyFavorites, browseAll]);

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
    const shareUrl = `${window.location.origin}/restaurants/${item.id}`;
    const placeName = isKo ? item.ko_name : item.en_name;
    const shareTitle = isKo
      ? `${placeName} 위생점수 ${item.score_or_grade} - 조지아 한인 식당 위생조회`
      : `${placeName} Health Score ${item.score_or_grade_en || item.score_or_grade}`;
    const shareText = isKo
      ? `${placeName} (${item.city_ko}) 위생점수 ${item.score_or_grade} 상세 이력 확인하기`
      : `Check ${placeName} (${item.city}) health score ${item.score_or_grade_en || item.score_or_grade}`;

    if (typeof navigator !== "undefined" && typeof navigator.share === "function") {
      try {
        await navigator.share({
          title: shareTitle,
          text: shareText,
          url: shareUrl,
        });
        return;
      } catch (err: any) {
        if (err?.name === "AbortError") return;
      }
    }

    const toastMsg = isKo
      ? "상세 페이지 링크가 복사되었습니다!"
      : "Detail page link copied!";
    try {
      await navigator.clipboard.writeText(shareUrl);
      showToast(toastMsg);
    } catch {
      const textarea = document.createElement("textarea");
      textarea.value = shareUrl;
      document.body.appendChild(textarea);
      textarea.select();
      document.execCommand("copy");
      document.body.removeChild(textarea);
      showToast(toastMsg);
    }
  };

  const toggleCity = (id: string) => {
    setSelectedCities((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const resetAllFilters = () => {
    setSelectedCities([]);
    setThemeFilter("all");
    setSearchQuery("");
    setOnlyFavorites(false);
    setBrowseAll(false);
  };

  const dashboardStats = useMemo(() => {
    let diningScored = 0;
    let scoreSum = 0;
    let perfectCount = 0;
    let gdaCount = 0;
    let cautionCount = 0;
    let cleanTopCount = 0;
    let latestSyncDate = "2026-12-29";
    const goodList: any[] = [];
    const cautionList: any[] = [];

    const cityMap: Record<
      string,
      {
        id: string;
        ko: string;
        en: string;
        total: number;
        scored: number;
        sum: number;
        gradeA: number;
        gSum: number;
        gCount: number;
      }
    > = {};

    for (const item of restaurantData) {
      if (isGdaItem(item)) {
        gdaCount++;
      }
      const sc = extractNumericScore(item);
      const gRating =
        typeof item.google_rating === "number" ? item.google_rating : null;

      if (item.city && item.city !== "OTHER_OUTSIDE") {
        if (!cityMap[item.city]) {
          cityMap[item.city] = {
            id: item.city,
            ko: item.city_ko || item.city,
            en: item.city,
            total: 0,
            scored: 0,
            sum: 0,
            gradeA: 0,
            gSum: 0,
            gCount: 0,
          };
        }
        cityMap[item.city].total++;
        if (sc !== null) {
          cityMap[item.city].scored++;
          cityMap[item.city].sum += sc;
          if (sc >= 90) cityMap[item.city].gradeA++;
          if (sc >= 90 && gRating !== null && gRating >= 4.3) {
            cleanTopCount++;
          }          
        }
        if (gRating !== null) {
          cityMap[item.city].gSum += gRating;
          cityMap[item.city].gCount++;
        }
      }

      if (sc !== null) {
        diningScored++;
        scoreSum += sc;
        if (sc === 100) perfectCount++;
        if (sc >= 95) goodList.push(item);
        if (sc <= 89) {
          cautionCount++;
          cautionList.push(item);
        }
        if (item.updated_date && item.updated_date > latestSyncDate) {
          latestSyncDate = item.updated_date;
        }
      }
    }

    const cityStats = Object.values(cityMap)
      .filter((c) => c.scored >= 3)
      .sort((a, b) => b.total - a.total)
      .slice(0, 6)
      .map((c) => ({
        id: c.id,
        ko: c.ko,
        en: c.en,
        total: c.total,
        scored: c.scored,
        avg: c.scored > 0 ? c.sum / c.scored : null,
        gradeARate:
          c.scored > 0 ? Math.round((c.gradeA / c.scored) * 100) : null,
        googleAvg: c.gCount > 0 ? c.gSum / c.gCount : null,
      }));

    const recentGood = [...goodList]
      .sort((a, b) => parseDateTimestamp(b.updated_date) - parseDateTimestamp(a.updated_date))
      .slice(0, 4);

    const recentCaution = [...cautionList]
      .sort((a, b) => parseDateTimestamp(b.updated_date) - parseDateTimestamp(a.updated_date))
      .slice(0, 4);

    return {
      diningTotal: restaurantData.length,
      diningScored,
      avgScore: diningScored > 0 ? scoreSum / diningScored : null,
      perfectCount,
      gdaCount,
      cautionCount,
      cleanTopCount,
      cityStats,
      recentGood,
      recentCaution,
      latestSyncDate,
    };
  }, [restaurantData]); 

  const dynamicCities = useMemo(() => {
    const presetMap = new Map(CITIES.map((c, idx) => [c.id, { ...c, order: idx }]));
    const activeMap = new Map<string, { id: string; ko: string; en: string; order: number }>();

    for (const item of restaurantData) {
      const cityId = String(item.city || "").trim();
      if (!cityId || cityId === "OTHER_OUTSIDE") continue;

      if (!activeMap.has(cityId)) {
        const preset = presetMap.get(cityId);
        activeMap.set(cityId, {
          id: cityId,
          ko: preset?.ko || item.city_ko || cityId,
          en: preset?.en || cityId,
          order: preset ? preset.order : 999,
        });
      }
    }

    const list = Array.from(activeMap.values()).sort((a, b) =>
      a.order !== b.order ? a.order - b.order : a.ko.localeCompare(b.ko)
    );

    const hasOutside = restaurantData.some((item) => {
      const cid = String(item.city || "").trim();
      return !cid || cid === "OTHER_OUTSIDE";
    });
    if (hasOutside) {
      const outsidePreset = presetMap.get("OTHER_OUTSIDE");
      list.push({
        id: "OTHER_OUTSIDE",
        ko: outsidePreset?.ko || "기타 외곽",
        en: outsidePreset?.en || "Other Areas",
        order: 1000,
      });
    }

    return list;
  }, [restaurantData]);

  const mainCityIds = useMemo(
    () => new Set(dynamicCities.filter((c) => c.id !== "OTHER_OUTSIDE").map((c) => c.id)),
    [dynamicCities]
  );

  const matchTheme = (item: any, theme: ExtendedThemeFilter) => {
    if (theme === "all") return true;
    if (theme === "gda") return isGdaItem(item);
    if (theme === "recent_fail") return Boolean(item.has_recent_fail);
    const sc = extractNumericScore(item);
    if (theme === "scored") return sc !== null;
    if (theme === "perfect") return sc === 100;
    if (theme === "caution") return sc !== null && sc <= 89;
    if (theme === "clean_top") {
      return (
        sc !== null &&
        sc >= 90 &&
        typeof item.google_rating === "number" &&
        item.google_rating >= 4.3
      );
    }
    if (theme === "rating_gap") {
      return (
        sc !== null &&
        sc <= 85 &&
        typeof item.google_rating === "number" &&
        item.google_rating >= 4.3
      );
    }
    return true;
  };

  const matchSearchQuery = (item: any, q: string) => {
    if (!q) return true;
    const violationsMatch =
      Array.isArray(item.latest_violations_summary) &&
      item.latest_violations_summary.some((v: string) =>
        String(v).toLowerCase().includes(q)
      );
    return (
      item.ko_name.toLowerCase().includes(q) ||
      item.en_name.toLowerCase().includes(q) ||
      item.city_ko.toLowerCase().includes(q) ||
      item.city.toLowerCase().includes(q) ||
      (item.address && item.address.toLowerCase().includes(q)) ||
      (item.ai_summary?.one_line && item.ai_summary.one_line.toLowerCase().includes(q)) ||
      violationsMatch
    );
  };

  const cityCounts = useMemo(() => {
    const counts: Record<string, number> = { ALL: 0, OTHER_OUTSIDE: 0 };
    const q = searchQuery.toLowerCase().trim();

    for (const item of restaurantData) {
      if (onlyFavorites && !favorites.includes(item.id)) continue;
      if (!matchTheme(item, themeFilter)) continue;
      if (!matchSearchQuery(item, q)) continue;

      counts.ALL++;
      if (mainCityIds.has(item.city)) {
        counts[item.city] = (counts[item.city] || 0) + 1;
      } else {
        counts.OTHER_OUTSIDE++;
      }
    }
    return counts;
  }, [restaurantData, themeFilter, searchQuery, onlyFavorites, favorites, mainCityIds]);

  const filteredItems = useMemo(() => {
    const q = searchQuery.toLowerCase().trim();
    const list = restaurantData.filter((item) => {
      if (onlyFavorites && !favorites.includes(item.id)) return false;
      if (!matchTheme(item, themeFilter)) return false;
      const matchCity =
        selectedCities.length === 0 ||
        selectedCities.includes(item.city) ||
        (selectedCities.includes("OTHER_OUTSIDE") && !mainCityIds.has(item.city));
      return matchCity && matchSearchQuery(item, q);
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
      if (sortBy === "avg_desc") {
        const aa = typeof a.avg_score === "number" ? a.avg_score : -1;
        const ab = typeof b.avg_score === "number" ? b.avg_score : -1;
        if (ab !== aa) return ab - aa;
        return (b.inspection_count || 0) - (a.inspection_count || 0);
      }
      if (sortBy === "count_desc") {
        const ca = typeof a.inspection_count === "number" ? a.inspection_count : 0;
        const cb = typeof b.inspection_count === "number" ? b.inspection_count : 0;
        if (cb !== ca) return cb - ca;
        const aa = typeof a.avg_score === "number" ? a.avg_score : -1;
        const ab = typeof b.avg_score === "number" ? b.avg_score : -1;
        return ab - aa;
      }
      if (sortBy === "google_rating") {
        const ra = typeof a.google_rating === "number" ? a.google_rating : -1;
        const rb = typeof b.google_rating === "number" ? b.google_rating : -1;
        if (rb !== ra) return rb - ra;
        return (b.google_review_count || 0) - (a.google_review_count || 0);
      }
      if (sortBy === "google_reviews") {
        const ca = typeof a.google_review_count === "number" ? a.google_review_count : -1;
        const cb = typeof b.google_review_count === "number" ? b.google_review_count : -1;
        if (cb !== ca) return cb - ca;
        return (b.google_rating || 0) - (a.google_rating || 0);
      }
      if (sortBy === "recent") {
        return parseDateTimestamp(b.updated_date) - parseDateTimestamp(a.updated_date);
      }
      const nameA = isKo ? a.ko_name : a.en_name;
      const nameB = isKo ? b.ko_name : b.en_name;
      return nameA.localeCompare(nameB);
    });
  }, [
    restaurantData,
    selectedCities,
    themeFilter,
    searchQuery,
    sortBy,
    isKo,
    onlyFavorites,
    favorites,
    mainCityIds,
  ]);

  const visibleItems = filteredItems.slice(0, visibleCount);
  const hasActiveFilters = onlyFavorites || themeFilter !== "all" || selectedCities.length > 0;
  const isHomeDashboard = !browseAll && !searchQuery.trim() && !hasActiveFilters;

  useEffect(() => {
    const el = filterScrollRef.current;
    if (!el) return;
    const handleWheel = (e: WheelEvent) => {
      if (el.scrollWidth <= el.clientWidth) return;
      if (e.deltaY !== 0) {
        e.preventDefault();
        el.scrollLeft += e.deltaY;
      }
    };
    el.addEventListener("wheel", handleWheel, { passive: false });
    return () => el.removeEventListener("wheel", handleWheel);
  }, [isHomeDashboard]);

  const themeLabels: Record<ExtendedThemeFilter, { ko: string; en: string }> = {
    all: { ko: "전체", en: "All" },
    clean_top: { ko: "클린 맛집", en: "Clean & Top" },
    scored: { ko: "점수 공개", en: "Scored" },
    perfect: { ko: "100점 만점", en: "100 Score" },
    gda: { ko: "농무부(GDA)", en: "GDA" },
    caution: { ko: "89점↓", en: "≤89" },
    rating_gap: { ko: "평점·위생 갭", en: "Score Gap" },
    recent_fail: { ko: "1년 내 79점↓", en: "≤79 (12m)" },
  };

  const renderThemeIcon = (t: ExtendedThemeFilter) => {
    if (t === "scored") {
      return (
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" className="w-4 h-4 shrink-0">
          <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
          <path d="m9 11 3 3L22 4" />
        </svg>
      );
    }
    if (t === "clean_top") {
      return (
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.1" strokeLinecap="round" strokeLinejoin="round" className="w-4 h-4 shrink-0">
          <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2" />
        </svg>
      );
    }
    if (t === "rating_gap") {
      return (
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" className="w-4 h-4 shrink-0">
          <path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z" />
          <path d="M12 9v4" />
          <path d="M12 17h.01" />
        </svg>
      );
    }
    if (t === "perfect") {
      return (
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-4 h-4 shrink-0">
          <path d="M6 9H4.5a2.5 2.5 0 0 1 0-5H6" />
          <path d="M18 9h1.5a2.5 2.5 0 0 0 0-5H18" />
          <path d="M4 22h16" />
          <path d="M10 14.66V17c0 .55-.47.98-.97 1.21C7.85 18.75 7 20.24 7 22" />
          <path d="M14 14.66V17c0 .55.47.98.97 1.21C16.15 18.75 17 20.24 17 22" />
          <path d="M18 2H6v7a6 6 0 0 0 12 0V2Z" />
        </svg>
      );
    }
    if (t === "gda") {
      return (
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-4 h-4 shrink-0">
          <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10" />
          <path d="m9 12 2 2 4-4" />
        </svg>
      );
    }
    if (t === "caution") {
      return (
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" className="w-4 h-4 shrink-0">
          <path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z" />
          <path d="M12 9v4" />
          <path d="M12 17h.01" />
        </svg>
      );
    }
    if (t === "recent_fail") {
      return (
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" className="w-4 h-4 shrink-0">
          <circle cx="12" cy="12" r="10" />
          <line x1="12" x2="12" y1="8" y2="12" />
          <line x1="12" x2="12.01" y1="16" y2="16" />
        </svg>
      );
    }
    return null;
  };
  return (
    <div className="min-h-screen bg-[#F8FAFC] text-slate-900 pb-20">
      {openDropdown && (
        <div
          onClick={() => setOpenDropdown(null)}
          className="fixed inset-0 z-20 bg-transparent"
        />
      )}

      {copiedToast && (
        <div className="fixed bottom-20 left-1/2 -translate-x-1/2 bg-slate-900/95 text-white text-sm font-semibold px-4 py-2.5 rounded-full shadow-lg z-50 transition inline-flex items-center gap-2 whitespace-nowrap">
          <svg
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
            className="w-4 h-4 text-emerald-400 shrink-0"
          >
            <circle cx="18" cy="5" r="3" />
            <circle cx="6" cy="12" r="3" />
            <circle cx="18" cy="19" r="3" />
            <line x1="8.59" x2="15.42" y1="13.51" y2="17.49" />
            <line x1="15.41" x2="8.59" y1="6.51" y2="10.49" />
          </svg>
          <span>{copiedToast}</span>
        </div>
      )}

      <header className="max-w-3xl mx-auto pt-6 px-4">
        <div className="flex items-center justify-between mb-4">
          {!isHomeDashboard ? (
            <button
              onClick={resetAllFilters}
              className="inline-flex items-center gap-1 px-3.5 py-1.5 rounded-full bg-white border border-slate-200 shadow-sm text-sm font-semibold text-slate-700 hover:bg-slate-50 transition"
            >
              {isKo ? "← 홈으로" : "← Home"}
            </button>
          ) : (
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-emerald-50 border border-emerald-200/80 text-xs font-bold text-emerald-800">
              ● {isKo ? "조지아 공식 보건국·농무부 연동" : "Official GA Health & GDA"}
            </span>
          )}

          <div className="hidden rounded-full bg-white p-1 shadow-sm border border-slate-200">
            <button
              onClick={() => setLang("ko")}
              className={`px-3.5 py-1 rounded-full text-sm font-semibold transition ${
                isKo ? "bg-slate-900 text-white" : "text-slate-600"
              }`}
            >
              한국어
            </button>
            <button
              onClick={() => setLang("en")}
              className={`px-3.5 py-1 rounded-full text-sm font-semibold transition ${
                !isKo ? "bg-slate-900 text-white" : "text-slate-600"
              }`}
            >
              English
            </button>
          </div>
        </div>

        <div className="text-center mb-4">
          <p className="text-xs sm:text-sm font-bold tracking-widest text-emerald-700 mb-1">
            GEORGIA KOREAN DINING & FOOD SAFETY
          </p>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight">
            {isKo
              ? "조지아 한인 식당 위생 점수 조회"
              : "Georgia Korean Dining Health Scores"}
          </h1>
          <p className="hidden sm:block mt-1.5 text-sm text-slate-600 max-w-2xl mx-auto leading-relaxed">
            {isKo
              ? "조지아 보건국(GNR·DPH)·농무부(GDA) 위생점수와 구글 평점을 한눈에 확인하세요."
              : "Compare official GA health scores (GNR·DPH), GDA licenses, and Google ratings at a glance."}
          </p>

        </div>
      </header>

      <div className="sticky top-0 z-30 bg-[#F8FAFC]/95 backdrop-blur-sm border-b border-slate-200/80 py-3 mb-5">
        <div className="max-w-3xl mx-auto px-4">
          <div className="flex items-center gap-2">
            <div className="relative flex-1 min-w-0">
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder={
                  isKo
                    ? "상호명, 도시, 감점 키워드 검색..."
                    : "Search name, city, or keyword..."
                }
                className="w-full pl-3.5 sm:pl-4 pr-9 sm:pr-10 py-2.5 sm:py-3 rounded-lg bg-white border border-slate-200 shadow-sm text-sm sm:text-base focus:outline-none focus:ring-2 focus:ring-emerald-600"
              />
              {searchQuery && (
                <button
                  onClick={() => setSearchQuery("")}
                  aria-label="Clear search"
                  className="absolute right-2.5 sm:right-3 top-1/2 -translate-y-1/2 w-6 h-6 rounded-full bg-slate-200 text-slate-600 hover:bg-slate-300 flex items-center justify-center text-sm font-bold"
                >
                  ×
                </button>
              )}
            </div>

            <div className="relative shrink-0" data-dropdown-zone="true">
              <button
                onClick={() => setOpenDropdown(openDropdown === "city" ? null : "city")}
                className={`px-3 sm:px-4 py-2.5 sm:py-3 rounded-lg border text-xs sm:text-sm font-semibold flex items-center gap-1 sm:gap-1.5 shadow-sm transition whitespace-nowrap ${
                  selectedCities.length > 0
                    ? "bg-slate-900 text-white border-slate-900"
                    : "bg-white text-slate-700 border-slate-200 hover:bg-slate-50"
                }`}
              >

                {isKo ? "도시·상권" : "Cities"}
                {selectedCities.length > 0 && (
                  <span className="bg-emerald-500 text-white text-xs px-1.5 py-0.2 rounded-full font-bold">
                    {selectedCities.length}
                  </span>
                )}
                <span className="text-xs">▼</span>
              </button>

              {openDropdown === "city" && (
                <div className="absolute right-0 mt-1.5 w-56 max-h-72 overflow-y-auto bg-white rounded-lg shadow-lg border border-slate-200 py-1.5 z-50">
                  <button
                    onClick={() => setSelectedCities([])}
                    className="w-full px-4 py-2.5 text-left text-sm flex items-center justify-between hover:bg-slate-50 border-b border-slate-100"
                  >
                    <span
                      className={
                        selectedCities.length === 0
                          ? "font-bold text-slate-900"
                          : "text-slate-600"
                      }
                    >
                      {isKo ? "전체 지역" : "All Areas"}{" "}
                      <span className="text-xs font-normal text-slate-400">
                        ({cityCounts.ALL || 0})
                      </span>
                    </span>
                    <span
                      className={
                        selectedCities.length === 0
                          ? "text-emerald-600 font-bold"
                          : "text-slate-300"
                      }
                    >
                      {selectedCities.length === 0 ? "✓" : "○"}
                    </span>
                  </button>
                  {dynamicCities.map((city) => {
                    const checked = selectedCities.includes(city.id);
                    const count = cityCounts[city.id] || 0;
                    return (
                      <button
                        key={city.id}
                        onClick={() => toggleCity(city.id)}
                        className={`w-full px-4 py-2.5 text-left text-sm flex items-center justify-between hover:bg-slate-50 ${
                          city.id === "OTHER_OUTSIDE" ? "border-t border-slate-100 mt-1 pt-2" : ""
                        }`}
                      >
                        <span
                          className={
                            checked
                              ? "font-bold text-slate-900"
                              : count === 0
                              ? "text-slate-400"
                              : "text-slate-700"
                          }
                        >
                          {isKo ? city.ko : city.en}{" "}
                          <span className="text-xs font-normal text-slate-400">
                            ({count})
                          </span>
                        </span>
                        <span
                          className={checked ? "text-emerald-600 font-bold" : "text-slate-300"}
                        >
                          {checked ? "✓" : "○"}
                        </span>
                      </button>
                    );
                  })}
                </div>
              )}
            </div>
          </div>

          {hasActiveFilters && (
            <div className="flex flex-wrap items-center gap-1.5 mt-2.5">
              {onlyFavorites && (
                <button
                  onClick={() => setOnlyFavorites(false)}
                  className="inline-flex items-center gap-1 px-3 py-1 rounded-full bg-amber-500 text-white text-xs sm:text-sm font-semibold hover:bg-amber-600"
                >
                  {isKo ? "★ 찜한 업소만" : "★ Saved only"}
                  <span className="text-amber-100 ml-0.5">×</span>
                </button>
              )}
              {themeFilter !== "all" && (
                <button
                  onClick={() => setThemeFilter("all")}
                  className="inline-flex items-center gap-1 px-3 py-1 rounded-full bg-emerald-700 text-white text-xs sm:text-sm font-semibold hover:bg-emerald-800"
                >
                  {renderThemeIcon(themeFilter)}
                  <span>{isKo ? themeLabels[themeFilter].ko : themeLabels[themeFilter].en}</span>
                  <span className="text-emerald-200 ml-0.5">×</span>
                </button>
              )}
              {selectedCities.map((cityId) => {
                const found = dynamicCities.find((c) => c.id === cityId);
                return (
                  <button
                    key={cityId}
                    onClick={() => toggleCity(cityId)}
                    className="inline-flex items-center gap-1 px-3 py-1 rounded-full bg-slate-800 text-white text-xs sm:text-sm font-medium hover:bg-slate-700"
                  >
                    {found ? (isKo ? found.ko : found.en) : cityId}
                    <span className="text-slate-400 ml-0.5">×</span>
                  </button>
                );
              })}
              <button
                onClick={resetAllFilters}
                className="text-xs sm:text-sm text-slate-500 underline ml-1 hover:text-slate-800"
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
            onSelectTheme={(t) => setThemeFilter(t)}
            onSelectCity={(city) => setSelectedCities([city])}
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
            <div className="space-y-3 mb-4">
              {/* 1줄 테마 필터 바 (모바일 가로 스와이프 + 스크롤바 숨김 / PC 1줄 정렬) */}
              <div
                ref={filterScrollRef}
                className="flex items-center gap-1.5 flex-nowrap overflow-x-auto no-scrollbar whitespace-nowrap -mx-4 px-4 sm:mx-0 sm:px-0"
              >

                {(
                  [
                    "all",
                    "clean_top",
                    "scored",
                    "perfect",
                    "gda",
                    "caution",
                    "rating_gap",
                    "recent_fail",
                  ] as ExtendedThemeFilter[]
                ).map((t) => (
                  <button
                    key={t}
                    onClick={() => {
                      setOnlyFavorites(false);
                      setThemeFilter(t);
                    }}
                    className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs sm:text-sm font-semibold border transition shrink-0 ${
                      !onlyFavorites && themeFilter === t
                        ? t === "clean_top"
                          ? "bg-emerald-700 text-white border-emerald-700"
                          : t === "recent_fail"
                          ? "bg-rose-600 text-white border-rose-600"
                          : t === "caution" || t === "rating_gap"
                          ? "bg-amber-600 text-white border-amber-600"
                          : "bg-slate-900 text-white border-slate-900"
                        : "bg-white text-slate-700 border-slate-200 hover:bg-slate-50"
                    }`}
                  >
                    {renderThemeIcon(t)}
                    <span>{isKo ? themeLabels[t].ko : themeLabels[t].en}</span>
                  </button>
                ))}
                <button
                  onClick={() => setOnlyFavorites((prev) => !prev)}
                  className={`px-3 py-1.5 rounded-full text-xs sm:text-sm font-semibold border transition shrink-0 ${
                    onlyFavorites
                      ? "bg-amber-500 text-white border-amber-500"
                      : "bg-white text-slate-700 border-slate-200 hover:bg-amber-50"
                  }`}
                >
                  ★ {favorites.length}
                </button>
              </div>

              {/* 2줄째: 총 건수 + 7종 텍스트 정렬 버튼 바 (스크롤바 숨김) */}
              <div className="flex items-center gap-1 text-xs sm:text-sm flex-nowrap sm:flex-wrap overflow-x-auto sm:overflow-visible no-scrollbar whitespace-nowrap -mx-4 px-4 sm:mx-0 sm:px-0">
                <span className="text-xs sm:text-sm font-bold text-slate-600 mr-2 shrink-0 tabular-nums">
                  {isKo
                    ? `총 ${filteredItems.length.toLocaleString("en-US")}곳`
                    : `${filteredItems.length.toLocaleString("en-US")} spots`}
                </span>
                <button
                  onClick={() => setSortBy("recent")}
                  className={`px-2.5 py-1.5 rounded-lg transition shrink-0 ${
                    sortBy === "recent"
                      ? "bg-slate-200 font-bold text-slate-900"
                      : "text-slate-500 hover:text-slate-800"
                  }`}
                >
                  {isKo ? "최신순" : "Recent"}
                </button>
                <button
                  onClick={() =>
                    setSortBy(sortBy === "score_desc" ? "score_asc" : "score_desc")
                  }
                  className={`px-2.5 py-1.5 rounded-lg transition shrink-0 ${
                    sortBy === "score_desc" || sortBy === "score_asc"
                      ? "bg-emerald-100 font-bold text-emerald-900"
                      : "text-slate-500 hover:text-slate-800"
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
                <button
                  onClick={() => setSortBy("avg_desc")}
                  className={`px-2.5 py-1.5 rounded-lg transition shrink-0 ${
                    sortBy === "avg_desc"
                      ? "bg-emerald-100 font-bold text-emerald-900"
                      : "text-slate-500 hover:text-slate-800"
                  }`}
                >
                  {isKo ? "평균 점수순" : "Avg Score"}
                </button>
                <button
                  onClick={() => setSortBy("count_desc")}
                  className={`px-2.5 py-1.5 rounded-lg transition shrink-0 ${
                    sortBy === "count_desc"
                      ? "bg-slate-200 font-bold text-slate-900"
                      : "text-slate-500 hover:text-slate-800"
                  }`}
                >
                  {isKo ? "점검 횟수순" : "Most Inspected"}
                </button>
                <button
                  onClick={() => setSortBy("google_rating")}
                  className={`px-2.5 py-1.5 rounded-lg transition shrink-0 ${
                    sortBy === "google_rating"
                      ? "bg-amber-100 font-bold text-amber-900"
                      : "text-slate-500 hover:text-slate-800"
                  }`}
                >
                  {isKo ? "★ 구글 평점순" : "★ Google Rating"}
                </button>
                <button
                  onClick={() => setSortBy("google_reviews")}
                  className={`px-2.5 py-1.5 rounded-lg transition shrink-0 ${
                    sortBy === "google_reviews"
                      ? "bg-amber-100 font-bold text-amber-900"
                      : "text-slate-500 hover:text-slate-800"
                  }`}
                >
                  {isKo ? "구글 리뷰순" : "Most Reviews"}
                </button>
                <button
                  onClick={() => setSortBy("name")}
                  className={`px-2.5 py-1.5 rounded-lg transition shrink-0 ${
                    sortBy === "name"
                      ? "bg-slate-200 font-bold text-slate-900"
                      : "text-slate-500 hover:text-slate-800"
                  }`}
                >
                  {isKo ? "이름순" : "Name"}
                </button>
              </div>

            </div>

            {filteredItems.length === 0 ? (
              <div className="bg-white rounded-xl border border-slate-200 p-10 text-center space-y-3">
                <p className="text-base font-semibold text-slate-700">
                  {isKo
                    ? "선택하신 조건에 맞는 한인 업소가 없습니다."
                    : "No matching restaurants found."}
                </p>
                <button
                  onClick={resetAllFilters}
                  className="px-5 py-2.5 rounded-lg bg-slate-900 text-white text-sm font-semibold hover:bg-slate-800 transition"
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
                  onClick={() => setVisibleCount((prev) => prev + 12)}
                  className="w-full sm:w-auto px-8 py-3.5 rounded-xl bg-white border border-slate-300 shadow-sm text-base font-bold text-slate-800 hover:bg-slate-50 transition"
                >
                  {isKo
                    ? `더 보기 (${visibleItems.length} / ${filteredItems.length})`
                    : `Load More (${visibleItems.length} / ${filteredItems.length})`}
                </button>
              </div>
            )}

            <div className="mt-10 pt-6 border-t border-slate-200/80 text-center space-y-2.5">
              <p className="text-xs sm:text-sm text-slate-500">
                {isKo
                  ? "찾으시는 한인 식당이나 베이커리가 없나요? 정보를 알려주시면 검증 후 등록합니다."
                  : "Missing a Korean restaurant or bakery? Let us know!"}
              </p>
              <button
                onClick={() => {
                  setReportPresetItem(null);
                  setReportModalOpen(true);
                }}
                className="inline-flex items-center gap-1.5 px-5 py-2.5 rounded-full bg-white border border-slate-300 shadow-sm text-sm font-semibold text-slate-700 hover:bg-emerald-50 hover:border-emerald-300 hover:text-emerald-800 transition"
              >
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-4 h-4 text-slate-500 shrink-0">
                  <path d="M17 3a2.85 2.83 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5Z" />
                  <path d="m15 5 4 4" />
                </svg>
                <span>{isKo ? "신규 식당·정보 제보하기" : "Submit New Place / Feedback"}</span>
              </button>
            </div>
          </>
        )}
      </main>

      {showTopBtn && (
        <button
          onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })}
          className="fixed bottom-6 right-6 w-12 h-12 rounded-full bg-slate-900 text-white shadow-lg flex items-center justify-center text-lg font-bold hover:bg-slate-800 transition z-40"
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
