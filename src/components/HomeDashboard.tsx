"use client";

import React, { useEffect, useRef } from "react";
import { POPULAR_CITIES, getBadgeStyle } from "../lib/infoHelpers";

export type QuickThemeFilter =
  | "all"
  | "scored"
  | "perfect"
  | "clean_top"
  | "gda"
  | "caution";

interface HomeDashboardProps {
  lang: string;
  stats: {
    diningTotal: number;
    diningScored: number;
    avgScore: number | null;
    perfectCount: number;
    cleanTopCount?: number;
    gdaCount: number;
    cautionCount: number;
    cityStats?: Array<{
      id: string;
      ko: string;
      en: string;
      total: number;
      scored: number;
      avg: number | null;
      gradeARate: number | null;
      googleAvg: number | null;
    }>;
    recentGood: any[];
    recentCaution: any[];
    latestSyncDate: string;
  };
  favoritesCount: number;
  onSelectTheme: (theme: QuickThemeFilter) => void;
  onSelectCity: (city: string) => void;
  onSelectFavorites: () => void;
  onBrowseAll: () => void;
  onSelectItem: (item: any) => void;
  onOpenReport: () => void;
}

export default function HomeDashboard({
  lang,
  stats,
  favoritesCount,
  onSelectTheme,
  onSelectCity,
  onSelectFavorites,
  onBrowseAll,
  onSelectItem,
  onOpenReport,
}: HomeDashboardProps) {
  const isKo = lang === "ko";

  const chipScrollRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const el = chipScrollRef.current;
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
  }, []);

  return (
    <div className="space-y-6">
      {/* 1. 신뢰 요약 지표 바 (4칸 미니 카드) */}
      <section className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <button
          onClick={onBrowseAll}
          className="text-left bg-white rounded-xl p-4 border border-slate-200/90 shadow-sm hover:border-slate-300 transition"
        >
          <p className="text-xs sm:text-sm font-semibold text-slate-600">
            {isKo ? "등록 한인 업소" : "Tracked Spots"}
          </p>
          <p className="text-2xl sm:text-3xl font-extrabold text-slate-900 tabular-nums mt-1">
            {stats.diningTotal.toLocaleString("en-US")}
            <span className="text-sm font-semibold text-slate-400 ml-0.5">
              {isKo ? "곳" : ""}
            </span>
          </p>
          <p className="text-xs sm:text-sm text-emerald-700 font-semibold mt-1">
            {isKo ? `점수 확보 ${stats.diningScored}곳` : `${stats.diningScored} scored`}
          </p>
        </button>

        <button
          onClick={() => onSelectTheme("scored")}
          className="text-left bg-white rounded-xl p-4 border border-slate-200/90 shadow-sm hover:border-emerald-300 transition"
        >
          <p className="text-xs sm:text-sm font-semibold text-slate-600">
            {isKo ? "전체 평균 위생점수" : "Avg. Health Score"}
          </p>
          <p className="text-2xl sm:text-3xl font-extrabold text-emerald-700 tabular-nums mt-1">
            {stats.avgScore !== null ? stats.avgScore.toFixed(1) : "-"}
            <span className="text-sm font-semibold text-slate-400 ml-0.5">
              {isKo ? "점" : "pts"}
            </span>
          </p>
          <p className="text-xs sm:text-sm text-slate-500 font-medium mt-1">
            {isKo ? "100점 만점 기준" : "Out of 100"}
          </p>
        </button>

        <button
          onClick={() => onSelectTheme("perfect")}
          className="text-left bg-white rounded-xl p-4 border border-slate-200/90 shadow-sm hover:border-emerald-300 transition"
        >
          <p className="text-xs sm:text-sm font-semibold text-slate-600">
            {isKo ? "100점 만점 클린 업소" : "100-Point Clean"}
          </p>
          <p className="text-2xl sm:text-3xl font-extrabold text-slate-900 tabular-nums mt-1">
            {stats.perfectCount}
            <span className="text-sm font-semibold text-slate-400 ml-0.5">
              {isKo ? "곳" : ""}
            </span>
          </p>
          <p className="text-xs sm:text-sm text-emerald-700 font-semibold mt-1">
            {isKo ? "감점 0건 통과 →" : "Zero violations →"}
          </p>
        </button>

        <button
          onClick={() => onSelectTheme("gda")}
          className="text-left bg-white rounded-xl p-4 border border-slate-200/90 shadow-sm hover:border-indigo-300 transition"
        >
          <p className="text-xs sm:text-sm font-semibold text-slate-600">
            {isKo ? "농무부(GDA) 인허가" : "GDA Licensed"}
          </p>
          <p className="text-2xl sm:text-3xl font-extrabold text-indigo-700 tabular-nums mt-1">
            {stats.gdaCount}
            <span className="text-sm font-semibold text-slate-400 ml-0.5">
              {isKo ? "곳" : ""}
            </span>
          </p>
          <p className="text-xs sm:text-sm text-slate-500 font-medium mt-1">
            {isKo ? "떡집·베이커리·마트 →" : "Bakeries & Markets →"}
          </p>
        </button>
      </section>

      {/* 2. 상황별 빠른 필터 칩 (모바일 1줄 가로 스크롤 + 텍스트 압축) */}
      <section className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
        <div
          ref={chipScrollRef}
          className="flex items-center gap-1.5 flex-nowrap overflow-x-auto no-scrollbar whitespace-nowrap -mx-4 px-4 sm:mx-0 sm:px-0"
        >
          <button
            onClick={() => onSelectTheme("clean_top")}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-emerald-700 border border-emerald-700 text-xs sm:text-sm font-bold text-white hover:bg-emerald-800 transition shadow-2xs shrink-0"
          >
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" className="w-3.5 h-3.5 shrink-0">
              <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
              <path d="m9 11 3 3L22 4" />
            </svg>
            <span>
              {isKo
                ? `🏆 클린 맛집${typeof stats.cleanTopCount === "number" ? ` (${stats.cleanTopCount})` : ""}`
                : "🏆 Clean & Top"}
            </span>
          </button>

          <button
            onClick={() => onSelectTheme("scored")}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-white border border-slate-200 text-xs sm:text-sm font-bold text-slate-800 hover:bg-emerald-50 hover:border-emerald-300 hover:text-emerald-800 transition shadow-2xs shrink-0"
          >
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" className="w-3.5 h-3.5 text-emerald-600 shrink-0">
              <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
              <path d="m9 11 3 3L22 4" />
            </svg>            
            <span>{isKo ? "점수 공개" : "Scored"}</span>
          </button>

          <button
            onClick={() => onSelectTheme("perfect")}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-white border border-slate-200 text-xs sm:text-sm font-bold text-slate-800 hover:bg-emerald-50 hover:border-emerald-300 hover:text-emerald-800 transition shadow-2xs shrink-0"
          >
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-3.5 h-3.5 text-amber-500 shrink-0">
              <path d="M6 9H4.5a2.5 2.5 0 0 1 0-5H6" />
              <path d="M18 9h1.5a2.5 2.5 0 0 0 0-5H18" />
              <path d="M4 22h16" />
              <path d="M10 14.66V17c0 .55-.47.98-.97 1.21C7.85 18.75 7 20.24 7 22" />
              <path d="M14 14.66V17c0 .55.47.98.97 1.21C16.15 18.75 17 20.24 17 22" />
              <path d="M18 2H6v7a6 6 0 0 0 12 0V2Z" />
            </svg>
            <span>{isKo ? "100점 만점" : "100 Score"}</span>
          </button>

          <button
            onClick={() => onSelectTheme("caution")}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-white border border-slate-200 text-xs sm:text-sm font-bold text-slate-800 hover:bg-amber-50 hover:border-amber-300 hover:text-amber-900 transition shadow-2xs shrink-0"
          >
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" className="w-3.5 h-3.5 text-amber-600 shrink-0">
              <path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z" />
              <path d="M12 9v4" />
              <path d="M12 17h.01" />
            </svg>
            <span>
              {isKo ? `89점↓ (${stats.cautionCount})` : `≤89 (${stats.cautionCount})`}
            </span>
          </button>

          <button
            onClick={() => onSelectTheme("gda")}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-white border border-slate-200 text-xs sm:text-sm font-bold text-slate-800 hover:bg-indigo-50 hover:border-indigo-300 hover:text-indigo-800 transition shadow-2xs shrink-0"
          >
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-3.5 h-3.5 text-indigo-600 shrink-0">
              <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10" />
              <path d="m9 12 2 2 4-4" />
            </svg>            
            <span>{isKo ? "농무부(GDA)" : "GDA"}</span>
          </button>
          
          {favoritesCount > 0 && (
            <button
              onClick={onSelectFavorites}
              className="px-3 py-1.5 rounded-full bg-amber-50 border border-amber-200 text-amber-900 text-xs sm:text-sm font-bold hover:bg-amber-100 transition shadow-2xs shrink-0"
            >
              {isKo ? `★ 내 찜 (${favoritesCount})` : `★ Saved (${favoritesCount})`}
            </button>
          )}
        </div>

      </section>

      {/* 3. 주요 한인 생활권 상권별 동적 위생·평점 통계 */}
      <section className="bg-white rounded-xl p-4 sm:p-5 border border-slate-200/90 shadow-sm space-y-3.5">
        <div className="flex items-center justify-between gap-2">
          <h2 className="text-base font-extrabold text-slate-900 inline-flex items-center gap-1.5">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-4 h-4 text-emerald-700 shrink-0">
              <path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z" />
              <circle cx="12" cy="10" r="3" />
            </svg>
            <span>
              {isKo ? "한인 주요 상권별 위생·평점 현황" : "Korean Hub City Health & Rating Summary"}
            </span>
          </h2>
          <span className="text-xs text-slate-500 hidden sm:inline">
            {isKo ? "상권 클릭 시 즉시 조회" : "Tap a hub to filter"}
          </span>
        </div>

        {stats.cityStats && stats.cityStats.length > 0 ? (
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
            {stats.cityStats.map((c) => (
              <button
                key={c.id}
                type="button"
                onClick={() => onSelectCity(c.id)}
                className="text-left p-3.5 rounded-lg bg-slate-50/90 hover:bg-emerald-50/60 border border-slate-200/80 hover:border-emerald-300 transition space-y-2"
              >
                <div className="flex items-center justify-between gap-1">
                  <span className="text-sm font-extrabold text-slate-900">
                    {isKo ? c.ko : c.en}
                  </span>
                  <span className="text-xs font-semibold text-slate-500 tabular-nums">
                    {isKo ? `총 ${c.total}곳` : `${c.total}`}
                  </span>
                </div>

                <div className="flex items-baseline justify-between gap-1">
                  <span className="text-lg font-black text-emerald-700 tabular-nums">
                    {c.avg !== null ? c.avg.toFixed(1) : "-"}
                    <span className="text-xs font-semibold text-slate-400 ml-0.5">
                      {isKo ? "점" : "pts"}
                    </span>
                  </span>
                  {typeof c.googleAvg === "number" && (
                    <span className="inline-flex items-center gap-0.5 text-xs font-extrabold text-slate-800 bg-white px-1.5 py-0.5 rounded border border-slate-200/90 tabular-nums">
                      <span className="text-amber-500">★</span> {c.googleAvg.toFixed(1)}
                    </span>
                  )}
                </div>

                {c.gradeARate !== null && (
                  <div className="space-y-1">
                    <div className="flex justify-between text-[11px] font-semibold text-slate-500">
                      <span>{isKo ? "A등급 비율" : "Grade A"}</span>
                      <span className="tabular-nums">{c.gradeARate}%</span>
                    </div>
                    <div className="w-full h-1.5 bg-slate-200/80 rounded-full overflow-hidden">
                      <div
                        className="h-full bg-emerald-600 rounded-full"
                        style={{ width: `${Math.min(100, c.gradeARate)}%` }}
                      />
                    </div>
                  </div>
                )}
              </button>
            ))}
          </div>
        ) : (
          <div className="flex flex-wrap gap-2">
            {POPULAR_CITIES.map((c) => (
              <button
                key={c.id}
                onClick={() => onSelectCity(c.id)}
                className="px-4 py-2.5 rounded-lg bg-slate-50 border border-slate-200/90 text-sm font-bold text-slate-800 hover:bg-slate-900 hover:text-white hover:border-slate-900 transition"
              >
                {isKo ? `${c.ko} (${c.en})` : c.en}
              </button>
            ))}
          </div>
        )}
      </section>
      {/* 4. 오늘의 하이라이트 큐레이션 (위생점수 + 구글 별점 병기) */}
      <section className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="bg-white rounded-xl p-4 sm:p-5 border border-slate-200/90 shadow-sm space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-extrabold text-slate-900 inline-flex items-center gap-1.5">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" className="w-4 h-4 text-emerald-600 shrink-0">
                <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
                <path d="m9 11 3 3L22 4" />
              </svg>
              <span>{isKo ? "최근 점검 우수 (95~100점)" : "Recent Top Scores (95–100)"}</span>
            </h2>
            <button
              onClick={() => onSelectTheme("scored")}
              className="text-xs sm:text-sm font-semibold text-emerald-700 hover:underline"
            >
              {isKo ? "더보기 →" : "More →"}
            </button>
          </div>
          <div className="space-y-2.5">
            {stats.recentGood.map((item, idx) => (
              <div
                key={`good-${item.id}-${idx}`}
                onClick={() => onSelectItem(item)}
                className="p-3.5 rounded-lg bg-slate-50/70 hover:bg-emerald-50/50 border border-slate-100 hover:border-emerald-200 transition cursor-pointer flex items-center justify-between gap-2.5"
              >
                <div className="min-w-0">
                  <p className="text-base font-bold text-slate-900 truncate">
                    {isKo ? item.ko_name : item.en_name}
                  </p>
                  <p className="text-xs sm:text-sm text-slate-500 truncate mt-0.5">
                    {isKo ? item.city_ko : item.city} · {item.updated_date}
                  </p>
                </div>
                <div className="flex items-center gap-1.5 shrink-0">
                  {typeof item.google_rating === "number" && (
                    <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-white border border-slate-200/90 text-slate-800 text-xs font-extrabold tabular-nums">
                      <span className="text-amber-500">★</span> {item.google_rating.toFixed(1)}
                    </span>
                  )}
                  <span
                    className={`px-3 py-1 rounded-full text-xs sm:text-sm font-bold border tabular-nums ${getBadgeStyle(
                      item.status_color
                    )}`}
                  >
                    {isKo ? item.score_or_grade : item.score_or_grade_en}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-white rounded-xl p-4 sm:p-5 border border-slate-200/90 shadow-sm space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-extrabold text-slate-900 inline-flex items-center gap-1.5">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" className="w-4 h-4 text-amber-600 shrink-0">
                <path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z" />
                <path d="M12 9v4" />
                <path d="M12 17h.01" />
              </svg>
              <span>{isKo ? "최근 점검 주의 (89점 이하)" : "Recent Below 90 (B/C/U)"}</span>
            </h2>
            <button
              onClick={() => onSelectTheme("caution")}
              className="text-xs sm:text-sm font-semibold text-amber-800 hover:underline"
            >
              {isKo ? "전체보기 →" : "All →"}
            </button>
          </div>
          <div className="space-y-2.5">
            {stats.recentCaution.map((item, idx) => (
              <div
                key={`caution-${item.id}-${idx}`}
                onClick={() => onSelectItem(item)}
                className="p-3.5 rounded-lg bg-slate-50/70 hover:bg-amber-50/50 border border-slate-100 hover:border-amber-200 transition cursor-pointer flex items-center justify-between gap-2.5"
              >
                <div className="min-w-0">
                  <p className="text-base font-bold text-slate-900 truncate">
                    {isKo ? item.ko_name : item.en_name}
                  </p>
                  <p className="text-xs sm:text-sm text-slate-500 truncate mt-0.5">
                    {isKo ? item.city_ko : item.city} · {item.updated_date}
                  </p>
                </div>
                <div className="flex items-center gap-1.5 shrink-0">
                  {typeof item.google_rating === "number" && (
                    <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-white border border-slate-200/90 text-slate-800 text-xs font-extrabold tabular-nums">
                      <span className="text-amber-500">★</span> {item.google_rating.toFixed(1)}
                    </span>
                  )}
                  <span
                    className={`px-3 py-1 rounded-full text-xs sm:text-sm font-bold border tabular-nums ${getBadgeStyle(
                      item.status_color
                    )}`}
                  >
                    {isKo ? item.score_or_grade : item.score_or_grade_en}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 5. 공공데이터 출처 신뢰도 배너 & 제보 버튼 */}
      <section className="bg-white border border-slate-200/90 rounded-xl p-5 sm:p-6 text-center space-y-3 shadow-sm">
        <p className="text-sm font-bold text-slate-800 inline-flex items-center justify-center gap-1.5">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-4 h-4 text-slate-600 shrink-0">
            <line x1="3" x2="21" y1="22" y2="22" />
            <line x1="6" x2="6" y1="18" y2="11" />
            <line x1="10" x2="10" y1="18" y2="11" />
            <line x1="14" x2="14" y1="18" y2="11" />
            <line x1="18" x2="18" y1="18" y2="11" />
            <polygon points="12 2 20 7 4 7" />
          </svg>
          <span>
            {isKo
              ? "조지아 주정부 보건국(GA DPH) · 귀넷 보건국(GNR) · 농무부(GDA) 공식 기록 연동"
              : "Official GA DPH, Gwinnett Health (GNR) & Dept. of Agriculture (GDA) Records"}
          </span>
        </p>
        <p className="text-xs sm:text-sm text-slate-500 max-w-xl mx-auto leading-relaxed">
          {isKo
            ? `모든 점수와 인허가 정보는 주정부 및 카운티 공식 데이터베이스를 기반으로 제공됩니다. (최근 동기화: ${stats.latestSyncDate})`
            : `All inspection scores and license records are sourced directly from official state and county portals. (Last synced: ${stats.latestSyncDate})`}
        </p>
        <div className="flex flex-wrap items-center justify-center gap-2.5 pt-1">
          <button
            onClick={onBrowseAll}
            className="inline-flex items-center gap-1.5 px-5 py-2.5 rounded-full bg-slate-900 text-white text-sm font-bold hover:bg-slate-800 transition shadow-sm"
          >
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-4 h-4 shrink-0">
              <rect width="8" height="4" x="8" y="2" rx="1" ry="1" />
              <path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2" />
              <path d="M12 11h4" />
              <path d="M12 16h4" />
              <path d="M8 11h.01" />
              <path d="M8 16h.01" />
            </svg>
            <span>
              {isKo
                ? `전체 ${stats.diningTotal.toLocaleString("en-US")}곳 한눈에 보기`
                : `Browse All ${stats.diningTotal.toLocaleString("en-US")} Spots`}
            </span>
          </button>
          <button
            onClick={onOpenReport}
            className="inline-flex items-center gap-1.5 px-5 py-2.5 rounded-full bg-white border border-slate-300 shadow-sm text-sm font-semibold text-slate-700 hover:bg-emerald-50 hover:border-emerald-300 hover:text-emerald-800 transition"
          >
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-4 h-4 text-slate-500 shrink-0">
              <path d="M17 3a2.85 2.83 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5Z" />
              <path d="m15 5 4 4" />
            </svg>
            <span>{isKo ? "신규 식당·정보 제보하기" : "Submit New Place / Edit"}</span>
          </button>
        </div>
      </section>
    </div>
  );
}
