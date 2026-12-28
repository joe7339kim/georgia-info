"use client";

import React from "react";
import { getBadgeStyle, getCategoryLabel } from "../lib/infoHelpers";
import { inspectionHistory } from "../../data";

type HistoryEntry = {
  date: string;
  score: number;
  grade: string;
  violations?: string[];
};

const historyMap = inspectionHistory as Record<string, HistoryEntry[]>;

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
  if (!item) return null;
  const isKo = lang === "ko";
  const m = isKo ? item.school_metrics : item.school_metrics_en;
  const dm = isKo ? item.dining_metrics : item.dining_metrics_en;
  const hm = isKo ? item.hospital_metrics : item.hospital_metrics_en;
  const s = isKo ? item.ai_summary : item.ai_summary_en;
  const bText = isKo ? item.score_or_grade : item.score_or_grade_en;
  const hasScore = /\d{2,3}/.test(String(item.score_or_grade || ""));
  const isGda =
    String(item.regulator || "").toUpperCase() === "GDA" ||
    /GDA/i.test(String(item.score_or_grade || ""));
  const [rawGdaNum, gdaExpiry] = String(item.permit_number || "").split("|");
  const gdaLicenseNum = String(rawGdaNum || "")
    .replace(/^GDA-/i, "")
    .trim();

  // 점수 미확보 식당일 경우 detailed_report 내 '검사 일자' 관련 줄 숨김 처리
  const cleanDetailedReport = React.useMemo(() => {
    if (!s?.detailed_report) return "";
    if (item.category !== "restaurant" || hasScore) return s.detailed_report;

    return s.detailed_report
      .split("\n")
      .filter(
        (line: string) =>
          !/검사\s*일자|최근\s*검사일|Inspection\s*Date|Last\s*Inspected/i.test(
            line
          )
      )
      .join("\n")
      .trim();
  }, [s?.detailed_report, item.category, hasScore]);

  return (
    <div
      onClick={onClose}
      className="fixed inset-0 bg-black/40 flex items-center justify-center p-4 z-50"
    >
      <div
        onClick={(e) => e.stopPropagation()}
        className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-xl space-y-4 max-h-[88vh] overflow-y-auto"
      >
        {/* 모달 헤더: 카테고리, 상호명, 주소, 등급 뱃지, 찜 버튼 */}
        <div className="flex justify-between items-start gap-2">
          <div>
            <span className="text-xs font-semibold text-emerald-700">
              {`${getCategoryLabel(item.category, item.category_label, lang)} · ${
                isKo ? item.city_ko : item.city
              } (${item.county})`}
            </span>
            <h3 className="text-xl font-bold text-gray-900 mt-0.5">
              {isKo ? item.ko_name : item.en_name}
            </h3>
            <p className="text-xs text-gray-500 mt-0.5">{item.address}</p>
          </div>

          <div className="flex items-center gap-1.5 shrink-0">
            <span
              className={`px-3 py-1 rounded-full text-xs font-bold border ${getBadgeStyle(
                item.status_color
              )}`}
            >
              {bText}
            </span>
            <button
              onClick={(e) => onToggleFavorite(e, item.id)}
              className={`w-8 h-8 rounded-full border flex items-center justify-center text-base transition ${
                isFav
                  ? "bg-amber-50 border-amber-300 text-amber-500"
                  : "bg-gray-50 border-gray-200 text-gray-400 hover:text-amber-500"
              }`}
            >
              {isFav ? "★" : "☆"}
            </button>
          </div>
        </div>

        {/* 학교·학군 지표 */}
        {m && (
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 bg-blue-50/60 border border-blue-100 rounded-xl p-3.5 text-xs">
            <div className="bg-white p-2.5 rounded-lg border border-blue-100/80">
              <p className="text-gray-400 font-medium mb-0.5">
                {isKo ? "🏫 초·중·고 클러스터" : "🏫 School Cluster"}
              </p>
              <p className="font-bold text-gray-800">{m.cluster}</p>
            </div>
            <div className="bg-white p-2.5 rounded-lg border border-blue-100/80">
              <p className="text-gray-400 font-medium mb-0.5">
                {isKo ? "📊 주정부 학업 성취도" : "📊 Academic Proficiency"}
              </p>
              <p className="font-bold text-blue-800">{m.academics}</p>
            </div>
            <div className="bg-white p-2.5 rounded-lg border border-blue-100/80">
              <p className="text-gray-400 font-medium mb-0.5">
                {isKo ? "🎓 대입·특화 지표" : "🎓 College & Programs"}
              </p>
              <p className="font-bold text-gray-800">{m.college_prep}</p>
            </div>
            <div className="bg-white p-2.5 rounded-lg border border-blue-100/80">
              <p className="text-gray-400 font-medium mb-0.5">
                {isKo ? "🌏 재학생 구성" : "🌏 Student Demographics"}
              </p>
              <p className="font-bold text-gray-800">{m.demographics}</p>
            </div>
          </div>
        )}

        {/* 식당 위생 지표: 점수 확보 시에만 상세 4칸 및 검사 이력 노출 */}
        {dm && hasScore && (
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 bg-emerald-50/60 border border-emerald-100 rounded-xl p-3.5 text-xs">
            <div className="bg-white p-2.5 rounded-lg border border-emerald-100/80">
              <p className="text-gray-400 font-medium mb-0.5">
                {isKo ? "📋 검사 유형 · 추이" : "📋 Type & Score History"}
              </p>
              <p className="font-bold text-gray-800">{dm.history}</p>
            </div>
            <div className="bg-white p-2.5 rounded-lg border border-emerald-100/80">
              <p className="text-gray-400 font-medium mb-0.5">
                {isKo ? "⚠️ 주요 감점 내역" : "⚠️ Key Deduction"}
              </p>
              <p className="font-bold text-amber-800">{dm.deduction}</p>
            </div>
            <div className="bg-white p-2.5 rounded-lg border border-emerald-100/80">
              <p className="text-gray-400 font-medium mb-0.5">
                {isKo ? "✅ 현장 시정 여부" : "✅ Corrected On-Site"}
              </p>
              <p className="font-bold text-emerald-700">{dm.cos}</p>
            </div>
            <div className="bg-white p-2.5 rounded-lg border border-emerald-100/80">
              <p className="text-gray-400 font-medium mb-0.5">
                {isKo ? "🔁 반복 위반 여부" : "🔁 Repeat Violation"}
              </p>
              <p className="font-bold text-gray-800">{dm.repeat}</p>
            </div>
          </div>
        )}

        {/* 식당 위생점수 변동 추이 */}
        {item.category === "restaurant" && hasScore && (() => {
          const entries = historyMap[item.id] || [];
          if (entries.length === 0) return null;
          return (
            <div className="bg-white border border-gray-200/80 rounded-xl p-3.5 text-xs space-y-2">
              <div className="flex items-center justify-between">
                <p className="font-bold text-gray-800">
                  {isKo ? "📈 위생점수 변동 추이" : "📈 Inspection Score History"}
                </p>
                <span className="text-[11px] text-gray-400">
                  {isKo ? `총 ${entries.length}회 기록` : `${entries.length} record${entries.length > 1 ? "s" : ""}`}
                </span>
              </div>
              <div className="space-y-1.5">
                {entries.slice(0, 5).map((entry, idx) => {
                  const prev = entries[idx + 1];
                  const diff = prev ? entry.score - prev.score : null;
                  return (
                    <div
                      key={`${entry.date}-${entry.score}-${idx}`}
                      className="flex flex-col gap-1 bg-gray-50/80 border border-gray-100 rounded-lg px-2.5 py-2"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-gray-500 font-medium">{entry.date}</span>
                        <div className="flex items-center gap-1.5">
                          <span className="font-bold text-gray-900">
                            {entry.score} / {entry.grade}
                          </span>
                          {diff !== null && (
                            <span
                              className={`text-[11px] font-bold ${
                                diff > 0
                                  ? "text-emerald-600"
                                  : diff < 0
                                  ? "text-rose-600"
                                  : "text-gray-400"
                              }`}
                            >
                              {diff > 0 ? `▲ +${diff}` : diff < 0 ? `▼ ${diff}` : "―"}
                            </span>
                          )}
                        </div>
                      </div>
                      {entry.violations && entry.violations.length > 0 && (
                        <div className="flex flex-wrap gap-1 pt-0.5">
                          {entry.violations.map((v, vIdx) => (
                            <span
                              key={vIdx}
                              className="px-1.5 py-0.5 rounded bg-amber-50 border border-amber-200/80 text-amber-800 text-[10px] font-medium"
                            >
                              {v}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
              {entries.length === 1 && (
                <p className="text-[11px] text-gray-400">
                  {isKo
                    ? "다음 정기 검사에서 점수가 변동되면 이전 기록과 비교해 추이가 자동 표시됩니다."
                    : "Score trends will appear automatically once a newer inspection is recorded."}
                </p>
              )}
            </div>
          );
        })()}

        {/* 농무부(GDA) 관할 공식 라이선스 안내 */}
        {item.category === "restaurant" && !hasScore && isGda && (
          <div className="bg-indigo-50/70 border border-indigo-200/80 rounded-xl p-3.5 text-xs text-indigo-950 space-y-1">
            <div className="flex flex-wrap items-center justify-between gap-1.5">
              <span className="font-bold text-indigo-900">
                {isKo
                  ? "🌾 조지아주 농무부(GDA) 정식 식품영업 허가 업소"
                  : "🌾 Licensed by Georgia Dept. of Agriculture (GDA)"}
              </span>
              {gdaLicenseNum && (
                <div className="flex flex-wrap items-center gap-1.5">
                  <span className="px-2 py-0.5 rounded bg-white border border-indigo-200 text-[11px] font-bold text-indigo-800">
                    {isKo ? `허가번호 #${gdaLicenseNum}` : `License #${gdaLicenseNum}`}
                  </span>
                  {gdaExpiry && (
                    <span className="px-2 py-0.5 rounded bg-emerald-50 border border-emerald-200 text-[11px] font-bold text-emerald-800">
                      {isKo ? `유효기간: ${gdaExpiry}` : `Expiry Date: ${gdaExpiry}`}
                    </span>
                  )}
                </div>
              )}
            </div>
            <p className="text-indigo-900/90 leading-relaxed">
              {isKo
                ? "떡집·베이커리·반찬·정육·마트 등은 보건국(DPH) 숫자 점수제 대신 조지아 농무부(GDA) 정기 위생점검 기준을 적용받습니다."
                : "Bakeries, rice cake shops, and food markets are regulated and inspected by the Georgia Department of Agriculture (GDA) rather than DPH numeric scores."}
            </p>
          </div>
        )}

        {/* 식당 위생점수 미확보 안내 (검사 일자 숨김 처리) */}
        {item.category === "restaurant" && !hasScore && !isGda && (
          <div className="bg-gray-50 border border-gray-200/80 rounded-xl p-3.5 text-xs text-gray-600 flex items-center justify-between gap-2">
            <span>
              {isKo
                ? "ℹ️ 공식 위생점수 데이터가 아직 연동되지 않은 업소입니다. 하단 '보건국 조회'에서 직접 확인하실 수 있습니다."
                : "ℹ️ Official health inspection score is not yet linked. Check directly via 'Health Report' below."}
            </span>
          </div>
        )}
        {/* 병원·의료 지표 */}
        {hm && (
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 bg-purple-50/60 border border-purple-100 rounded-xl p-3.5 text-xs">
            <div className="bg-white p-2.5 rounded-lg border border-purple-100/80">
              <p className="text-gray-400 font-medium mb-0.5">
                {isKo ? "🚨 응급 · 외상 등급" : "🚨 ER & Trauma Level"}
              </p>
              <p className="font-bold text-purple-900">{hm.emergency}</p>
            </div>
            <div className="bg-white p-2.5 rounded-lg border border-purple-100/80">
              <p className="text-gray-400 font-medium mb-0.5">
                {isKo ? "🏥 주요 특화 진료" : "🏥 Specialized Centers"}
              </p>
              <p className="font-bold text-gray-800">{hm.specialties}</p>
            </div>
            <div className="bg-white p-2.5 rounded-lg border border-purple-100/80">
              <p className="text-gray-400 font-medium mb-0.5">
                {isKo ? "🗣️ 한국어 지원" : "🗣️ Korean Support"}
              </p>
              <p className="font-bold text-emerald-700">{hm.korean_support}</p>
            </div>
            <div className="bg-white p-2.5 rounded-lg border border-purple-100/80">
              <p className="text-gray-400 font-medium mb-0.5">
                {isKo ? "⭐ 연방 평가 · 보험" : "⭐ Rating & Insurance"}
              </p>
              <p className="font-bold text-gray-800">{hm.rating_insurance}</p>
            </div>
          </div>
        )}

        {/* 상세 리포트 및 지역 팁 */}
        {s && (
          <div className="bg-gray-50 rounded-xl p-4 space-y-2 text-sm text-gray-800 whitespace-pre-line">
            <div className="flex items-center justify-between gap-2">
              <p className="font-bold text-gray-900">
                {isKo ? "상세 리포트" : "Detailed Report"}
              </p>
              <button
                onClick={() => onOpenReport(item)}
                className="text-[11px] font-semibold text-gray-500 hover:text-emerald-700 underline underline-offset-2 transition"
              >
                {isKo ? "✏️ 정보 수정·제보" : "✏️ Suggest Edit"}
              </button>
            </div>
            <p className="leading-relaxed">{cleanDetailedReport}</p>
            {s.tip && (
              <p className="pt-2 text-xs text-emerald-900 bg-emerald-50/90 p-3 rounded-lg leading-relaxed">
                {isKo ? `💡 지역·정착 팁: ${s.tip}` : `💡 Local Tip: ${s.tip}`}
              </p>
            )}
          </div>
        )}

        {/* 하단 액션 버튼 바 */}
        <div className="flex items-center justify-between gap-1.5 pt-1">
          <div className="flex items-center gap-1.5 min-w-0">
            <a
              href={[
                "https://www" + ".google.com",
                "maps",
                "search",
                "?api=1&query=" +
                  encodeURIComponent(
                    `${item.en_name || item.ko_name} ${item.address || `${item.city || ""} GA`}`.trim()
                  ),
              ].join("/")}
              target="_blank"
              rel="noopener noreferrer"
              className="px-2.5 py-2 rounded-xl bg-emerald-700 text-white text-xs font-semibold hover:bg-emerald-800 whitespace-nowrap"
            >
              {isKo ? "📍 구글 맵" : "📍 Maps"}
            </a>
            <button
              onClick={() => onCopyAddress(item.address)}
              className="hidden sm:inline-flex items-center px-2.5 py-2 rounded-xl bg-gray-100 text-gray-800 border border-gray-300 text-xs font-semibold hover:bg-gray-200 whitespace-nowrap"
            >
              {isKo ? "📋 주소 복사" : "📋 Address"}
            </button>
            <button
              onClick={() => onShareItem(item)}
              className="px-2.5 py-2 rounded-xl bg-gray-100 text-gray-800 border border-gray-300 text-xs font-semibold hover:bg-gray-200 whitespace-nowrap"
            >
              {isKo ? "🔗 공유" : "🔗 Share"}
            </button>
            {item.category === "restaurant" && (
              <a
                href={
                  isGda
                    ? ["https://forms.agr" + ".georgia.gov", "LicenseSearch"].join("/")
                    : item.county === "Gwinnett"
                    ? ["https://inspections" + ".myhealthdepartment.com", "gwinnett"].join("/")
                    : ["https://dph" + ".georgia.gov", "environmental-health", "environmental-health-inspections"].join("/")
                }
                target="_blank"
                rel="noopener noreferrer"
                className={`${
                  hasScore ? "hidden sm:inline-flex" : "inline-flex"
                } items-center px-2.5 py-2 rounded-xl bg-gray-100 text-gray-800 border border-gray-300 text-xs font-semibold hover:bg-gray-200 whitespace-nowrap`}
              >
                {isGda
                  ? isKo
                    ? "🌾 농무부(GDA) 조회"
                    : "🌾 GDA License"
                  : isKo
                  ? "🏛️ 보건국 조회"
                  : "🏛️ Health Report"}
              </a>
            )}
          </div>

          <button
            onClick={onClose}
            aria-label="Close modal"
            className="shrink-0 px-2.5 sm:px-3.5 py-2 rounded-xl bg-gray-900 text-white text-xs font-semibold hover:bg-gray-800 whitespace-nowrap"
          >
            <span className="sm:hidden">✕</span>
            <span className="hidden sm:inline">{isKo ? "닫기" : "Close"}</span>
          </button>
        </div>
      </div>
    </div>
  );
}
