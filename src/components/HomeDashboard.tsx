"use client";

import React from "react";
import { POPULAR_CITIES, getBadgeStyle } from "../lib/infoHelpers";

export type QuickThemeFilter = "all" | "scored" | "perfect" | "gda" | "caution";

interface HomeDashboardProps {
  lang: string;
  stats: {
    diningTotal: number;
    diningScored: number;
    avgScore: number | null;
    perfectCount: number;
    gdaCount: number;
    cautionCount: number;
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

  return (
    <div className="space-y-6">
      {/* 1. 신뢰 요약 지표 바 (4칸 미니 카드) */}
      <section className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
        <button
          onClick={onBrowseAll}
          className="text-left bg-white rounded-2xl p-3.5 border border-slate-200/90 shadow-sm hover:border-slate-300 transition"
        >
          <p className="text-[11px] font-semibold text-slate-500">
            {isKo ? "등록 한인 업소" : "Tracked Spots"}
          </p>
          <p className="text-xl sm:text-2xl font-extrabold text-slate-900 tabular-nums mt-0.5">
            {stats.diningTotal.toLocaleString()}
            <span className="text-xs font-semibold text-slate-400 ml-0.5">
              {isKo ? "곳" : ""}
            </span>
          </p>
          <p className="text-[11px] text-emerald-700 font-medium mt-1">
            {isKo ? `점수 확보 ${stats.diningScored}곳` : `${stats.diningScored} scored`}
          </p>
        </button>

        <button
          onClick={() => onSelectTheme("scored")}
          className="text-left bg-white rounded-2xl p-3.5 border border-slate-200/90 shadow-sm hover:border-emerald-300 transition"
        >
          <p className="text-[11px] font-semibold text-slate-500">
            {isKo ? "전체 평균 위생점수" : "Avg. Health Score"}
          </p>
          <p className="text-xl sm:text-2xl font-extrabold text-emerald-700 tabular-nums mt-0.5">
            {stats.avgScore !== null ? stats.avgScore.toFixed(1) : "-"}
            <span className="text-xs font-semibold text-slate-400 ml-0.5">
              {isKo ? "점" : "pts"}
            </span>
          </p>
          <p className="text-[11px] text-slate-400 font-medium mt-1">
            {isKo ? "100점 만점 기준" : "Out of 100"}
          </p>
        </button>

        <button
          onClick={() => onSelectTheme("perfect")}
          className="text-left bg-white rounded-2xl p-3.5 border border-slate-200/90 shadow-sm hover:border-emerald-300 transition"
        >
          <p className="text-[11px] font-semibold text-slate-500">
            {isKo ? "100점 만점 클린 업소" : "100-Point Clean"}
          </p>
          <p className="text-xl sm:text-2xl font-extrabold text-slate-900 tabular-nums mt-0.5">
            {stats.perfectCount}
            <span className="text-xs font-semibold text-slate-400 ml-0.5">
              {isKo ? "곳" : ""}
            </span>
          </p>
          <p className="text-[11px] text-emerald-700 font-medium mt-1">
            {isKo ? "감점 0건 통과 →" : "Zero violations →"}
          </p>
        </button>

        <button
          onClick={() => onSelectTheme("gda")}
          className="text-left bg-white rounded-2xl p-3.5 border border-slate-200/90 shadow-sm hover:border-indigo-300 transition"
        >
          <p className="text-[11px] font-semibold text-slate-500">
            {isKo ? "농무부(GDA) 인허가" : "GDA Licensed"}
          </p>
          <p className="text-xl sm:text-2xl font-extrabold text-indigo-700 tabular-nums mt-0.5">
            {stats.gdaCount}
            <span className="text-xs font-semibold text-slate-400 ml-0.5">
              {isKo ? "곳" : ""}
            </span>
          </p>
          <p className="text-[11px] text-slate-400 font-medium mt-1">
            {isKo ? "떡집·베이커리·마트 →" : "Bakeries & Markets →"}
          </p>
        </button>
      </section>

      {/* 2. 상황별 빠른 필터 칩 */}
      <section className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-1.5">
          <button
            onClick={() => onSelectTheme("scored")}
            className="px-3 py-1.5 rounded-full bg-white border border-slate-200 text-xs font-bold text-slate-800 hover:bg-emerald-50 hover:border-emerald-300 hover:text-emerald-800 transition shadow-sm"
          >
            {isKo ? "✅ 위생점수 공개 전체" : "✅ All Scored"}
          </button>
          <button
            onClick={() => onSelectTheme("perfect")}
            className="px-3 py-1.5 rounded-full bg-white border border-slate-200 text-xs font-bold text-slate-800 hover:bg-emerald-50 hover:border-emerald-300 hover:text-emerald-800 transition shadow-sm"
          >
            {isKo ? "🏆 100점 만점" : "🏆 100 Score"}
          </button>
          <button
            onClick={() => onSelectTheme("gda")}
            className="px-3 py-1.5 rounded-full bg-white border border-slate-200 text-xs font-bold text-slate-800 hover:bg-indigo-50 hover:border-indigo-300 hover:text-indigo-800 transition shadow-sm"
          >
            {isKo ? "🌾 농무부(GDA) 인증" : "🌾 GDA Licensed"}
          </button>
          <button
            onClick={() => onSelectTheme("caution")}
            className="px-3 py-1.5 rounded-full bg-white border border-slate-200 text-xs font-bold text-slate-800 hover:bg-amber-50 hover:border-amber-300 hover:text-amber-900 transition shadow-sm"
          >
            {isKo
              ? `⚠️ 89점 이하 주의 (${stats.cautionCount})`
              : `⚠️ Below 90 (${stats.cautionCount})`}
          </button>
          {favoritesCount > 0 && (
            <button
              onClick={onSelectFavorites}
              className="px-3 py-1.5 rounded-full bg-amber-50 border border-amber-200 text-amber-900 text-xs font-bold hover:bg-amber-100 transition shadow-sm"
            >
              {isKo ? `★ 내 찜 (${favoritesCount})` : `★ Saved (${favoritesCount})`}
            </button>
          )}
        </div>

        <button
          onClick={onBrowseAll}
          className="text-xs font-bold text-slate-700 hover:text-emerald-700 underline underline-offset-2"
        >
          {isKo
            ? `전체 ${stats.diningTotal.toLocaleString()}곳 목록 보기 →`
            : `Browse all ${stats.diningTotal.toLocaleString()} →`}
        </button>
      </section>
      {/* 3. 주요 한인 생활권 도시 바로가기 */}
      <section className="bg-white rounded-2xl p-4 sm:p-5 border border-slate-200/90 shadow-sm">
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-sm font-extrabold text-slate-900">
            {isKo ? "📍 한인 주요 상권·도시별 조회" : "📍 Browse by Korean Hub City"}
          </h2>
          <span className="text-[11px] text-slate-400">
            {isKo ? "도시 선택 시 즉시 필터링" : "Tap a city to filter"}
          </span>
        </div>
        <div className="flex flex-wrap gap-2">
          {POPULAR_CITIES.map((c) => (
            <button
              key={c.id}
              onClick={() => onSelectCity(c.id)}
              className="px-3.5 py-2 rounded-xl bg-slate-50 border border-slate-200/90 text-xs font-bold text-slate-800 hover:bg-slate-900 hover:text-white hover:border-slate-900 transition"
            >
              {isKo ? `${c.ko} (${c.en})` : c.en}
            </button>
          ))}
        </div>
      </section>

      {/* 4. 오늘의 하이라이트 큐레이션 (2열: 최근 우수 vs 최근 주의) */}
      <section className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="bg-white rounded-2xl p-4 border border-slate-200/90 shadow-sm space-y-2.5">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-extrabold text-slate-900">
              {isKo ? "✨ 최근 점검 우수 (95~100점)" : "✨ Recent Top Scores (95–100)"}
            </h2>
            <button
              onClick={() => onSelectTheme("scored")}
              className="text-[11px] font-semibold text-emerald-700 hover:underline"
            >
              {isKo ? "더보기 →" : "More →"}
            </button>
          </div>
          <div className="space-y-2">
            {stats.recentGood.map((item, idx) => (
              <div
                key={`good-${item.id}-${idx}`}
                onClick={() => onSelectItem(item)}
                className="p-3 rounded-xl bg-slate-50/70 hover:bg-emerald-50/50 border border-slate-100 hover:border-emerald-200 transition cursor-pointer flex items-center justify-between gap-2"
              >
                <div className="min-w-0">
                  <p className="text-sm font-bold text-slate-900 truncate">
                    {isKo ? item.ko_name : item.en_name}
                  </p>
                  <p className="text-[11px] text-slate-500 truncate mt-0.5">
                    {isKo ? item.city_ko : item.city} · {item.updated_date}
                  </p>
                </div>
                <span
                  className={`shrink-0 px-2.5 py-1 rounded-full text-xs font-bold border tabular-nums ${getBadgeStyle(
                    item.status_color
                  )}`}
                >
                  {isKo ? item.score_or_grade : item.score_or_grade_en}
                </span>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-white rounded-2xl p-4 border border-slate-200/90 shadow-sm space-y-2.5">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-extrabold text-slate-900">
              {isKo ? "⚠️ 최근 점검 주의 (89점 이하)" : "⚠️ Recent Below 90 (B/C/U)"}
            </h2>
            <button
              onClick={() => onSelectTheme("caution")}
              className="text-[11px] font-semibold text-amber-800 hover:underline"
            >
              {isKo ? "전체보기 →" : "All →"}
            </button>
          </div>
          <div className="space-y-2">
            {stats.recentCaution.map((item, idx) => (
              <div
                key={`caution-${item.id}-${idx}`}
                onClick={() => onSelectItem(item)}
                className="p-3 rounded-xl bg-slate-50/70 hover:bg-amber-50/50 border border-slate-100 hover:border-amber-200 transition cursor-pointer flex items-center justify-between gap-2"
              >
                <div className="min-w-0">
                  <p className="text-sm font-bold text-slate-900 truncate">
                    {isKo ? item.ko_name : item.en_name}
                  </p>
                  <p className="text-[11px] text-slate-500 truncate mt-0.5">
                    {isKo ? item.city_ko : item.city} · {item.updated_date}
                  </p>
                </div>
                <span
                  className={`shrink-0 px-2.5 py-1 rounded-full text-xs font-bold border tabular-nums ${getBadgeStyle(
                    item.status_color
                  )}`}
                >
                  {isKo ? item.score_or_grade : item.score_or_grade_en}
                </span>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 5. 공공데이터 출처 신뢰도 배너 & 제보 버튼 */}
      <section className="bg-white border border-slate-200/90 rounded-2xl p-5 text-center space-y-2.5 shadow-sm">
        <p className="text-xs font-bold text-slate-800">
          {isKo
            ? "🏛️ 조지아 주정부 보건국(GA DPH) · 귀넷 보건국(GNR) · 농무부(GDA) 공식 기록 연동"
            : "🏛️ Official GA DPH, Gwinnett Health (GNR) & Dept. of Agriculture (GDA) Records"}
        </p>
        <p className="text-[11px] text-slate-500 max-w-xl mx-auto leading-relaxed">
          {isKo
            ? `모든 점수와 인허가 정보는 주정부 및 카운티 공식 데이터베이스를 기반으로 제공됩니다. (최근 동기화: ${stats.latestSyncDate})`
            : `All inspection scores and license records are sourced directly from official state and county portals. (Last synced: ${stats.latestSyncDate})`}
        </p>
        <div className="flex flex-wrap items-center justify-center gap-2 pt-1">
          <button
            onClick={onBrowseAll}
            className="px-4 py-2 rounded-full bg-slate-900 text-white text-xs font-bold hover:bg-slate-800 transition shadow-sm"
          >
            {isKo
              ? `📋 전체 ${stats.diningTotal.toLocaleString()}곳 한눈에 보기`
              : `📋 Browse All ${stats.diningTotal.toLocaleString()} Spots`}
          </button>
          <button
            onClick={onOpenReport}
            className="px-4 py-2 rounded-full bg-white border border-slate-300 shadow-sm text-xs font-semibold text-slate-700 hover:bg-emerald-50 hover:border-emerald-300 hover:text-emerald-800 transition"
          >
            {isKo ? "✍️ 신규 식당·정보 제보하기" : "✍️ Submit New Place / Edit"}
          </button>
        </div>
      </section>
    </div>
  );
}
