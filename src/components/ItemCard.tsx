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

  const googleRating =
    typeof item.google_rating === "number" ? item.google_rating : null;
  const googleReviews =
    typeof item.google_review_count === "number" ? item.google_review_count : null;

  const isCleanTop =
    currentScore !== null &&
    currentScore >= 90 &&
    googleRating !== null &&
    googleRating >= 4.3;
  const isRatingGap =
    currentScore !== null &&
    currentScore <= 85 &&
    googleRating !== null &&
    googleRating >= 4.3;

  const violationKeywords: string[] = Array.isArray(item.latest_violations_summary)
    ? item.latest_violations_summary.filter(
        (v: string) =>
          v &&
          !v.includes("지적된 위반 사항이 없습니다") &&
          !v.includes("원본 리포트에서 확인") &&
          !v.startsWith("정기 점검 결과 총")
      )
    : [];

  const exactPlaceName = item.health_exact_name || item.en_name || item.ko_name;
  const mapQuery = encodeURIComponent(
    `${exactPlaceName} ${item.address || `${item.city || ""} GA`}`.trim()
  );
  const baseMapUrl = [
    "https://www" + ".google.com",
    "maps",
    "search",
    "?api=1&query=" + mapQuery,
  ].join("/");
  const mapUrl = item.google_place_id
    ? `${baseMapUrl}&query_place_id=${encodeURIComponent(item.google_place_id)}`
    : baseMapUrl;
    return (
      <div
        onClick={() => onSelect(item)}
        className="bg-white rounded-2xl p-4 sm:p-5 border border-slate-200/90 shadow-sm hover:shadow-md hover:border-slate-300 transition cursor-pointer flex justify-between items-start gap-3"
      >
        <div className="space-y-1.5 min-w-0 flex-1">
          {/* 상단 메타: 도시 · 카운티 · 허가관할 · 교차 검증 배지 · 1년 내 저점 경고 */}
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
            {isCleanTop && (
              <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded bg-emerald-50 border border-emerald-200 text-emerald-800 text-[10px] font-extrabold">
                <span>🏆 {isKo ? "클린 맛집" : "Clean & Top Rated"}</span>
              </span>
            )}
            {isRatingGap && (
              <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded bg-amber-50 border border-amber-300 text-amber-900 text-[10px] font-extrabold">
                <span>⚡ {isKo ? "평점·위생 갭 주의" : "Rating/Score Gap"}</span>
              </span>
            )}
            {item.has_recent_fail && (
              <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded bg-rose-50 border border-rose-200 text-rose-700 text-[10px] font-bold">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" className="w-3 h-3 shrink-0">
                  <circle cx="12" cy="12" r="10" />
                  <line x1="12" x2="12" y1="8" y2="12" />
                  <line x1="12" x2="12.01" y1="16" y2="16" />
                </svg>
                <span>{isKo ? "최근 1년 내 79점↓ 이력" : "Prior Score ≤79 (12m)"}</span>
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
  
          {/* 다회차 평균 위생점수 + 구글 방문자 평점 배지 */}
          <div className="flex flex-wrap items-center gap-1.5 pt-0.5">
            {!gda && currentScore !== null && avgScore && (
              <span
                className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-bold tabular-nums border ${
                  Number(avgScore) >= 95
                    ? "bg-emerald-50/90 text-emerald-800 border-emerald-200/80"
                    : Number(avgScore) >= 90
                    ? "bg-slate-100 text-slate-700 border-slate-200/80"
                    : "bg-amber-50/90 text-amber-800 border-amber-200/80"
                }`}
              >
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-3 h-3 opacity-75 shrink-0">
                  <line x1="18" x2="18" y1="20" y2="10" />
                  <line x1="12" x2="12" y1="20" y2="4" />
                  <line x1="6" x2="6" y1="20" y2="14" />
                </svg>
                <span>
                  {isKo
                    ? `평균 ${avgScore}점 · ${Math.max(1, inspCount)}회 점검`
                    : `Avg ${avgScore} · ${Math.max(1, inspCount)} insp.`}
                </span>
              </span>
            )}
  
            {googleRating !== null && (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-amber-50/95 border border-amber-200/90 text-amber-900 text-[11px] font-extrabold tabular-nums">
                <svg
                  viewBox="0 0 24 24"
                  fill="currentColor"
                  className="w-3 h-3 text-amber-500 shrink-0"
                >
                  <path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z" />
                </svg>
                <span>{googleRating.toFixed(1)}</span>
                {googleReviews !== null && googleReviews > 0 && (
                  <span className="font-semibold text-amber-700/90">
                    ({isKo ? `구글 ${googleReviews.toLocaleString("en-US")}개` : `${googleReviews.toLocaleString("en-US")}`})
                  </span>
                )}
              </span>
            )}
  
            {gda && dMetrics && (
              <span className="px-2 py-0.5 rounded-md bg-indigo-50/70 text-indigo-800 text-[11px] font-medium">
                {dMetrics.history}
              </span>
            )}
          </div>
        {/* 최근 주요 감점 키워드 칩 또는 일반 소개 */}
        {violationKeywords.length > 0 ? (
          <div className="flex flex-wrap items-center gap-1 pt-0.5">
            {violationKeywords.slice(0, 2).map((kw, i) => (
              <span
                key={i}
                className="inline-flex items-center gap-1 text-[11px] text-amber-900 bg-amber-50/80 border border-amber-200/70 rounded-md px-2 py-0.5 max-w-full"
              >
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" className="w-3 h-3 text-amber-600 shrink-0">
                  <path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z" />
                  <path d="M12 9v4" />
                  <path d="M12 17h.01" />
                </svg>
                <span className="truncate">{kw}</span>
              </span>
            ))}
            {violationKeywords.length > 2 && (
              <span className="text-[10px] font-semibold text-slate-400">
                +{violationKeywords.length - 2}
              </span>
            )}
          </div>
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
              ? `최신 점검일 ${item.updated_date}`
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
            href={mapUrl}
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
  