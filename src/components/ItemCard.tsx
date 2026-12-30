"use client";

import React from "react";
import Link from "next/link";
import { getBadgeStyle, extractNumericScore, isGdaItem } from "../lib/infoHelpers";

interface ItemCardProps {
  item: any;
  lang: string;
  isFav: boolean;
  onSelect: (item: any) => void;
  onToggleFavorite: (e: React.MouseEvent, id: string) => void;
}

export default function ItemCard({
  item,
  lang,
  isFav,
  onSelect,
  onToggleFavorite,
}: ItemCardProps) {
  const isKo = lang === "ko";
  const dMetrics = isKo ? item.dining_metrics : item.dining_metrics_en;
  const summary = isKo ? item.ai_summary : item.ai_summary_en;
  const badgeText = isKo ? item.score_or_grade : item.score_or_grade_en;
  const currentScore = extractNumericScore(item);
  const gda = isGdaItem(item);
  const prevScore = typeof item.prev_score === "number" ? item.prev_score : null;
  const scoreDiff =
    currentScore !== null && prevScore !== null ? currentScore - prevScore : null;

  const avgScore =
    typeof item.avg_score === "number" ? item.avg_score.toFixed(1) : null;
  const inspCount =
    typeof item.inspection_count === "number" ? item.inspection_count : 0;
  const latestViolation =
    Array.isArray(item.latest_violations_summary) &&
    item.latest_violations_summary.length > 0
      ? item.latest_violations_summary[0]
      : null;

  const mapQuery = encodeURIComponent(
    `${item.en_name || item.ko_name} ${item.address || `${item.city || ""} GA`}`.trim()
  );

  return (
    <div
      onClick={() => onSelect(item)}
      className="bg-white rounded-2xl p-4 sm:p-5 border border-slate-200/90 shadow-sm hover:shadow-md hover:border-slate-300 transition cursor-pointer flex justify-between items-start gap-3"
    >
      <div className="space-y-1.5 min-w-0">
        {/* 상단 메타: 도시 · 카운티 · 허가관할 */}
        <div className="flex flex-wrap items-center gap-1.5 text-xs text-slate-500">
          <span className="font-bold text-slate-700">
            {isKo ? item.city_ko : item.city}
          </span>
          <span>·</span>
          <span>{item.county}</span>
          {gda && (
            <>
              <span>·</span>
              <span className="font-semibold text-indigo-700">
                {isKo ? "농무부(GDA)" : "GA Dept. of Agriculture"}
              </span>
            </>
          )}
          {item.has_recent_fail && (
            <span className="px-1.5 py-0.5 rounded bg-rose-50 border border-rose-200 text-rose-700 text-[10px] font-bold">
              {isKo ? "⚠️ 최근 1년 내 79점 이하 이력" : "⚠️ Prior Score ≤79 (12m)"}
            </span>
          )}
        </div>

        {/* 상호명 */}
        <div>
          <h2 className="text-base sm:text-lg font-extrabold text-slate-900 leading-snug">
            {isKo ? item.ko_name : item.en_name}
          </h2>
          <p className="text-xs text-slate-400">
            {isKo ? item.en_name : item.ko_name}
          </p>
        </div>

        {/* 요약 한줄 / 평균 점수 배지 */}
        <div className="flex flex-wrap items-center gap-1.5 pt-0.5">
          {!gda && avgScore && inspCount >= 2 && (
            <span className="px-2 py-0.5 rounded-md bg-slate-100 text-slate-700 text-[11px] font-semibold tabular-nums">
              {isKo
                ? `📊 평균 ${avgScore}점 (${inspCount}회 누적)`
                : `📊 Avg ${avgScore} (${inspCount} records)`}
            </span>
          )}
          {dMetrics && (
            <span className="px-2 py-0.5 rounded-md bg-emerald-50/80 text-emerald-800 text-[11px] font-medium">
              {dMetrics.history}
            </span>
          )}
        </div>

        {/* 최신 위반 요약 또는 일반 소개 */}
        {latestViolation ? (
          <p className="text-xs text-amber-900 bg-amber-50/70 border border-amber-200/60 rounded-lg px-2.5 py-1.5 line-clamp-1">
            ⚠️ {latestViolation}
          </p>
        ) : summary ? (
          <p className="text-xs sm:text-sm text-slate-600 line-clamp-1">
            {summary.one_line}
          </p>
        ) : null}

        {/* 하단 검사일 및 상세 페이지 안내 */}
        <div className="flex items-center gap-2 text-[11px] text-slate-400 pt-0.5">
          <span>
            {currentScore === null
              ? isKo
                ? "눌러서 상세 인허가 보기"
                : "Tap for license details"
              : isKo
              ? `검사일 ${item.updated_date}`
              : `Inspected ${item.updated_date}`}
          </span>
          <span>·</span>
          <Link
            href={`/restaurants/${item.id}`}
            onClick={(e) => e.stopPropagation()}
            className="font-semibold text-emerald-700 hover:underline"
          >
            {isKo ? "전용 페이지 열기 ↗" : "Full Page ↗"}
          </Link>
        </div>
      </div>

      {/* 우측 등급 배지 & 액션 아이콘 */}
      <div className="flex flex-col items-end gap-2 shrink-0">
        <span
          className={`px-3 py-1 rounded-full text-xs font-extrabold border tabular-nums ${getBadgeStyle(
            item.status_color
          )}`}
        >
          {badgeText}
        </span>

        {scoreDiff !== null && scoreDiff !== 0 && (
          <span
            className={`px-2 py-0.5 rounded-full text-[11px] font-bold border tabular-nums ${
              scoreDiff > 0
                ? "bg-emerald-50 text-emerald-700 border-emerald-200"
                : "bg-rose-50 text-rose-700 border-rose-200"
            }`}
          >
            {scoreDiff > 0 ? `▲ +${scoreDiff}` : `▼ ${scoreDiff}`}
          </span>
        )}

        <div className="flex items-center gap-1.5 mt-1">
          <a
            href={[
              "https://www" + ".google.com",
              "maps",
              "search",
              "?api=1&query=" + mapQuery,
            ].join("/")}
            target="_blank"
            rel="noopener noreferrer"
            onClick={(e) => e.stopPropagation()}
            title={isKo ? "구글 지도에서 보기" : "View on Google Maps"}
            className="w-8 h-8 rounded-full border border-slate-200 bg-slate-50 text-slate-500 hover:bg-emerald-50 hover:border-emerald-300 hover:text-emerald-700 flex items-center justify-center transition"
          >
            <svg
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              className="w-3.5 h-3.5"
            >
              <path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z" />
              <circle cx="12" cy="10" r="3" />
            </svg>
          </a>

          <button
            onClick={(e) => onToggleFavorite(e, item.id)}
            title={
              isFav
                ? isKo
                  ? "즐겨찾기 해제"
                  : "Remove saved"
                : isKo
                ? "즐겨찾기 추가"
                : "Save"
            }
            className={`w-8 h-8 rounded-full border flex items-center justify-center text-base transition ${
              isFav
                ? "bg-amber-50 border-amber-300 text-amber-500"
                : "bg-slate-50 border-slate-200 text-slate-300 hover:text-amber-400"
            }`}
          >
            {isFav ? "★" : "☆"}
          </button>
        </div>
      </div>
    </div>
  );
}
