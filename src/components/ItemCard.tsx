"use client";

import React from "react";
import { getBadgeStyle, getCategoryLabel } from "../lib/infoHelpers";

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
          {isKo
            ? `${dateLabel} ${item.updated_date} · 눌러서 자세히 보기`
            : `${dateLabel} ${item.updated_date} · Click for details`}
        </p>
      </div>

      <div className="flex flex-col items-end gap-2 shrink-0">
        <span className={`px-3 py-1 rounded-full text-xs font-bold border ${getBadgeStyle(item.status_color)}`}>
          {badgeText}
        </span>
        <button
          onClick={(e) => onToggleFavorite(e, item.id)}
          aria-label="Toggle favorite"
          className={`w-8 h-8 rounded-full border flex items-center justify-center text-base transition ${
            isFav
              ? "bg-amber-50 border-amber-300 text-amber-500"
              : "bg-gray-50 border-gray-200 text-gray-300 hover:text-amber-400"
          }`}
        >
          {isFav ? "★" : "☆"}
        </button>
      </div>
    </div>
  );
}
