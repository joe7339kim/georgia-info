"use client";

import React from "react";
import { POPULAR_CITIES, getBadgeStyle } from "../lib/infoHelpers";

interface HomeDashboardProps {
  lang: string;
  stats: {
    total: number;
    diningTotal: number;
    diningScored: number;
    hospitalTotal: number;
    schoolTotal: number;
    recentScored: any[];
  };
  favoritesCount: number;
  onSelectCategory: (cat: string) => void;
  onSelectCity: (city: string) => void;
  onSelectScoredDining: () => void;
  onSelectFavorites: () => void;
  onBrowseAll: () => void;
  onSelectItem: (item: any) => void;
  onOpenReport: () => void;
}

export default function HomeDashboard({
  lang,
  stats,
  favoritesCount,
  onSelectCategory,
  onSelectCity,
  onSelectScoredDining,
  onSelectFavorites,
  onBrowseAll,
  onSelectItem,
  onOpenReport,
}: HomeDashboardProps) {
  const isKo = lang === "ko";

  return (
    <div className="space-y-6">
      {/* 1. 카테고리별 바로찾기 */}
      <section>
        <div className="flex items-center justify-between mb-2.5">
          <h2 className="text-sm font-extrabold text-gray-800">
            {isKo ? "📌 카테고리별 바로찾기" : "📌 Browse by Category"}
          </h2>
          <div className="flex items-center gap-2">
            {favoritesCount > 0 && (
              <button
                onClick={onSelectFavorites}
                className="px-2.5 py-1 rounded-full bg-amber-50 border border-amber-200 text-amber-800 text-xs font-semibold hover:bg-amber-100 transition"
              >
                {isKo ? `★ 내 찜 (${favoritesCount})` : `★ Saved (${favoritesCount})`}
              </button>
            )}
            <button
              onClick={onBrowseAll}
              className="text-xs font-bold text-emerald-700 hover:text-emerald-900 underline underline-offset-2"
            >
              {isKo ? `전체 ${stats.total.toLocaleString()}곳 보기 →` : `View all ${stats.total.toLocaleString()} →`}
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <button
            onClick={() => onSelectCategory("restaurant")}
            className="text-left bg-white rounded-2xl p-4 border border-emerald-200/80 shadow-sm hover:shadow-md hover:border-emerald-400 transition group"
          >
            <div className="flex items-center justify-between mb-2">
              <span className="text-2xl">🍽️</span>
              <span className="px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 text-[11px] font-bold">
                {isKo ? `점수 공개 ${stats.diningScored}곳` : `${stats.diningScored} Scored`}
              </span>
            </div>
            <h3 className="text-base font-extrabold text-gray-900 group-hover:text-emerald-800">
              {isKo ? "식당 위생점수" : "Dining Inspections"}
            </h3>
            <p className="text-xs text-gray-500 mt-1 leading-relaxed">
              {isKo
                ? `조지아 한인 식당·카페 ${stats.diningTotal}곳의 공식 보건국 등급 조회`
                : `Official health inspection scores for ${stats.diningTotal} local spots`}
            </p>
          </button>

          <button
            onClick={() => onSelectCategory("hospital")}
            className="text-left bg-white rounded-2xl p-4 border border-purple-200/80 shadow-sm hover:shadow-md hover:border-purple-400 transition group"
          >
            <div className="flex items-center justify-between mb-2">
              <span className="text-2xl">🏥</span>
              <span className="px-2 py-0.5 rounded-full bg-purple-50 text-purple-700 text-[11px] font-bold">
                {isKo ? `총 ${stats.hospitalTotal}곳` : `${stats.hospitalTotal} Clinics`}
              </span>
            </div>
            <h3 className="text-base font-extrabold text-gray-900 group-hover:text-purple-800">
              {isKo ? "한인 병원·의료" : "Korean Clinics & ER"}
            </h3>
            <p className="text-xs text-gray-500 mt-1 leading-relaxed">
              {isKo
                ? "내과 · 치과 · 한의원 · 척추재활 · 종합병원 진료과별 찾기"
                : "Find Korean-speaking doctors, dental, acupuncture & hospitals"}
            </p>
          </button>

          <button
            onClick={() => onSelectCategory("school")}
            className="text-left bg-white rounded-2xl p-4 border border-blue-200/80 shadow-sm hover:shadow-md hover:border-blue-400 transition group"
          >
            <div className="flex items-center justify-between mb-2">
              <span className="text-2xl">🏫</span>
              <span className="px-2 py-0.5 rounded-full bg-blue-50 text-blue-700 text-[11px] font-bold">
                {isKo ? `총 ${stats.schoolTotal}개교` : `${stats.schoolTotal} Schools`}
              </span>
            </div>
            <h3 className="text-base font-extrabold text-gray-900 group-hover:text-blue-800">
              {isKo ? "공립학교·학군" : "Public Schools"}
            </h3>
            <p className="text-xs text-gray-500 mt-1 leading-relaxed">
              {isKo
                ? "귀넷 · 풀턴 · 포사이스 초·중·고 클러스터 및 학업 성취도"
                : "Gwinnett, Fulton & Forsyth school clusters and ratings"}
            </p>
          </button>
        </div>
      </section>

      {/* 2. 주요 한인 생활권 도시 바로가기 */}
      <section className="bg-white rounded-2xl p-4 sm:p-5 border border-gray-200/80 shadow-sm">
        <h2 className="text-sm font-extrabold text-gray-800 mb-3">
          {isKo ? "📍 주요 한인 생활권 도시별 보기" : "📍 Explore by Popular City"}
        </h2>
        <div className="flex flex-wrap gap-2">
          {POPULAR_CITIES.map((c) => (
            <button
              key={c.id}
              onClick={() => onSelectCity(c.id)}
              className="px-3.5 py-2 rounded-xl bg-[#F9F8F4] border border-gray-200 text-xs font-bold text-gray-800 hover:bg-emerald-700 hover:text-white hover:border-emerald-700 transition"
            >
              {isKo ? `${c.ko} (${c.en})` : c.en}
            </button>
          ))}
        </div>
      </section>

      {/* 3. 최근 보건국 위생점수 하이라이트 */}
      {stats.recentScored.length > 0 && (
        <section>
          <div className="flex items-center justify-between mb-2.5">
            <h2 className="text-sm font-extrabold text-gray-800">
              {isKo ? "✨ 최근 위생점수 공개 업소" : "✨ Latest Health Inspection Scores"}
            </h2>
            <button
              onClick={onSelectScoredDining}
              className="text-xs font-semibold text-gray-500 hover:text-emerald-700"
            >
              {isKo ? "점수 공개 전체보기 →" : "All scored →"}
            </button>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            {stats.recentScored.map((item, idx) => (
              <div
                key={`highlight-${item.id}-${idx}`}
                onClick={() => onSelectItem(item)}
                className="bg-white rounded-xl p-3.5 border border-gray-200/80 shadow-sm hover:shadow-md transition cursor-pointer flex items-center justify-between gap-2"
              >
                <div className="min-w-0">
                  <p className="text-[11px] font-medium text-emerald-700">
                    {isKo
                      ? `${item.city_ko} · 검사일 ${item.updated_date}`
                      : `${item.city} · Inspected ${item.updated_date}`}
                  </p>
                  <p className="text-sm font-bold text-gray-900 truncate mt-0.5">
                    {isKo ? item.ko_name : item.en_name}
                  </p>
                  <p className="text-[11px] text-gray-400 truncate">
                    {isKo ? item.en_name : item.ko_name}
                  </p>
                </div>
                <span
                  className={`shrink-0 px-2.5 py-1 rounded-full text-xs font-bold border ${getBadgeStyle(
                    item.status_color
                  )}`}
                >
                  {isKo ? item.score_or_grade : item.score_or_grade_en}
                </span>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* 4. 데이터 신뢰도 배너 & 제보 버튼 */}
      <section className="bg-emerald-50/70 border border-emerald-200/70 rounded-2xl p-4 text-center space-y-2.5">
        <p className="text-xs font-semibold text-emerald-900">
          {isKo
            ? "🏛️ 조지아 주정부 보건국(GA DPH) · 귀넷 보건국(GNR) 공식 데이터 매주 일요일 자동 갱신"
            : "🏛️ Official GA DPH & Gwinnett Health inspection data updated automatically every Sunday"}
        </p>
        <div className="flex flex-wrap items-center justify-center gap-2 pt-0.5">
          <button
            onClick={onBrowseAll}
            className="px-4 py-2 rounded-full bg-gray-900 text-white text-xs font-bold hover:bg-gray-800 transition shadow-sm"
          >
            {isKo
              ? `📋 전체 ${stats.total.toLocaleString()}곳 한눈에 보기`
              : `📋 Browse All ${stats.total.toLocaleString()} Places`}
          </button>
          <button
            onClick={onOpenReport}
            className="px-4 py-2 rounded-full bg-white border border-gray-300 shadow-sm text-xs font-semibold text-gray-700 hover:bg-emerald-50 hover:border-emerald-300 hover:text-emerald-800 transition"
          >
            {isKo ? "✍️ 신규 업소·정보 제보하기" : "✍️ Submit New Place / Feedback"}
          </button>
        </div>
      </section>
    </div>
  );
}
