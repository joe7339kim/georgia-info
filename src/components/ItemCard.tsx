"use client";

import React from "react";
import { getBadgeStyle, getCategoryLabel, extractNumericScore } from "../lib/infoHelpers";

interface ItemCardProps {
  item: any;
  lang: string;
  isFav: boolean;
  onSelect: (item: any) => void;
  onToggleFavorite: (e: React.MouseEvent, id: string) => void;
}

export default function ItemCard({ item, lang, isFav, onSelect, onToggleFavorite }: ItemCardProps) {
  const isKo = lang === "ko";
  const metrics = isKo ? item.school_metrics : item.school_metrics_en;
  const dMetrics = isKo ? item.dining_metrics : item.dining_metrics_en;
  const hMetrics = isKo ? item.hospital_metrics : item.hospital_metrics_en;
  const summary = isKo ? item.ai_summary : item.ai_summary_en;
  const badgeText = isKo ? item.score_or_grade : item.score_or_grade_en;
  const dateLabel = item.category === "restaurant" ? (isKo ? "검사일" : "Inspected") : (isKo ? "업데이트" : "Updated");
  const currentScore = item.category === "restaurant" ? extractNumericScore(item) : null;
  const prevScore =
    item.category === "restaurant" && typeof item.prev_score === "number"
      ? item.prev_score
      : null;
  const scoreDiff = currentScore !== null && prevScore !== null ? currentScore - prevScore : null;

  const mapQuery = encodeURIComponent(
    `${item.en_name || item.ko_name} ${item.address || `${item.city || ""} GA`}`.trim()
  );

  const mapTooltip = isKo ? "구글 지도에서 보기" : "View on Google Maps";

  const favTooltip = isFav
    ? isKo
      ? "즐겨찾기 해제"
      : "Remove saved"
    : isKo
    ? "즐겨찾기 추가"
    : "Save";

  return (
    <div
      onClick={() => onSelect(item)}
      className="bg-white rounded-2xl p-4 sm:p-5 border border-gray-200/80 shadow-sm hover:shadow-md transition cursor-pointer flex justify-between items-start gap-3"
    >
      <div className="space-y-1 min-w-0">
        <div className="flex items-center gap-1.5 text-xs text-gray-500">
          <span className="font-medium text-emerald-700">
            {getCategoryLabel(item.category, item.category_label, lang)}
          </span>
          <span>·</span>
          <span>{isKo ? item.city_ko : item.city}</span>
          <span>·</span>
          <span>{item.county}</span>
        </div>

        <h2 className="text-lg font-bold text-gray-900">
          {isKo ? item.ko_name : item.en_name}
        </h2>
        <p className="text-xs text-gray-400">
          {isKo ? item.en_name : item.ko_name}
        </p>

        {metrics && (
          <p className="text-xs font-medium text-blue-700 bg-blue-50/70 inline-block px-2 py-0.5 rounded-md mt-1">
            🏫 {metrics.cluster}
          </p>
        )}
        {dMetrics && (
          <p className="text-xs font-medium text-emerald-800 bg-emerald-50/80 inline-block px-2 py-0.5 rounded-md mt-1">
            📋 {dMetrics.history}
          </p>
        )}
        {hMetrics && (
          <p className="text-xs font-medium text-purple-800 bg-purple-50/80 inline-block px-2 py-0.5 rounded-md mt-1">
            🚨 {hMetrics.emergency}
          </p>
        )}

        {summary && (
          <p className="text-sm text-gray-700 pt-1 line-clamp-2">{summary.one_line}</p>
        )}

        <p className="text-[11px] text-gray-400 pt-1">
          {item.category === "restaurant" && extractNumericScore(item) === null
            ? isKo
              ? "눌러서 자세히 보기"
              : "Click for details"
            : isKo
            ? `${dateLabel} ${item.updated_date} · 눌러서 자세히 보기`
            : `${dateLabel} ${item.updated_date} · Click for details`}
        </p>
      </div>

      <div className="flex flex-col items-end gap-2 shrink-0">
        <span className={`px-3 py-1 rounded-full text-xs font-bold border ${getBadgeStyle(item.status_color)}`}>
          {badgeText}
        </span>
        {scoreDiff !== null && scoreDiff !== 0 && (
          <span
            className={`px-2 py-0.5 rounded-full text-[11px] font-bold border ${
              scoreDiff > 0
                ? "bg-emerald-50 text-emerald-700 border-emerald-200"
                : "bg-rose-50 text-rose-700 border-rose-200"
            }`}
          >
            {scoreDiff > 0 ? `▲ +${scoreDiff}` : `▼ ${scoreDiff}`}
          </span>
        )}

        <div className="flex items-center gap-1.5">
          <div className="relative group">
            <a
              href={
                ["https://www" + ".google.com", "maps", "search", "?api=1&query=" + mapQuery].join("/")
              }
              target="_blank"
              rel="noopener noreferrer"
              onClick={(e) => e.stopPropagation()}
              aria-label={mapTooltip}
              className="w-8 h-8 rounded-full border border-gray-200 bg-gray-50 text-gray-500 hover:bg-emerald-50 hover:border-emerald-300 hover:text-emerald-700 flex items-center justify-center transition"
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
            <span className="pointer-events-none absolute bottom-full right-0 mb-1.5 px-2 py-1 rounded-md bg-gray-900/95 text-white text-[11px] font-medium whitespace-nowrap opacity-0 group-hover:opacity-100 transition-opacity duration-150 shadow-sm z-20">
              {mapTooltip}
            </span>
          </div>

          <div className="relative group">
            <button
              onClick={(e) => onToggleFavorite(e, item.id)}
              aria-label={favTooltip}
              className={`w-8 h-8 rounded-full border flex items-center justify-center text-base transition ${
                isFav
                  ? "bg-amber-50 border-amber-300 text-amber-500"
                  : "bg-gray-50 border-gray-200 text-gray-300 hover:text-amber-400"
              }`}
            >
              {isFav ? "★" : "☆"}
            </button>
            <span className="pointer-events-none absolute bottom-full right-0 mb-1.5 px-2 py-1 rounded-md bg-gray-900/95 text-white text-[11px] font-medium whitespace-nowrap opacity-0 group-hover:opacity-100 transition-opacity duration-150 shadow-sm z-20">
              {favTooltip}
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
