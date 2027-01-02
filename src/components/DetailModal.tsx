"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { getBadgeStyle, isGdaItem } from "../lib/infoHelpers";
import { inspectionHistory } from "../../data";
import type { InspectionRecord, ViolationDetail } from "../lib/types";
import LiveInspectionChecker, {
  LiveUpdatePayload,
} from "./LiveInspectionChecker";

const historyMap = inspectionHistory as Record<string, InspectionRecord[]>;

interface DetailModalProps {
  item: any;
  lang: string;
  isFav: boolean;
  onClose: () => void;
  onToggleFavorite: (e: React.MouseEvent, id: string) => void;
  onCopyAddress: (address: string) => void;
  onShareItem: (item: any) => void;
  onOpenReport: (item: any) => void;
}

export default function DetailModal({
  item,
  lang,
  isFav,
  onClose,
  onToggleFavorite,
  onCopyAddress,
  onShareItem,
  onOpenReport,
}: DetailModalProps) {
  const [openIdx, setOpenIdx] = useState<number>(-1);
  const [expandedEnKeys, setExpandedEnKeys] = useState<Record<string, boolean>>(
    {}
  );

  const initialEntries = item ? historyMap[item.id] || [] : [];
  const [liveScoreGrade, setLiveScoreGrade] = useState<string>(
    item?.score_or_grade || ""
  );
  const [liveScoreGradeEn, setLiveScoreGradeEn] = useState<string>(
    item?.score_or_grade_en || item?.score_or_grade || ""
  );
  const [liveUpdatedDate, setLiveUpdatedDate] = useState<string>(
    item?.updated_date || ""
  );
  const [liveEntries, setLiveEntries] =
    useState<InspectionRecord[]>(initialEntries);

  useEffect(() => {
    if (!item) return;
    setOpenIdx(-1);
    setExpandedEnKeys({});
    setLiveScoreGrade(item.score_or_grade || "");
    setLiveScoreGradeEn(item.score_or_grade_en || item.score_or_grade || "");
    setLiveUpdatedDate(item.updated_date || "");
    setLiveEntries(historyMap[item.id] || []);
  }, [item]);

  const toggleEnOriginal = (key: string) => {
    setExpandedEnKeys((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const handleLiveUpdate = useCallback((payload: LiveUpdatePayload) => {
    setLiveScoreGrade(payload.score_or_grade);
    setLiveScoreGradeEn(payload.score_or_grade);
    setLiveUpdatedDate(payload.updated_date);
    setOpenIdx(-1);
    setLiveEntries((prev) => {
      const incoming = payload.latestRecord as unknown as InspectionRecord;
      const filtered = prev.filter((e) => e.date !== incoming.date);
      return [incoming, ...filtered].slice(0, 5);
    });
  }, []);

  if (!item) return null;
  const isKo = lang === "ko";
  const s = isKo ? item.ai_summary : item.ai_summary_en;
  const bText = isKo ? liveScoreGrade : liveScoreGradeEn;
  const hasScore = /\d{2,3}/.test(String(liveScoreGrade || ""));
  const isGda = isGdaItem(item);

  const [rawGdaNum, gdaExpiry] = String(item.permit_number || "").split("|");
  const cleanPermit = String(rawGdaNum || "")
    .replace(/^GDA-/i, "")
    .trim();

  const parsedScoreNum = Number(String(liveScoreGrade).split("/")[0]?.trim());
  const parsedGradeStr =
    String(liveScoreGrade).split("/")[1]?.trim() ||
    (parsedScoreNum >= 90 ? "A" : parsedScoreNum >= 80 ? "B" : "C");

  const entries: InspectionRecord[] =
    liveEntries.length > 0
      ? liveEntries
      : hasScore && !Number.isNaN(parsedScoreNum) && parsedScoreNum > 0
      ? [
          {
            date: liveUpdatedDate || item.updated_date || "",
            score: parsedScoreNum,
            grade: parsedGradeStr,
            inspection_type: "Routine",
            violation_count: 0,
            summary_ko:
              parsedScoreNum >= 100
                ? "해당 점검에서 지적된 위반 사항이 없습니다."
                : "세부 감점 조항은 하단 보건국 원본 리포트에서 확인하실 수 있습니다.",
            summary_en:
              parsedScoreNum >= 100
                ? "No violations cited during this inspection."
                : "Detailed violation notes can be viewed in the official report below.",
            violations: [],
          },
        ]
      : [];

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

  const currentScoreNum = Number(String(liveScoreGrade).split("/")[0]?.trim());
  const badgeColor =
    !Number.isNaN(currentScoreNum) && currentScoreNum > 0
      ? currentScoreNum >= 90
        ? "emerald"
        : currentScoreNum >= 80
        ? "amber"
        : "rose"
      : item.status_color;

  const officialUrl =
    (item.report_url && !item.report_url.includes("LicenseSearch")
      ? item.report_url
      : "") ||
    (isGda
      ? ["https://agr" + ".georgia.gov", "search-licenses"].join("/")
      : item.county === "Gwinnett"
      ? ["https://inspections" + ".myhealthdepartment.com", "gwinnett-ga"].join("/")
      : ["https://ga.healthinspections" + ".us", "stateofgeorgia", ""].join("/"));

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
      onClick={onClose}
      className="fixed inset-0 bg-slate-950/50 backdrop-blur-[1px] flex items-center justify-center p-3 sm:p-4 z-50"
    >
      <div
        onClick={(e) => e.stopPropagation()}
        className="bg-white rounded-xl max-w-xl w-full shadow-2xl border border-slate-200 flex flex-col max-h-[88vh] overflow-hidden"
      >
        {/* 모달 헤더 */}
        <div className="p-4 sm:p-5 border-b border-slate-100 shrink-0 space-y-2.5">
          <div className="flex justify-between items-start gap-3">
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-1.5 text-xs sm:text-sm text-slate-500">
                <span className="font-bold text-emerald-700">
                  {isKo ? item.city_ko : item.city} ({item.county})
                </span>
              </div>
              <h3 className="text-xl sm:text-2xl font-extrabold text-slate-900 mt-0.5 leading-snug">
                {isKo ? item.ko_name : item.en_name}
              </h3>
              <p className="text-xs sm:text-sm text-slate-400">
                {isKo ? item.en_name : item.ko_name}
              </p>
            </div>

            <div className="flex items-center gap-1.5 sm:gap-2 shrink-0">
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
                className={`w-9 h-9 rounded-full border flex items-center justify-center text-lg transition ${
                  isFav
                    ? "bg-amber-50 border-amber-300 text-amber-500"
                    : "bg-slate-50 border-slate-200 text-slate-400 hover:text-amber-500"
                }`}
              >
                {isFav ? "★" : "☆"}
              </button>
              <span
                className={`px-3 sm:px-3.5 py-1.5 rounded-full text-xs sm:text-sm font-extrabold border tabular-nums ${getBadgeStyle(
                  badgeColor
                )}`}
              >
                {bText}
              </span>
              <button
                onClick={onClose}
                aria-label="Close modal"
                className="w-9 h-9 rounded-full bg-slate-100 hover:bg-slate-200 text-slate-600 flex items-center justify-center text-sm font-bold transition"
              >
                ✕
              </button>
            </div>

          </div>

          {/* 주소 & 전화번호 전체 너비 배치 (줄바꿈 방지) */}
          {(item.address || item.phone) && (
            <div className="space-y-1.5 pt-0.5">
              {item.address && (
                <div>
                  <a
                    href={mapUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    title={isKo ? "구글 지도에서 보기" : "View on Google Maps"}
                    className="inline-flex items-center gap-1.5 text-xs sm:text-sm text-slate-600 hover:text-emerald-700 group transition max-w-full"
                  >
                    <span className="w-6 h-6 rounded-full border border-slate-200 bg-slate-50 text-slate-500 group-hover:bg-emerald-50 group-hover:border-emerald-300 group-hover:text-emerald-700 flex items-center justify-center shrink-0 transition">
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
                    title={isKo ? "전화 걸기" : "Call"}
                    className="inline-flex items-center gap-1.5 text-xs sm:text-sm text-slate-600 hover:text-emerald-700 group transition"
                  >
                    <span className="w-6 h-6 rounded-full border border-slate-200 bg-slate-50 text-slate-500 group-hover:bg-emerald-50 group-hover:border-emerald-300 group-hover:text-emerald-700 flex items-center justify-center shrink-0 transition">
                      <svg
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        className="w-3.5 h-3.5"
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

        <div className="p-4 sm:p-5 overflow-y-auto flex-1 space-y-4">
          {/* 백그라운드 최신 검사 체크 배너 */}
          {!isGda && (
            <LiveInspectionChecker
              restaurantId={String(item.id)}
              permitNumber={item.permit_number}
              initialUpdatedDate={liveUpdatedDate}
              onUpdateDetected={handleLiveUpdate}
              compact
            />
          )}

          {/* 상단 핵심 통계 요약 카드 */}
          {hasScore &&
            (() => {
              const [scNumStr, grStr] = String(liveScoreGrade || "")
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
              const statusLabel = isKo
                ? scNum >= 95
                  ? "매우 우수"
                  : scNum >= 90
                  ? "우수 (A등급)"
                  : scNum >= 80
                  ? "양호 (B등급)"
                  : "주의 필요"
                : scNum >= 90
                ? "Excellent"
                : scNum >= 80
                ? "Satisfactory"
                : "Needs Improvement";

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
                <div className="bg-slate-50 border border-slate-200/90 rounded-xl p-4 space-y-3">
                  <div className="flex items-center justify-between gap-3">
                    <div className="flex items-center gap-3.5 min-w-0">
                      <div
                        className={`w-14 h-14 sm:w-15 sm:h-15 rounded-xl flex items-center justify-center text-2xl sm:text-3xl font-black shadow-sm shrink-0 ${gradeBoxCls}`}
                      >
                        {gradeLetter}
                      </div>
                      <div className="min-w-0">
                        <div className="flex items-baseline gap-1.5 flex-wrap">
                          <span className="text-3xl sm:text-4xl font-black text-slate-900 tabular-nums tracking-tight">
                            {scNum}
                            <span className="text-base sm:text-lg font-bold text-slate-400">
                              /100
                            </span>
                          </span>
                          <span className="text-sm font-extrabold text-emerald-700">
                            · {statusLabel}
                          </span>
                        </div>
                        <p className="text-xs sm:text-sm text-slate-500 mt-0.5 tabular-nums">
                          {isKo
                            ? `최종 점검일: ${liveUpdatedDate}`
                            : `Last Inspected: ${liveUpdatedDate}`}
                        </p>
                      </div>
                    </div>

                    {latestViolationsCount !== null && (
                      <span className="shrink-0 text-xs font-medium text-slate-500 tabular-nums">
                        {isKo
                          ? `최근 위반 ${latestViolationsCount}건`
                          : `Latest ${latestViolationsCount} violation${
                              latestViolationsCount === 1 ? "" : "s"
                            }`}
                      </span>
                    )}
                  </div>

                  <div className="pt-2.5 border-t border-slate-200/80 flex flex-wrap items-center justify-between gap-2 text-xs sm:text-sm text-slate-500 tabular-nums">
                    <span>
                      {isKo
                        ? `총 ${Math.max(1, inspCount)}건의 검사 기록`
                        : `${Math.max(1, inspCount)} total inspection(s)`}
                      {avgScore && (
                        <>
                          {" · "}
                          <strong className="font-bold text-slate-700">
                            {isKo
                              ? `평균 점수: ${avgScore}점`
                              : `Avg: ${avgScore} pts`}
                          </strong>
                        </>
                      )}
                    </span>
                    {entries.length > 0 && (
                      <span className="text-xs font-medium text-slate-500">
                        {isKo
                          ? `전체 누적 위반 ${totalViolationsCount}건`
                          : `Total ${totalViolationsCount} violation(s)`}
                      </span>
                    )}
                  </div>
                </div>
              );
            })()}
          {typeof item.google_rating === "number" && (
            <div className="flex flex-wrap items-center justify-between gap-2 px-3.5 py-2.5 rounded-lg bg-white border border-slate-200/90 shadow-2xs">
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="inline-flex items-center gap-1 text-base font-black text-slate-900 tabular-nums">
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
                  {isKo
                    ? `구글 후기 ${(item.google_review_count ?? 0).toLocaleString("en-US")}개`
                    : `${(item.google_review_count ?? 0).toLocaleString("en-US")} Google reviews`}
                </span>
                {item.google_checked_date && (
                  <span className="text-xs text-slate-400 tabular-nums">
                    · {item.google_checked_date} {isKo ? "확인" : "checked"}
                  </span>
                )}
              </div>
              <a
                href={mapUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="text-xs sm:text-sm font-extrabold text-slate-700 hover:text-emerald-700 underline underline-offset-2"
              >
                {isKo ? "구글 리뷰 보기 ↗" : "Google Reviews ↗"}
              </a>
            </div>
          )}  

          {typeof item.google_rating === "number" &&
            !Number.isNaN(currentScoreNum) &&
            currentScoreNum > 0 && (
              <div
                className={`px-3.5 py-2.5 rounded-lg border text-xs font-bold flex items-center gap-2 ${
                  currentScoreNum >= 90 && item.google_rating >= 4.3
                    ? "bg-emerald-50/90 border-emerald-200 text-emerald-900"
                    : currentScoreNum <= 85 && item.google_rating >= 4.3
                    ? "bg-amber-50/90 border-amber-300 text-amber-900"
                    : "bg-slate-50 border-slate-200 text-slate-700"
                }`}
              >
                {currentScoreNum >= 90 && item.google_rating >= 4.3 ? (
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
                ) : currentScoreNum <= 85 && item.google_rating >= 4.3 ? (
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
                  {currentScoreNum >= 90 && item.google_rating >= 4.3
                    ? isKo
                      ? "보건국 A등급(90점↑)과 구글 고평점(4.3★↑)을 모두 충족한 클린 맛집입니다."
                      : "Verified Clean & Top Rated: Meets both Grade A (90+) and Google 4.3★+."
                    : currentScoreNum <= 85 && item.google_rating >= 4.3
                    ? isKo
                      ? "구글 평점은 높지만 최근 위생점수 85점 이하로 아래의 세부 점검 내역을 확인하세요."
                      : "High Google rating, but recent health score is ≤85. Check inspection details below."
                    : isKo
                    ? "정부 공식 위생점수와 실제 방문자 구글 평점을 함께 비교할 수 있습니다."
                    : "Compare official health inspection scores alongside Google visitor ratings."}
                </span>
              </div>
            )}

          {/* 회차별 검사 이력 & 위반 조항 아코디언 */}
          {hasScore && entries.length > 0 && (
            <div className="space-y-2.5">
              <div className="flex items-center justify-between">
                <p className="text-sm font-extrabold text-slate-900 inline-flex items-center gap-1.5">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-4 h-4 text-slate-500 shrink-0">
                    <rect width="8" height="4" x="8" y="2" rx="1" ry="1" />
                    <path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2" />
                    <path d="M12 11h4" />
                    <path d="M12 16h4" />
                    <path d="M8 11h.01" />
                    <path d="M8 16h.01" />
                  </svg>
                  <span>
                    {isKo
                      ? " 검사 내역 상세"
                      : " Inspection History & Violations"}
                  </span>
                </p>
                <span className="text-xs text-slate-400">
                  {isKo
                    ? "항목을 눌러 상세 내용 확인"
                    : "Tap an entry to expand"}
                </span>
              </div>

              <div className="space-y-2.5">
                {entries.slice(0, 5).map((entry, idx) => {
                  const isOpen = openIdx === idx;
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
                      className="rounded-lg border border-slate-200/90 bg-white overflow-hidden"
                    >
                      <button
                        type="button"
                        onClick={() => setOpenIdx(isOpen ? -1 : idx)}
                        className="w-full px-3 sm:px-4 py-3 flex items-center justify-between gap-2 text-left hover:bg-slate-50 transition"
                      >
                        <div className="flex items-center gap-2 sm:gap-2.5 min-w-0">
                          <span
                            className={`px-2 sm:px-2.5 py-0.5 rounded-lg text-xs sm:text-sm font-extrabold border tabular-nums whitespace-nowrap shrink-0 ${badgeCls}`}
                          >
                            {entry.grade} / {entry.score}
                          </span>
                          <p className="text-xs sm:text-sm font-bold text-slate-800 tabular-nums whitespace-nowrap truncate">
                            {entry.date}
                            {entry.inspection_type && (
                              <span className="ml-1 sm:ml-1.5 font-normal text-[11px] sm:text-xs text-slate-400">
                                ·{" "}
                                {entry.inspection_type === "Follow-Up"
                                  ? isKo
                                    ? "재검"
                                    : "Follow-Up"
                                  : isKo
                                  ? "정기점검"
                                  : "Routine"}
                              </span>
                            )}
                          </p>
                        </div>

                        <div className="flex items-center gap-1.5 sm:gap-2 shrink-0">
                          <span
                            className={`px-2 sm:px-2.5 py-0.5 rounded-full text-[11px] sm:text-xs font-semibold whitespace-nowrap ${
                              vCount > 0
                                ? "bg-amber-50 text-amber-800 border border-amber-200/80"
                                : isUnparsedDeduction
                                ? "bg-slate-100 text-slate-600 border border-slate-200"
                                : "bg-slate-100 text-slate-500"
                            }`}
                          >
                            {isUnparsedDeduction
                              ? isKo
                                ? "세부내역 미수집"
                                : "Details pending"
                              : isKo
                              ? `위반 ${vCount}건`
                              : `${vCount} violation${vCount === 1 ? "" : "s"}`}
                          </span>
                          <span className="text-xs text-slate-400">
                            {isOpen ? "▲" : "▼"}
                          </span>
                        </div>
                      </button>

                      {isOpen && (
                        <div className="px-4 pb-3.5 pt-1.5 border-t border-slate-100 bg-slate-50/50 space-y-2.5 text-sm">
                          {(() => {
                            const resolvedSummaryKo =
                              entry.summary_ko ||
                              (entry.score >= 100 && violations.length === 0
                                ? "해당 점검에서 지적된 위반 사항이 없습니다."
                                : "");
                            const resolvedSummaryEn =
                              entry.summary_en ||
                              (entry.score >= 100 && violations.length === 0
                                ? "No violations cited during this inspection."
                                : "");
                            const textToShow = isKo
                              ? resolvedSummaryKo
                              : resolvedSummaryEn || resolvedSummaryKo;
                            return textToShow ? (
                              <p className="text-slate-600 leading-relaxed pt-1">
                                {textToShow}
                              </p>
                            ) : null;
                          })()}

                          {violations.length > 0 ? (
                            <div className="space-y-2.5 pt-1">
                              {violations.map((v, vIdx) => {
                                if (typeof v === "string") {
                                  return (
                                    <div
                                      key={vIdx}
                                      className="p-3 rounded-lg bg-white border border-slate-200/80 text-slate-700"
                                    >
                                      {v}
                                    </div>
                                  );
                                }
                                const vd = v as ViolationDetail;
                                const toggleKey = `${idx}-${vIdx}`;
                                const showEn = Boolean(
                                  expandedEnKeys[toggleKey]
                                );
                                return (
                                  <div
                                    key={vIdx}
                                    className="p-3.5 rounded-lg bg-white border border-slate-200/90 space-y-2"
                                  >
                                    <div className="flex items-start justify-between gap-2">
                                      <p className="text-sm sm:text-base font-bold text-slate-900 leading-snug">
                                        {isKo ? vd.title_ko : vd.title_en}
                                      </p>
                                      <div className="flex items-center gap-1 shrink-0">
                                        {vd.is_critical && (
                                          <span className="px-2 py-0.5 rounded bg-rose-50 border border-rose-200 text-rose-700 text-xs font-bold">
                                            {isKo ? "위험" : "Critical"}
                                          </span>
                                        )}
                                        {vd.points_deducted > 0 && (
                                          <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-600 text-xs font-bold tabular-nums">
                                            -{vd.points_deducted}점
                                          </span>
                                        )}
                                      </div>
                                    </div>
                                    {(vd.comment_ko || vd.comment_en) && (
                                      <p className="text-sm text-slate-700 whitespace-pre-line leading-relaxed">
                                        {isKo ? vd.comment_ko : vd.comment_en}
                                      </p>
                                    )}
                                    {isKo && showEn && vd.comment_en && (
                                      <div className="mt-1.5 p-3 rounded bg-slate-50 border border-slate-200/80 text-xs sm:text-sm text-slate-600 whitespace-pre-line leading-relaxed">
                                        <p className="text-[11px] font-bold text-slate-400 uppercase mb-1">
                                          Official English Record
                                        </p>
                                        {vd.comment_en}
                                      </div>
                                    )}

                                    <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                                      {vd.code ? (
                                        <p className="text-xs font-mono text-slate-400">
                                          {isKo
                                            ? `조항 코드: ${vd.code}`
                                            : `Code: ${vd.code}`}
                                        </p>
                                      ) : (
                                        <span />
                                      )}
                                      {isKo && vd.comment_en && (
                                        <button
                                          type="button"
                                          onClick={() =>
                                            toggleEnOriginal(toggleKey)
                                          }
                                          className="inline-flex items-center gap-1 text-xs font-semibold text-emerald-700 hover:underline py-0.5"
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
                          ) : (
                            <p className="text-xs text-slate-400 py-1">
                              {isKo
                                ? "기록된 세부 위반 조항이 없습니다."
                                : "No detailed violation items recorded."}
                            </p>
                          )}
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* 농무부(GDA) 관할 공식 라이선스 안내 */}
          {!hasScore && isGda && (
            <div className="bg-indigo-50/70 border border-indigo-200/80 rounded-lg p-4 text-sm text-indigo-950 space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-1.5">
                <span className="font-bold text-indigo-900 inline-flex items-center gap-1.5">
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
                  <span>
                    {isKo
                      ? "조지아주 농무부(GDA) 정식 식품영업 허가 업소"
                      : "Licensed by Georgia Dept. of Agriculture (GDA)"}
                  </span>
                </span>
                {cleanPermit && (
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="px-2.5 py-0.5 rounded bg-white border border-indigo-200 text-xs font-bold text-indigo-800">
                      {isKo
                        ? `허가번호 #${cleanPermit}`
                        : `License #${cleanPermit}`}
                    </span>
                    {gdaExpiry && (
                      <span className="px-2.5 py-0.5 rounded bg-emerald-50 border border-emerald-200 text-xs font-bold text-emerald-800">
                        {isKo
                          ? `유효기간: ${gdaExpiry}`
                          : `Expiry Date: ${gdaExpiry}`}
                      </span>
                    )}
                  </div>
                )}
              </div>
              <p className="text-indigo-900/90 leading-relaxed">
                {isKo
                  ? "떡집·베이커리·반찬·정육·마트 등은 보건국(DPH) 숫자 점수제 대신 조지아 농무부(GDA) 정기 위생점검 기준을 적용받습니다."
                  : "Bakeries, rice cake shops, banchan, and food markets are regulated by the Georgia Department of Agriculture (GDA)."}
              </p>
            </div>
          )}

          {/* 점수 미확보 일반 안내 */}
          {!hasScore && !isGda && (
            <div className="bg-slate-50 border border-slate-200/80 rounded-lg p-4 text-sm text-slate-600 leading-relaxed flex items-start gap-2">
              <svg
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
                className="w-4 h-4 text-slate-500 shrink-0 mt-0.5"
              >
                <circle cx="12" cy="12" r="10" />
                <path d="M12 16v-4" />
                <path d="M12 8h.01" />
              </svg>
              <span>
                {isKo
                  ? "공식 위생점수 데이터가 아직 연동되지 않은 업소입니다. 하단 '공식 리포트 조회'에서 직접 확인하실 수 있습니다."
                  : "Official health inspection score is not yet linked. Check directly via 'Official Report' below."}
              </span>
            </div>
          )}

          {/* 업소 기본 정보 및 지역 팁 */}
          {s && (
            <div className="bg-slate-50 rounded-lg p-4 space-y-2.5 text-sm text-slate-700 border border-slate-200/70">
              <div className="flex items-center justify-between">
                <span className="font-bold text-slate-900">
                  {isKo ? "업소 안내" : "Location Info"}
                </span>
                <button
                  onClick={() => onOpenReport(item)}
                  className="inline-flex items-center gap-1 text-xs font-semibold text-slate-500 hover:text-emerald-700 underline underline-offset-2"
                >
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-3.5 h-3.5 shrink-0">
                    <path d="M17 3a2.85 2.83 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5Z" />
                    <path d="m15 5 4 4" />
                  </svg>
                  <span>{isKo ? "정보 수정·제보" : "Suggest Edit"}</span>
                </button>
              </div>
              <p className="whitespace-pre-line leading-relaxed">
                {s.detailed_report}
              </p>
              {s.tip && (
                <div className="mt-1.5 text-xs sm:text-sm text-emerald-900 bg-emerald-50/90 p-3 rounded-lg leading-relaxed flex items-start gap-2">
                  <svg
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    className="w-4 h-4 text-emerald-700 shrink-0 mt-0.5"
                  >
                    <path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5" />
                    <path d="M9 18h6" />
                    <path d="M10 22h4" />
                  </svg>
                  <span>{isKo ? `안내: ${s.tip}` : `Note: ${s.tip}`}</span>
                </div>
              )}
            </div>
          )}

          {/* 공공데이터 출처 및 번역 면책 통합 고지 */}
          <p className="text-xs text-slate-400 leading-relaxed">
            {isKo
              ? "※ 본 페이지의 위생점수 및 인허가 정보는 조지아주 공중보건국(GA DPH·GNR) 및 조지아 농무부(GDA)가 공개한 공식 기록을 바탕으로 제공되며, 특정 점검 시점의 상태를 반영하며 현재 상황을 정확하게 나타내지 않을 수 있습니다. 한국어 요약 및 위반 조항 번역은 이용자 편의를 위한 자동 번역 참고 자료로, 번역 과정의 표현 차이나 오역에 대해 법적 효력을 갖지 않으며 모든 공식 사실 확인은 각 항목의 ‘영문 원문’ 및 ‘보건국 공식 원본 리포트’를 기준으로 합니다. 본 사이트는 독립적인 앱이며 해당 정부 기관 또는 기타 정부 기관이나 개별 업소와 공식 제휴·보증·승인 또는 운영 관계가 아닙니다."
              : "※ Sourced from public records of GA DPH, Gwinnett Health (GNR), and GA Dept. of Agriculture. Reflects point-in-time inspections; not affiliated with any agency or business."}
          </p>
        </div>

        {/* 하단 액션 바 */}
        <div className="px-3.5 sm:px-5 py-3 sm:py-3.5 bg-slate-50 border-t border-slate-200/80 flex items-center justify-between gap-1.5 sm:gap-2 shrink-0">
          <div className="flex items-center gap-1.5 min-w-0">
            <Link
              href={`/restaurants/${item.id}`}
              onClick={onClose}
              className="inline-flex items-center gap-1.5 px-3 sm:px-3.5 py-2 rounded-lg bg-emerald-700 text-white text-xs sm:text-sm font-bold hover:bg-emerald-800 whitespace-nowrap"
            >
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-4 h-4 shrink-0">
                <path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z" />
                <path d="M14 2v4a2 2 0 0 0 2 2h4" />
              </svg>
              <span>
                {isKo ? "상세 페이지" : "Full Page"}
                <span className="hidden sm:inline"> ↗</span>
              </span>
            </Link>
            <a
              href={officialUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 px-2.5 sm:px-3 py-2 rounded-lg bg-slate-100 text-slate-800 border border-slate-300 text-xs sm:text-sm font-semibold hover:bg-slate-200 whitespace-nowrap"
            >
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-4 h-4 text-slate-500 shrink-0">
                <line x1="3" x2="21" y1="22" y2="22" />
                <line x1="6" x2="6" y1="18" y2="11" />
                <line x1="10" x2="10" y1="18" y2="11" />
                <line x1="14" x2="14" y1="18" y2="11" />
                <line x1="18" x2="18" y1="18" y2="11" />
                <polygon points="12 2 20 7 4 7" />
              </svg>
              <span className="sm:hidden">
                {isGda 
                  ? isKo 
                    ? "농무부 ↗" 
                    : "GDA ↗" 
                  : isKo 
                    ? "보건국 ↗" 
                    : "GNR/DPH ↗"}
              </span>  
              <span className="hidden sm:inline">
                {isGda 
                  ? isKo 
                    ? "농무부 조회 ↗" 
                    : "GDA Lookup ↗" 
                  : isKo 
                    ? "보건국 원문 ↗" 
                    : "GNR/DPH Report ↗"}
              </span>
            </a>
            <button
              onClick={() => onCopyAddress(item.address)}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-full sm:rounded-lg bg-slate-100 text-slate-800 border border-slate-300 text-xs sm:text-sm font-semibold hover:bg-slate-200 whitespace-nowrap"
            >
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-4 h-4 text-slate-500 shrink-0">
                <rect width="14" height="14" x="8" y="8" rx="2" ry="2" />
                <path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2" />
              </svg>
              <span className="hidden sm:inline">{isKo ? "주소" : "Copy"}</span>
            </button>			
            <button
              onClick={() => onShareItem(item)}
              aria-label={isKo ? "공유" : "Share"}
              title={isKo ? "공유" : "Share"}
              className="inline-flex items-center justify-center gap-1.5 w-9 h-9 sm:w-auto sm:h-auto sm:px-3 sm:py-2 rounded-full sm:rounded-lg bg-slate-100 text-slate-800 border border-slate-300 text-xs sm:text-sm font-semibold hover:bg-slate-200 whitespace-nowrap shrink-0"
            >
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-4 h-4 text-slate-600 shrink-0">
                <circle cx="18" cy="5" r="3" />
                <circle cx="6" cy="12" r="3" />
                <circle cx="18" cy="19" r="3" />
                <line x1="8.59" x2="15.42" y1="13.51" y2="17.49" />
                <line x1="15.41" x2="8.59" y1="6.51" y2="10.49" />
              </svg>
              <span className="hidden sm:inline">{isKo ? "공유" : "Share"}</span>
            </button>
          </div>

          <button
            onClick={onClose}
            aria-label="Close modal"
            title={isKo ? "닫기" : "Close"}
            className="inline-flex items-center justify-center w-9 h-9 sm:w-auto sm:h-auto sm:px-3.5 sm:py-2 rounded-full sm:rounded-lg bg-slate-900 text-white text-xs sm:text-sm font-semibold hover:bg-slate-800 whitespace-nowrap shrink-0"
          >
            <span className="sm:hidden text-sm font-bold leading-none">✕</span>
            <span className="hidden sm:inline">{isKo ? "닫기" : "Close"}</span>
          </button>
        </div>

      </div>
    </div>
  );
}
