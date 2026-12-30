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
  const [openIdx, setOpenIdx] = useState<number>(0);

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
    setOpenIdx(0);
    setLiveScoreGrade(item.score_or_grade || "");
    setLiveScoreGradeEn(item.score_or_grade_en || item.score_or_grade || "");
    setLiveUpdatedDate(item.updated_date || "");
    setLiveEntries(historyMap[item.id] || []);
  }, [item]);

  const handleLiveUpdate = useCallback((payload: LiveUpdatePayload) => {
    setLiveScoreGrade(payload.score_or_grade);
    setLiveScoreGradeEn(payload.score_or_grade);
    setLiveUpdatedDate(payload.updated_date);
    setOpenIdx(0);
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
    item.report_url ||
    (isGda
      ? ["https://forms.agr" + ".georgia.gov", "LicenseSearch"].join("/")
      : item.county === "Gwinnett"
      ? ["https://inspections" + ".myhealthdepartment.com", "gwinnett-ga"].join("/")
      : ["https://ga.healthinspections" + ".us", "stateofgeorgia", ""].join("/"));

  const mapUrl = [
    "https://www" + ".google.com",
    "maps",
    "search",
    "?api=1&query=" +
      encodeURIComponent(
        `${item.en_name || item.ko_name} ${item.address || `${item.city || ""} GA`}`.trim()
      ),
  ].join("/");

  return (
    <div
      onClick={onClose}
      className="fixed inset-0 bg-slate-950/50 backdrop-blur-[1px] flex items-center justify-center p-3 sm:p-4 z-50"
    >
      <div
        onClick={(e) => e.stopPropagation()}
        className="bg-white rounded-2xl max-w-xl w-full shadow-2xl border border-slate-200 flex flex-col max-h-[88vh] overflow-hidden"
      >
        {/* 모달 헤더 */}
        <div className="p-4 sm:p-5 border-b border-slate-100 flex justify-between items-start gap-3 shrink-0">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-1.5 text-xs text-slate-500">
              <span className="font-bold text-emerald-700">
                {isKo ? item.city_ko : item.city} ({item.county})
              </span>
              {cleanPermit && (
                <>
                  <span>·</span>
                  <span className="font-mono text-[11px] text-slate-500">
                    Permit #{cleanPermit.length > 16 ? `${cleanPermit.slice(0, 8)}...` : cleanPermit}
                  </span>
                </>
              )}
            </div>
            <h3 className="text-xl font-extrabold text-slate-900 mt-0.5 leading-snug">
              {isKo ? item.ko_name : item.en_name}
            </h3>
            <p className="text-xs text-slate-400">
              {isKo ? item.en_name : item.ko_name}
            </p>
            <p className="text-xs text-slate-600 mt-1">{item.address}</p>
          </div>

          <div className="flex items-center gap-1.5 shrink-0">
            <span
              className={`px-3 py-1 rounded-full text-xs font-extrabold border tabular-nums ${getBadgeStyle(
                badgeColor
              )}`}
            >
              {bText}
            </span>
            <button
              onClick={(e) => onToggleFavorite(e, item.id)}
              className={`w-8 h-8 rounded-full border flex items-center justify-center text-base transition ${
                isFav
                  ? "bg-amber-50 border-amber-300 text-amber-500"
                  : "bg-slate-50 border-slate-200 text-slate-400 hover:text-amber-500"
              }`}
            >
              {isFav ? "★" : "☆"}
            </button>
          </div>
        </div>
        <div className="p-4 sm:p-5 overflow-y-auto flex-1 space-y-4">
          {/* KrudAlert 스타일 백그라운드 최신 검사 체크 배너 */}
          {!isGda && (
            <LiveInspectionChecker
              restaurantId={String(item.id)}
              permitNumber={item.permit_number}
              initialUpdatedDate={liveUpdatedDate}
              onUpdateDetected={handleLiveUpdate}
              compact
            />
          )}

          {/* 상단 핵심 통계 요약 카드 (최신 점수 강조 + 평균/횟수 서브 표시) */}
          {hasScore && (() => {
            const [scNumStr, grStr] = String(liveScoreGrade || "").split("/").map((v) => v.trim());
            const scNum = Number(scNumStr) || 0;
            const gradeLetter = grStr || (scNum >= 90 ? "A" : scNum >= 80 ? "B" : "C");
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

            const latestViolationsCount =
              entries.length > 0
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
              <div className="bg-slate-50 border border-slate-200/90 rounded-2xl p-4 space-y-3">
                <div className="flex items-center justify-between gap-3">
                  <div className="flex items-center gap-3.5 min-w-0">
                    <div
                      className={`w-13 h-13 sm:w-14 sm:h-14 rounded-2xl flex items-center justify-center text-2xl font-black shadow-sm shrink-0 ${gradeBoxCls}`}
                    >
                      {gradeLetter}
                    </div>
                    <div className="min-w-0">
                      <div className="flex items-baseline gap-1.5 flex-wrap">
                        <span className="text-2xl sm:text-3xl font-black text-slate-900 tabular-nums tracking-tight">
                          {scNum}
                          <span className="text-base font-bold text-slate-400">/100</span>
                        </span>
                        <span className="text-xs sm:text-sm font-extrabold text-emerald-700">
                          · {statusLabel}
                        </span>
                      </div>
                      <p className="text-xs text-slate-500 mt-0.5 tabular-nums">
                        {isKo ? `최종 점검일: ${liveUpdatedDate}` : `Last Inspected: ${liveUpdatedDate}`}
                      </p>
                    </div>
                  </div>

                  {latestViolationsCount !== null && (
                    <span className="shrink-0 text-[11px] font-medium text-slate-500 tabular-nums">
                      {isKo
                        ? `최근 위반 ${latestViolationsCount}건`
                        : `Latest ${latestViolationsCount} violation${latestViolationsCount === 1 ? "" : "s"}`}
                    </span>
                  )}
                </div>

                <div className="pt-2.5 border-t border-slate-200/80 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500 tabular-nums">
                  <span>
                    {isKo
                      ? `총 ${Math.max(1, inspCount)}건의 검사 기록`
                      : `${Math.max(1, inspCount)} total inspection(s)`}
                    {avgScore && (
                      <>
                        {" · "}
                        <strong className="font-bold text-slate-700">
                          {isKo ? `평균 점수: ${avgScore}점` : `Avg: ${avgScore} pts`}
                        </strong>
                      </>
                    )}
                  </span>
                  {entries.length > 0 && (
                    <span className="text-[11px] font-medium text-slate-500">
                      {isKo
                        ? `전체 누적 위반 ${totalViolationsCount}건`
                        : `Total ${totalViolationsCount} violation(s)`}
                    </span>
                  )}
                </div>
              </div>
            );
          })()}
          {/* KrudAlert 스타일 회차별 검사 이력 & 위반 조항 아코디언 */}
          {hasScore && entries.length > 0 && (
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <p className="text-xs font-extrabold text-slate-900">
                  {isKo
                    ? "📋 점검 이력 및 감점 사유 상세"
                    : "📋 Inspection History & Violations"}
                </p>
                <span className="text-[11px] text-slate-400">
                  {isKo ? "항목을 눌러 상세 내용 확인" : "Tap an entry to expand"}
                </span>
              </div>

              <div className="space-y-2">
                {entries.slice(0, 5).map((entry, idx) => {
                  const isOpen = openIdx === idx;
                  const violations = Array.isArray(entry.violations)
                    ? entry.violations
                    : [];
                  const vCount =
                    typeof entry.violation_count === "number"
                      ? entry.violation_count
                      : violations.length;
                  const badgeCls =
                    entry.score >= 90
                      ? "bg-emerald-50 text-emerald-700 border-emerald-200"
                      : entry.score >= 80
                      ? "bg-amber-50 text-amber-800 border-amber-200"
                      : "bg-rose-50 text-rose-700 border-rose-200";

                  return (
                    <div
                      key={`${entry.date}-${entry.score}-${idx}`}
                      className="rounded-xl border border-slate-200/90 bg-white overflow-hidden"
                    >
                      <button
                        type="button"
                        onClick={() => setOpenIdx(isOpen ? -1 : idx)}
                        className="w-full px-3.5 py-2.5 flex items-center justify-between gap-2 text-left hover:bg-slate-50 transition"
                      >
                        <div className="flex items-center gap-2.5 min-w-0">
                          <span
                            className={`px-2 py-0.5 rounded-lg text-xs font-extrabold border tabular-nums ${badgeCls}`}
                          >
                            {entry.grade} / {entry.score}
                          </span>
                          <div className="min-w-0">
                            <p className="text-xs font-bold text-slate-800 tabular-nums">
                              {entry.date}
                              {entry.inspection_type && (
                                <span className="ml-1.5 font-normal text-slate-400">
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
                        </div>

                        <div className="flex items-center gap-2 shrink-0">
                          <span
                            className={`px-2 py-0.5 rounded-full text-[11px] font-semibold ${
                              vCount > 0
                                ? "bg-amber-50 text-amber-800 border border-amber-200/80"
                                : "bg-slate-100 text-slate-500"
                            }`}
                          >
                            {isKo
                              ? `위반 ${vCount}건`
                              : `${vCount} violation${vCount === 1 ? "" : "s"}`}
                          </span>
                          <span className="text-[10px] text-slate-400">
                            {isOpen ? "▲" : "▼"}
                          </span>
                        </div>
                      </button>

                      {isOpen && (
                        <div className="px-3.5 pb-3 pt-1 border-t border-slate-100 bg-slate-50/50 space-y-2 text-xs">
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
                              <p className="text-slate-600 leading-relaxed pt-1">{textToShow}</p>
                            ) : null;
                          })()}

                          {violations.length > 0 ? (
                            <div className="space-y-2 pt-1">
                              {violations.map((v, vIdx) => {
                                if (typeof v === "string") {
                                  return (
                                    <div
                                      key={vIdx}
                                      className="p-2.5 rounded-lg bg-white border border-slate-200/80 text-slate-700"
                                    >
                                      {v}
                                    </div>
                                  );
                                }
                                const vd = v as ViolationDetail;
                                return (
                                  <div
                                    key={vIdx}
                                    className="p-3 rounded-lg bg-white border border-slate-200/90 space-y-1.5"
                                  >
                                    <div className="flex items-start justify-between gap-2">
                                      <p className="font-bold text-slate-900 leading-snug">
                                        {isKo ? vd.title_ko : vd.title_en}
                                      </p>
                                      <div className="flex items-center gap-1 shrink-0">
                                        {vd.is_critical && (
                                          <span className="px-1.5 py-0.5 rounded bg-rose-50 border border-rose-200 text-rose-700 text-[10px] font-bold">
                                            {isKo ? "위험" : "Critical"}
                                          </span>
                                        )}
                                        {vd.points_deducted > 0 && (
                                          <span className="px-1.5 py-0.5 rounded bg-slate-100 text-slate-600 text-[10px] font-bold tabular-nums">
                                            -{vd.points_deducted}점
                                          </span>
                                        )}
                                      </div>
                                    </div>
                                    {(vd.comment_ko || vd.comment_en) && (
                                      <p className="text-[11px] text-slate-600 whitespace-pre-line leading-relaxed">
                                        {isKo ? vd.comment_ko : vd.comment_en}
                                      </p>
                                    )}
                                    {vd.code && (
                                      <p className="text-[10px] font-mono text-slate-400">
                                        {isKo
                                          ? `조항 코드: ${vd.code}`
                                          : `Code: ${vd.code}`}
                                      </p>
                                    )}
                                  </div>
                                );
                              })}
                            </div>
                          ) : (
                            <p className="text-[11px] text-slate-400 py-1">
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
            <div className="bg-indigo-50/70 border border-indigo-200/80 rounded-xl p-3.5 text-xs text-indigo-950 space-y-1.5">
              <div className="flex flex-wrap items-center justify-between gap-1.5">
                <span className="font-bold text-indigo-900">
                  {isKo
                    ? "🌾 조지아주 농무부(GDA) 정식 식품영업 허가 업소"
                    : "🌾 Licensed by Georgia Dept. of Agriculture (GDA)"}
                </span>
                {cleanPermit && (
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="px-2 py-0.5 rounded bg-white border border-indigo-200 text-[11px] font-bold text-indigo-800">
                      {isKo
                        ? `허가번호 #${cleanPermit}`
                        : `License #${cleanPermit}`}
                    </span>
                    {gdaExpiry && (
                      <span className="px-2 py-0.5 rounded bg-emerald-50 border border-emerald-200 text-[11px] font-bold text-emerald-800">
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
            <div className="bg-slate-50 border border-slate-200/80 rounded-xl p-3.5 text-xs text-slate-600">
              {isKo
                ? "ℹ️ 공식 위생점수 데이터가 아직 연동되지 않은 업소입니다. 하단 '공식 리포트 조회'에서 직접 확인하실 수 있습니다."
                : "ℹ️ Official health inspection score is not yet linked. Check directly via 'Official Report' below."}
            </div>
          )}

          {/* 업소 기본 정보 및 지역 팁 */}
          {s && (
            <div className="bg-slate-50 rounded-xl p-3.5 space-y-2 text-xs text-slate-700 border border-slate-200/70">
              <div className="flex items-center justify-between">
                <span className="font-bold text-slate-900">
                  {isKo ? "업소 안내" : "Location Info"}
                </span>
                <button
                  onClick={() => onOpenReport(item)}
                  className="text-[11px] font-semibold text-slate-500 hover:text-emerald-700 underline underline-offset-2"
                >
                  {isKo ? "✏️ 정보 수정·제보" : "✏️ Suggest Edit"}
                </button>
              </div>
              <p className="whitespace-pre-line leading-relaxed">
                {s.detailed_report}
              </p>
              {s.tip && (
                <p className="pt-1.5 text-[11px] text-emerald-900 bg-emerald-50/90 p-2.5 rounded-lg leading-relaxed">
                  {isKo ? `💡 안내: ${s.tip}` : `💡 Note: ${s.tip}`}
                </p>
              )}
            </div>
          )}

          {/* 공공데이터 출처 및 비제휴 면책 조항 */}
          <p className="text-[10px] text-slate-400 leading-relaxed">
            {isKo
              ? "※ 본 정보는 조지아주 보건국(GA DPH·GNR) 및 농무부(GDA)의 공개 검사 기록을 바탕으로 제공되며, 특정 점검 시점의 결과입니다. 본 사이트는 해당 기관이나 업소와 공식 제휴 관계가 아닙니다."
              : "※ Sourced from public records of GA DPH, Gwinnett Health (GNR), and GA Dept. of Agriculture. Reflects point-in-time inspections; not affiliated with any agency or business."}
          </p>
        </div>

        {/* 하단 액션 바 */}
        <div className="px-4 sm:px-5 py-3 bg-slate-50 border-t border-slate-200/80 flex flex-wrap items-center justify-between gap-1.5 shrink-0">
          <div className="flex flex-wrap items-center gap-1.5">
            <Link
              href={`/restaurants/${item.id}`}
              onClick={onClose}
              className="px-3 py-2 rounded-xl bg-emerald-700 text-white text-xs font-bold hover:bg-emerald-800 whitespace-nowrap"
            >
              {isKo ? "📄 상세 페이지 ↗" : "📄 Full Page ↗"}
            </Link>
            <a
              href={officialUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="px-2.5 py-2 rounded-xl bg-slate-100 text-slate-800 border border-slate-300 text-xs font-semibold hover:bg-slate-200 whitespace-nowrap"
            >
              {isGda
                ? isKo
                  ? "🌾 농무부 조회 ↗"
                  : "🌾 GDA Lookup ↗"
                : isKo
                ? "🏛️ 보건국 원문 ↗"
                : "🏛️ Official Report ↗"}
            </a>
            <a
              href={mapUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="px-2.5 py-2 rounded-xl bg-slate-100 text-slate-800 border border-slate-300 text-xs font-semibold hover:bg-slate-200 whitespace-nowrap"
            >
              {isKo ? "📍 지도" : "📍 Map"}
            </a>
            <button
              onClick={() => onCopyAddress(item.address)}
              className="hidden sm:inline-flex items-center px-2.5 py-2 rounded-xl bg-slate-100 text-slate-800 border border-slate-300 text-xs font-semibold hover:bg-slate-200 whitespace-nowrap"
            >
              {isKo ? "📋 주소" : "📋 Copy"}
            </button>
            <button
              onClick={() => onShareItem(item)}
              className="px-2.5 py-2 rounded-xl bg-slate-100 text-slate-800 border border-slate-300 text-xs font-semibold hover:bg-slate-200 whitespace-nowrap"
            >
              {isKo ? "🔗 공유" : "🔗 Share"}
            </button>
          </div>

          <button
            onClick={onClose}
            aria-label="Close modal"
            className="shrink-0 px-3 py-2 rounded-xl bg-slate-900 text-white text-xs font-semibold hover:bg-slate-800 whitespace-nowrap"
          >
            {isKo ? "닫기" : "Close"}
          </button>
        </div>
      </div>
    </div>
  );
}
