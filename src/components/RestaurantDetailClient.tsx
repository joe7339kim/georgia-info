"use client";

import React, { useCallback, useState } from "react";
import Link from "next/link";
import LiveInspectionChecker, {
  LiveUpdatePayload,
} from "./LiveInspectionChecker";
import { getBadgeStyle, extractNumericScore } from "../lib/infoHelpers";
import type { InspectionRecord, ViolationDetail } from "../lib/types";

interface RestaurantDetailClientProps {
  item: Record<string, any>;
  initialEntries: InspectionRecord[];
  hasScore: boolean;
  isGda: boolean;
  cleanPermit: string;
  gdaExpiry?: string;
  officialUrl: string;
  mapUrl: string;
  nearbyGood: Array<Record<string, any>>;
}

export default function RestaurantDetailClient({
  item,
  initialEntries,
  hasScore,
  isGda,
  cleanPermit,
  gdaExpiry,
  officialUrl,
  mapUrl,
  nearbyGood,
}: RestaurantDetailClientProps) {
  const [scoreOrGrade, setScoreOrGrade] = useState<string>(
    item.score_or_grade || ""
  );
  const [updatedDate, setUpdatedDate] = useState<string>(
    item.updated_date || ""
  );
  const [expandedEnKeys, setExpandedEnKeys] = useState<Record<string, boolean>>(
    {}
  );
  const [entries, setEntries] = useState<InspectionRecord[]>(() => {
    if (initialEntries && initialEntries.length > 0) return initialEntries;
    const scNum = extractNumericScore(item);
    if ((hasScore || scNum !== null) && scNum !== null && scNum > 0) {
      const grStr =
        String(item.score_or_grade || "").split("/")[1]?.trim() ||
        (scNum >= 90 ? "A" : scNum >= 80 ? "B" : "C");
      return [
        {
          date: item.updated_date || "",
          score: scNum,
          grade: grStr,
          inspection_type: "Routine",
          violation_count: 0,
          summary_ko:
            scNum >= 100
              ? "해당 점검에서 지적된 위반 사항이 없습니다."
              : "세부 감점 조항은 하단 보건국 공식 리포트에서 확인하실 수 있습니다.",
          summary_en:
            scNum >= 100
              ? "No violations cited during this inspection."
              : "Detailed violation notes can be viewed in the official report below.",
          violations: [],
        },
      ];
    }
    return [];
  });

  const toggleEnOriginal = (key: string) => {
    setExpandedEnKeys((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const handleLiveUpdate = useCallback((payload: LiveUpdatePayload) => {
    setScoreOrGrade(payload.score_or_grade);
    setUpdatedDate(payload.updated_date);
    setEntries((prev) => {
      const incoming = payload.latestRecord as unknown as InspectionRecord;
      const filtered = prev.filter((e) => e.date !== incoming.date);
      return [incoming, ...filtered].slice(0, 5);
    });
  }, []);

  const currentNumericScore =
    extractNumericScore({ ...item, score_or_grade: scoreOrGrade }) ??
    extractNumericScore(item);
  const effectiveHasScore = hasScore || currentNumericScore !== null;

  const badgeColor =
    currentNumericScore !== null
      ? currentNumericScore >= 90
        ? "emerald"
        : currentNumericScore >= 80
        ? "amber"
        : "rose"
      : item.status_color;

  const inspCount =
    entries.length > 0
      ? Math.max(
          typeof item.inspection_count === "number" ? item.inspection_count : 0,
          entries.length
        )
      : typeof item.inspection_count === "number"
      ? item.inspection_count
      : 0;

  const avgScore =
    entries.length > 0
      ? (
          entries.reduce((acc, cur) => acc + (Number(cur.score) || 0), 0) /
          entries.length
        ).toFixed(1)
      : typeof item.avg_score === "number"
      ? item.avg_score.toFixed(1)
      : null;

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
  const resolvedMapUrl = item.google_place_id
    ? `${baseMapUrl}&query_place_id=${encodeURIComponent(item.google_place_id)}`
    : mapUrl || baseMapUrl;

  return (

    <main className="max-w-3xl mx-auto px-4 pt-6 space-y-6">
      {/* 실시간 최신 검사 동기화 상태 배너 */}
      {!isGda && (
        <LiveInspectionChecker
          restaurantId={String(item.id)}
          permitNumber={item.permit_number}
          initialUpdatedDate={updatedDate}
          onUpdateDetected={handleLiveUpdate}
        />
      )}

      {/* 1. 업소 기본 정보 & 최신 위생 점수 카드 */}
      <section className="bg-white rounded-2xl p-5 sm:p-6 border border-slate-200/90 shadow-sm space-y-4">
        <div className="space-y-2.5">
          <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-1.5 text-xs sm:text-sm text-slate-500">
                <span className="font-bold text-emerald-700">
                  {item.city_ko} ({item.city})
                </span>
                <span>·</span>
                <span>{item.county} County</span>
              </div>
              <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 mt-1 tracking-tight">
                {item.ko_name}
              </h1>
              <p className="text-sm sm:text-base text-slate-400 mt-0.5">{item.en_name}</p>
            </div>

            <div className="flex sm:flex-col items-center sm:items-end gap-2 shrink-0">
              <span
                className={`px-4 py-1.5 rounded-full text-sm sm:text-base font-extrabold border tabular-nums ${getBadgeStyle(
                  badgeColor
                )}`}
              >
                {scoreOrGrade}
              </span>
              {item.has_recent_fail && (
                <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-rose-50 border border-rose-200 text-rose-700 text-xs font-bold">
                  <svg
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2.2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    className="w-3.5 h-3.5 text-rose-600 shrink-0"
                  >
                    <circle cx="12" cy="12" r="10" />
                    <line x1="12" x2="12" y1="8" y2="12" />
                    <line x1="12" x2="12.01" y1="16" y2="16" />
                  </svg>
                  <span>최근 1년 내 79점 이하 이력</span>
                </span>
              )}
            </div>
          </div>

          {/* 주소 & 전화번호 전체 너비 배치 (줄바꿈 방지) */}
          {(item.address || item.phone) && (
            <div className="space-y-1.5 pt-0.5">
              {item.address && (
                <div>
                  <a
                    href={resolvedMapUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    title="구글 지도에서 보기"
                    className="inline-flex items-center gap-2 text-sm text-slate-600 hover:text-emerald-700 group transition max-w-full"
                  >
                    <span className="w-7 h-7 rounded-full border border-slate-200 bg-slate-50 text-slate-500 group-hover:bg-emerald-50 group-hover:border-emerald-300 group-hover:text-emerald-700 flex items-center justify-center shrink-0 transition">
                      <svg
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        className="w-4 h-4"
                      >
                        <path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z" />
                        <circle cx="12" cy="10" r="3" />
                      </svg>
                    </span>
                    <span className="group-hover:underline underline-offset-2 sm:whitespace-nowrap truncate">
                      {item.address}
                    </span>
                  </a>
                </div>
              )}
              {item.phone && (
                <div>
                  <a
                    href={`tel:${String(item.phone).replace(/[^0-9+]/g, "")}`}
                    title="전화 걸기"
                    className="inline-flex items-center gap-2 text-sm text-slate-600 hover:text-emerald-700 group transition"
                  >
                    <span className="w-7 h-7 rounded-full border border-slate-200 bg-slate-50 text-slate-500 group-hover:bg-emerald-50 group-hover:border-emerald-300 group-hover:text-emerald-700 flex items-center justify-center shrink-0 transition">
                      <svg
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        className="w-4 h-4"
                      >
                        <path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z" />
                      </svg>
                    </span>
                    <span className="group-hover:underline underline-offset-2 tabular-nums">
                      {item.phone}
                    </span>
                  </a>
                </div>
              )}
            </div>
          )}
        </div>

        {effectiveHasScore &&
          (() => {
            const [scNumStr, grStr] = String(scoreOrGrade || "")
              .split("/")
              .map((v) => v.trim());
            const scNum = Number(scNumStr) || 0;
            const gradeLetter =
              grStr || (scNum >= 90 ? "A" : scNum >= 80 ? "B" : "C");
            const gradeBoxCls =
              scNum >= 90
                ? "bg-emerald-600 text-white"
                : scNum >= 80
                ? "bg-amber-500 text-white"
                : "bg-rose-600 text-white";
            const statusLabel =
              scNum >= 95
                ? "매우 우수"
                : scNum >= 90
                ? "우수 (A등급)"
                : scNum >= 80
                ? "양호 (B등급)"
                : "주의 필요";

            const isTopUnparsed =
              entries.length > 0 &&
              entries[0].score < 100 &&
              (!Array.isArray(entries[0].violations) ||
                entries[0].violations.length === 0);

            const latestViolationsCount =
              entries.length > 0 && !isTopUnparsed
                ? typeof entries[0].violation_count === "number"
                  ? entries[0].violation_count
                  : Array.isArray(entries[0].violations)
                  ? entries[0].violations.length
                  : 0
                : null;

            const totalViolationsCount = entries.reduce((sum, e) => {
              const c =
                typeof e.violation_count === "number"
                  ? e.violation_count
                  : Array.isArray(e.violations)
                  ? e.violations.length
                  : 0;
              return sum + c;
            }, 0);

            return (
              <div className="bg-slate-50 border border-slate-200/90 rounded-2xl p-4 sm:p-5 space-y-3">
                <div className="flex items-center justify-between gap-3">
                  <div className="flex items-center gap-4 min-w-0">
                    <div
                      className={`w-15 h-15 sm:w-16 sm:h-16 rounded-2xl flex items-center justify-center text-2xl sm:text-3xl font-black shadow-sm shrink-0 ${gradeBoxCls}`}
                    >
                      {gradeLetter}
                    </div>
                    <div className="min-w-0">
                      <div className="flex items-baseline gap-2 flex-wrap">
                        <span className="text-3xl sm:text-4xl font-black text-slate-900 tabular-nums tracking-tight">
                          {scNum}
                          <span className="text-lg font-bold text-slate-400">
                            /100
                          </span>
                        </span>
                        <span className="text-sm sm:text-base font-extrabold text-emerald-700">
                          · {statusLabel}
                        </span>
                      </div>
                      <p className="text-xs sm:text-sm text-slate-500 mt-1 tabular-nums">
                        최종 점검일: {updatedDate}
                      </p>
                    </div>
                  </div>

                  {latestViolationsCount !== null && (
                    <span className="shrink-0 text-xs font-medium text-slate-500 tabular-nums">
                      최근 위반 {latestViolationsCount}건
                    </span>
                  )}
                </div>

                <div className="pt-2.5 border-t border-slate-200/80 flex flex-wrap items-center justify-between gap-2 text-xs sm:text-sm text-slate-500 tabular-nums">
                  <span>
                    총 {Math.max(1, inspCount)}건의 검사 기록
                    {avgScore && (
                      <>
                        {" · "}
                        <strong className="font-bold text-slate-700">
                          평균 점수: {avgScore}점
                        </strong>
                      </>
                    )}
                  </span>
                  {entries.length > 0 && (
                    <span className="text-xs font-medium text-slate-500">
                      전체 누적 위반 {totalViolationsCount}건
                    </span>
                  )}
                </div>
              </div>
            );
          })()}
        {/* 구글 방문자 평점 & 후기 요약 바 */}
        {typeof item.google_rating === "number" && (
          <div className="flex flex-wrap items-center justify-between gap-2.5 px-4 py-3 rounded-xl bg-white border border-slate-200/90 shadow-2xs">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1 text-base sm:text-lg font-black text-slate-900 tabular-nums">
                <svg
                  viewBox="0 0 24 24"
                  fill="currentColor"
                  className="w-4 h-4 text-amber-500 shrink-0"
                >
                  <path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z" />
                </svg>
                <span>{item.google_rating.toFixed(1)}</span>
              </span>
              <span className="text-xs sm:text-sm font-bold text-slate-700 tabular-nums">
                구글 후기{" "}
                {typeof item.google_review_count === "number"
                  ? `${item.google_review_count.toLocaleString("en-US")}개`
                  : "확인됨"}
              </span>
              {item.google_checked_date && (
                <span className="text-xs text-slate-400 tabular-nums">
                  · {item.google_checked_date} 확인
                </span>
              )}
            </div>
            <a
              href={resolvedMapUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1 text-xs sm:text-sm font-extrabold text-slate-700 hover:text-emerald-700 underline underline-offset-2"
            >
              <span>구글 리뷰 보기 ↗</span>
            </a>
          </div>
        )}
        {typeof item.google_rating === "number" &&
          currentNumericScore !== null &&
          currentNumericScore > 0 && (
            <div
              className={`px-4 py-3 rounded-xl border text-xs sm:text-sm font-bold flex items-center gap-2 ${
                currentNumericScore >= 90 && item.google_rating >= 4.3
                  ? "bg-emerald-50/90 border-emerald-200 text-emerald-900"
                  : currentNumericScore <= 85 && item.google_rating >= 4.3
                  ? "bg-amber-50/90 border-amber-300 text-amber-900"
                  : "bg-slate-50 border-slate-200 text-slate-700"
              }`}
            >
              {currentNumericScore >= 90 && item.google_rating >= 4.3 ? (
                <svg
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2.2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  className="w-4 h-4 text-emerald-600 shrink-0"
                >
                  <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
                  <path d="m9 11 3 3L22 4" />
                </svg>
              ) : currentNumericScore <= 85 && item.google_rating >= 4.3 ? (
                <svg
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2.2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  className="w-4 h-4 text-amber-600 shrink-0"
                >
                  <path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z" />
                  <path d="M12 9v4" />
                  <path d="M12 17h.01" />
                </svg>
              ) : (
                <svg
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  className="w-4 h-4 text-slate-500 shrink-0"
                >
                  <line x1="18" x2="18" y1="20" y2="10" />
                  <line x1="12" x2="12" y1="20" y2="4" />
                  <line x1="6" x2="6" y1="20" y2="14" />
                </svg>
              )}
              <span>
                {currentNumericScore >= 90 && item.google_rating >= 4.3
                  ? "보건국 A등급(90점↑)과 구글 고평점(4.3★↑)을 모두 충족한 클린 맛집입니다."
                  : currentNumericScore <= 85 && item.google_rating >= 4.3
                  ? "구글 평점은 높지만 최근 위생점수가 85점 이하이므로 아래 세부 점검 내역을 확인하세요."
                  : "정부 공식 위생점수와 실제 방문자 구글 평점을 함께 비교할 수 있습니다."}
              </span>
            </div>
          )}

      </section>

      {/* 2. 회차별 검사 이력 & 위반 조항 상세 리스트 */}
      {effectiveHasScore && entries.length > 0 && (
        <section className="space-y-3.5">
          <div className="space-y-1.5">
            <div className="flex items-center justify-between gap-2">
              <h2 className="text-base sm:text-lg font-extrabold text-slate-900 inline-flex items-center gap-1.5 whitespace-nowrap">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-4 h-4 text-slate-500 shrink-0">
                  <rect width="8" height="4" x="8" y="2" rx="1" ry="1" />
                  <path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2" />
                  <path d="M12 11h4" />
                  <path d="M12 16h4" />
                  <path d="M8 11h.01" />
                  <path d="M8 16h.01" />
                </svg>
                <span className="sm:hidden">
                  위생점검 이력/ 검사 내역 상세 (총 {Math.max(1, inspCount)}회)
                </span>
                <span className="hidden sm:inline">
                  공식 위생점검 이력 및 검사 내역 상세 (총 {Math.max(1, inspCount)}회)
                </span>
              </h2>
              <span className="hidden sm:inline text-xs text-slate-400 shrink-0">
                최신순 정렬
              </span>
            </div>

            <p className="text-xs sm:text-sm text-slate-500 leading-relaxed">
              ※ 아래 한국어 내용은 이용 편의를 위한 자동 번역 참고 자료이며, 모든 공식 사실 확인은 각 항목의{" "}
              <strong className="font-semibold text-slate-700">‘영문 원문’</strong> 및 하단{" "}
              <strong className="font-semibold text-slate-700">‘보건국 공식 원본 리포트’</strong>를 기준으로 합니다.
            </p>
          </div>
          {entries.map((entry, idx) => {
            const violations = Array.isArray(entry.violations)
              ? entry.violations
              : [];
            const vCount =
              typeof entry.violation_count === "number"
                ? entry.violation_count
                : violations.length;
            const isUnparsedDeduction =
              entry.score < 100 && violations.length === 0;
            const badgeCls =
              entry.score >= 90
                ? "bg-emerald-50 text-emerald-700 border-emerald-200"
                : entry.score >= 80
                ? "bg-amber-50 text-amber-800 border-amber-200"
                : "bg-rose-50 text-rose-700 border-rose-200";

            return (
              <div
                key={`${entry.date}-${entry.score}-${idx}`}
                className="bg-white rounded-2xl border border-slate-200/90 shadow-sm p-4 sm:p-5 space-y-3"
              >
                <div className="px-3.5 sm:px-5 py-3.5 bg-slate-50/70 border-b border-slate-100 flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2.5 sm:gap-3 min-w-0">
                    <span
                      className={`px-2.5 sm:px-3 py-1 rounded-lg text-xs sm:text-sm font-extrabold border tabular-nums whitespace-nowrap shrink-0 ${badgeCls}`}
                    >
                      {entry.grade} / {entry.score}
                    </span>
                    <div className="min-w-0">
                      <p className="text-sm sm:text-base font-extrabold text-slate-900 tabular-nums whitespace-nowrap">
                        {entry.date}
                      </p>
                      <p className="text-xs text-slate-500 whitespace-nowrap">
                        {entry.inspection_type === "Follow-Up" ? (
                          <>
                            재점검
                            <span className="hidden sm:inline"> (Follow-Up)</span>
                          </>
                        ) : (
                          <>
                            정기 위생점검
                            <span className="hidden sm:inline"> (Routine Inspection)</span>
                          </>
                        )}
                      </p>
                    </div>
                  </div>

                  <span
                    className={`px-2.5 sm:px-3 py-1 rounded-full text-xs font-bold whitespace-nowrap shrink-0 ${
                      vCount > 0
                        ? "bg-amber-50 text-amber-800 border border-amber-200/80"
                        : isUnparsedDeduction
                        ? "bg-slate-100 text-slate-600 border border-slate-200"
                        : "bg-emerald-50 text-emerald-700 border border-emerald-200/80"
                    }`}
                  >
                    {isUnparsedDeduction
                      ? "세부내역 미수집"
                      : `위반·시정 ${vCount}건`}
                  </span>
                </div>


                {entry.summary_ko && (
                  <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
                    <span className="sm:hidden">
                      {entry.summary_ko.replace(
                        "사항이 기록되었습니다.",
                        "사항 기록"
                      )}
                    </span>
                    <span className="hidden sm:inline">{entry.summary_ko}</span>
                  </p>
                )}

                {violations.length > 0 && (
                  <div className="space-y-2.5">
                    {violations.map((v, vIdx) => {
                      if (typeof v === "string") {
                        return (
                          <div
                            key={vIdx}
                            className="p-3.5 rounded-xl bg-slate-50 border border-slate-200/80 text-sm text-slate-700"
                          >
                            {v}
                          </div>
                        );
                      }
                      const vd = v as ViolationDetail;
                      const toggleKey = `${idx}-${vIdx}`;
                      const showEn = Boolean(expandedEnKeys[toggleKey]);
                      return (
                        <div
                          key={vIdx}
                          className="p-4 rounded-xl bg-slate-50/80 border border-slate-200/90 space-y-2"
                        >
                          <div className="flex items-start justify-between gap-2">
                            <p className="text-sm sm:text-base font-bold text-slate-900">
                              {vd.title_ko}
                            </p>
                            <div className="flex items-center gap-1 shrink-0">
                              {vd.is_critical && (
                                <span className="px-2 py-0.5 rounded bg-rose-50 border border-rose-200 text-rose-700 text-xs font-bold">
                                  위험 항목
                                </span>
                              )}
                              {vd.points_deducted > 0 && (
                                <span className="px-2 py-0.5 rounded bg-white border border-slate-200 text-slate-700 text-xs font-bold tabular-nums">
                                  -{vd.points_deducted}점
                                </span>
                              )}
                            </div>
                          </div>

                          {vd.comment_ko && (
                            <p className="text-sm sm:text-[15px] text-slate-700 whitespace-pre-line leading-relaxed">
                              {vd.comment_ko}
                            </p>
                          )}

                          {showEn && vd.comment_en && (
                            <div className="mt-1.5 p-3 rounded-lg bg-white border border-slate-200/90 text-xs sm:text-sm text-slate-600 whitespace-pre-line leading-relaxed">
                              <p className="text-[11px] font-bold text-slate-400 uppercase mb-1">
                                Official English Record
                              </p>
                              {vd.comment_en}
                            </div>
                          )}

                          <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                            {vd.code ? (
                              <p className="text-xs font-mono text-slate-400">
                                조항 코드: {vd.code}
                              </p>
                            ) : (
                              <span />
                            )}
                            {vd.comment_en && (
                              <button
                                type="button"
                                onClick={() => toggleEnOriginal(toggleKey)}
                                className="inline-flex items-center gap-1 text-xs font-semibold text-emerald-700 hover:text-emerald-800 hover:underline py-0.5"
                              >
                                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-3.5 h-3.5 shrink-0">
                                  <circle cx="12" cy="12" r="10" />
                                  <path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20" />
                                  <path d="M2 12h20" />
                                </svg>
                                <span>
                                  {showEn
                                    ? "영문 원문 접기 ▲"
                                    : "영문 원문 보기 ▼"}
                                </span>
                              </button>
                            )}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            );
          })}
        </section>
      )}
      {/* 농무부(GDA) 전용 안내 */}
      {!effectiveHasScore && isGda && (
        <section className="bg-indigo-50/70 border border-indigo-200/80 rounded-2xl p-5 space-y-2">
          <h2 className="text-base font-extrabold text-indigo-950 inline-flex items-center gap-1.5">
            <svg
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              className="w-4 h-4 text-indigo-700 shrink-0"
            >
              <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10" />
              <path d="m9 12 2 2 4-4" />
            </svg>
            <span>조지아주 농무부(GDA) 정식 식품영업 허가 업소</span>
          </h2>
          {cleanPermit && (
            <p className="text-sm font-bold text-indigo-800">
              허가번호: #{cleanPermit}{" "}
              {gdaExpiry ? `· 유효기간: ${gdaExpiry}` : ""}
            </p>
          )}
          <p className="text-sm text-indigo-900/90 leading-relaxed">
            떡집·베이커리·반찬·정육·마트 등은 일반 식당 보건국(DPH) 숫자 점수제
            대신 조지아 농무부(GDA) 식품안전국 관할로 정기 위생점검을 받습니다.
          </p>
        </section>
      )}

      {/* 2-1. 공식 데이터 출처 (KrudAlert Source 스타일 하이브리드 블록) */}
      <section className="bg-white rounded-2xl p-5 border border-slate-200/90 shadow-sm space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-base font-extrabold text-slate-900 inline-flex items-center gap-1.5">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-4 h-4 text-slate-500 shrink-0">
              <line x1="3" x2="21" y1="22" y2="22" />
              <line x1="6" x2="6" y1="18" y2="11" />
              <line x1="10" x2="10" y1="18" y2="11" />
              <line x1="14" x2="14" y1="18" y2="11" />
              <line x1="18" x2="18" y1="18" y2="11" />
              <polygon points="12 2 20 7 4 7" />
            </svg>
            <span>공식 데이터 출처 (Source)</span>
          </h3>
          {cleanPermit && (
            <span className="text-xs sm:text-sm font-mono font-semibold text-slate-600 bg-slate-100 px-2.5 py-0.5 rounded-md">
              Permit #{cleanPermit}
            </span>
          )}
        </div>
        <p className="text-sm text-slate-600 leading-relaxed">
          {isGda
            ? "본 인허가 기록은 조지아주 농무부(Georgia Department of Agriculture) 식품안전국 공식 데이터베이스에서 발행되었습니다."
            : item.county === "Gwinnett"
            ? "본 위생점검 기록은 조지아주 귀넷·뉴턴·록데일 보건국(GNR Public Health) 공식 포털에서 발행되었습니다."
            : "본 위생점검 기록은 조지아주 보건국(Georgia Department of Public Health) 관할 카운티 보건소에서 발행되었습니다."}
        </p>
        <p className="text-xs sm:text-sm text-slate-400">
          조지아 위생등급 기준: A (90~100점) · B (80~89점) · C (70~79점) · U (70점 미만)
        </p>
        <div className="pt-1">
          <a
            href={officialUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-emerald-700 text-white text-sm font-bold hover:bg-emerald-800 transition"
          >
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-4 h-4 shrink-0">
              <line x1="3" x2="21" y1="22" y2="22" />
              <line x1="6" x2="6" y1="18" y2="11" />
              <line x1="10" x2="10" y1="18" y2="11" />
              <line x1="14" x2="14" y1="18" y2="11" />
              <line x1="18" x2="18" y1="18" y2="11" />
              <polygon points="12 2 20 7 4 7" />
            </svg>
            <span>
              {isGda
                ? "농무부(GDA) 공식 라이선스 원문 조회 ↗"
                : "보건국 공식 원본 리포트 열기 ↗"}
            </span>
          </a>
        </div>
      </section>

      {/* 3. 같은 도시 인근 A등급 우수 한인 업소 추천 */}
      {nearbyGood.length > 0 && (
        <section className="space-y-3">
          <h2 className="text-base sm:text-lg font-extrabold text-slate-900">
            ✨ {item.city_ko} 인근 A등급(90점 이상) 한인 업소
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {nearbyGood.map((nb) => (
              <Link
                key={nb.id}
                href={`/restaurants/${nb.id}`}
                className="bg-white rounded-xl p-4 border border-slate-200/90 shadow-sm hover:border-emerald-300 transition flex items-center justify-between gap-2"
              >
                <div className="min-w-0">
                  <p className="text-base font-bold text-slate-900 truncate">
                    {nb.ko_name}
                  </p>
                  <p className="text-xs sm:text-sm text-slate-500 truncate mt-0.5">
                    {nb.address}
                  </p>
                </div>
                <span
                  className={`shrink-0 px-3 py-1 rounded-full text-xs sm:text-sm font-bold border tabular-nums ${getBadgeStyle(
                    nb.status_color
                  )}`}
                >
                  {nb.score_or_grade}
                </span>
              </Link>
            ))}
          </div>
        </section>
      )}

      {/* 4. 공공데이터 출처 및 면책 조항 */}
      <footer className="bg-white rounded-2xl p-4 sm:p-5 border border-slate-200/80 text-xs text-slate-500 leading-relaxed space-y-1.5">
        <p className="font-bold text-slate-700 text-sm">공공데이터 출처 및 면책 고지</p>
        <p>
          본 페이지의 위생점수 및 인허가 정보는 조지아주 공중보건국(GA DPH·GNR) 및
          조지아 농무부(GDA)가 공개한 공식 기록을 바탕으로 제공되며, 특정 점검
          시점의 상태를 반영하며 현재 상황을 정확하게 나타내지 않을 수 있습니다. 
          한국어 요약 및 위반 조항 번역은 이용자 편의를 위한 자동 번역 참고 자료로, 
          번역 과정의 표현 차이나 오역에 대해 법적 효력을 갖지 않으며 모든 공식 사실 
          확인은 각 항목의 ‘영문 원문’ 및 ‘보건국 공식 원본 리포트’를 
          기준으로 합니다. 본 사이트는 독립적인 앱이며 해당 정부 기관 또는 기타 정부 기관이나  
          개별 업소와 공식 제휴·보증·승인 또는 운영 관계가 아닙니다.
        </p>
      </footer>
    </main>
  );
}
