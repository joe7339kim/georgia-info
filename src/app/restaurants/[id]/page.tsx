import React, { Suspense } from "react";
import Link from "next/link";
import { notFound } from "next/navigation";
import type { Metadata } from "next";
import { allInfoData as rawData, inspectionHistory } from "../../../../data";
import {
  getBadgeStyle,
  extractNumericScore,
  isGdaItem,
} from "../../../lib/infoHelpers";
import type { InspectionRecord, ViolationDetail } from "../../../lib/types";

// 위생점수가 확정되었거나 농무부(GDA) 인허가가 확인된 업소만 전용 페이지 대상
const restaurants = (rawData as any[]).filter(
  (r) =>
    r.category === "restaurant" &&
    (extractNumericScore(r) !== null || isGdaItem(r))
);
const historyMap = inspectionHistory as Record<string, InspectionRecord[]>;

export function generateStaticParams() {
  return restaurants.map((r) => ({ id: r.id }));
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ id: string }>;
}): Promise<Metadata> {
  const { id } = await params;
  const item = restaurants.find((r) => r.id === id);
  if (!item) return { title: "업소 정보를 찾을 수 없습니다" };

  const title = `${item.ko_name} (${item.en_name}) 위생점수 ${item.score_or_grade} - ${item.city_ko}`;
  const description = `${item.city_ko}(${item.county}) 소재 ${item.ko_name}의 조지아 보건국·농무부 공식 검사 점수(${item.score_or_grade}), 감점 사유 및 과거 이력을 확인하세요.`;

  return {
    title,
    description,
    openGraph: {
      title,
      description,
      url: ["https://georgia-info.vercel.app", "restaurants", item.id].join("/"),
    },
  };
}

export default function RestaurantDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen bg-[#F8FAFC] flex items-center justify-center text-xs text-slate-400">
          업소 상세 정보를 불러오는 중...
        </div>
      }
    >
      <RestaurantDetailContent params={params} />
    </Suspense>
  );
}

async function RestaurantDetailContent({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const item = restaurants.find((r) => r.id === id);
  if (!item) notFound();

  const hasScore = extractNumericScore(item) !== null;
  const isGda = isGdaItem(item);
  const entries = historyMap[item.id] || [];

  const [rawGdaNum, gdaExpiry] = String(item.permit_number || "").split("|");
  const cleanPermit = String(rawGdaNum || "")
    .replace(/^GDA-/i, "")
    .trim();

  const avgScore =
    typeof item.avg_score === "number" ? item.avg_score.toFixed(1) : null;
  const inspCount =
    typeof item.inspection_count === "number"
      ? item.inspection_count
      : entries.length;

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

  const nearbyGood = restaurants
    .filter(
      (r) =>
        r.id !== item.id &&
        r.city === item.city &&
        (extractNumericScore(r) ?? 0) >= 90
    )
    .slice(0, 4);

  return (
    <div className="min-h-screen bg-[#F8FAFC] text-slate-900 pb-20">
      <header className="bg-white border-b border-slate-200/80">
        <div className="max-w-3xl mx-auto px-4 py-4 flex items-center justify-between gap-2">
          <Link
            href="/"
            className="inline-flex items-center gap-1.5 text-xs font-bold text-slate-700 hover:text-emerald-700 transition"
          >
            ← 전체 한인 식당 위생조회 홈
          </Link>
          <span className="text-[11px] font-semibold text-slate-400">
            조지아 &gt; {item.county} &gt; {item.city_ko}
          </span>
        </div>
      </header>

      <main className="max-w-3xl mx-auto px-4 pt-6 space-y-6">
        <section className="bg-white rounded-2xl p-5 sm:p-6 border border-slate-200/90 shadow-sm space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
            <div>
              <div className="flex flex-wrap items-center gap-1.5 text-xs text-slate-500">
                <span className="font-bold text-emerald-700">
                  {item.city_ko} ({item.city})
                </span>
                <span>·</span>
                <span>{item.county} County</span>
                {cleanPermit && (
                  <>
                    <span>·</span>
                    <span className="font-mono text-[11px]">
                      Permit #{cleanPermit}
                    </span>
                  </>
                )}
              </div>
              <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 mt-1 tracking-tight">
                {item.ko_name}
              </h1>
              <p className="text-sm text-slate-400 mt-0.5">{item.en_name}</p>
              <p className="text-xs sm:text-sm text-slate-600 mt-2">
                📍 {item.address}
              </p>
              {item.phone && (
                <p className="text-xs text-slate-500 mt-0.5">📞 {item.phone}</p>
              )}
            </div>

            <div className="flex sm:flex-col items-center sm:items-end gap-2 shrink-0">
              <span
                className={`px-4 py-1.5 rounded-full text-sm font-extrabold border tabular-nums ${getBadgeStyle(
                  item.status_color
                )}`}
              >
                {item.score_or_grade}
              </span>
              {item.has_recent_fail && (
                <span className="px-2.5 py-0.5 rounded-full bg-rose-50 border border-rose-200 text-rose-700 text-[11px] font-bold">
                  ⚠️ 최근 1년 내 79점 이하 이력
                </span>
              )}
            </div>
          </div>

          {hasScore && (() => {
            const [scNumStr, grStr] = String(item.score_or_grade || "").split("/").map((v) => v.trim());
            const scNum = Number(scNumStr) || 0;
            const gradeLetter = grStr || (scNum >= 90 ? "A" : scNum >= 80 ? "B" : "C");
            const gradeBoxCls =
              scNum >= 90
                ? "bg-emerald-600 text-white"
                : scNum >= 80
                ? "bg-amber-500 text-white"
                : "bg-rose-600 text-white";
            const statusLabel =
              scNum >= 95 ? "매우 우수" : scNum >= 90 ? "우수 (A등급)" : scNum >= 80 ? "양호 (B등급)" : "주의 필요";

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
              <div className="bg-slate-50 border border-slate-200/90 rounded-2xl p-4 sm:p-5 space-y-3">
                {/* 상단 행: 최신 점수 + 최종 점검일 + 최근 위반 건수 */}
                <div className="flex items-center justify-between gap-3">
                  <div className="flex items-center gap-4 min-w-0">
                    <div
                      className={`w-14 h-14 sm:w-16 sm:h-16 rounded-2xl flex items-center justify-center text-2xl sm:text-3xl font-black shadow-sm shrink-0 ${gradeBoxCls}`}
                    >
                      {gradeLetter}
                    </div>
                    <div className="min-w-0">
                      <div className="flex items-baseline gap-2 flex-wrap">
                        <span className="text-3xl sm:text-4xl font-black text-slate-900 tabular-nums tracking-tight">
                          {scNum}
                          <span className="text-lg font-bold text-slate-400">/100</span>
                        </span>
                        <span className="text-sm font-extrabold text-emerald-700">
                          · {statusLabel}
                        </span>
                      </div>
                      <p className="text-xs sm:text-sm text-slate-500 mt-1 tabular-nums">
                        최종 점검일: {item.updated_date}
                      </p>
                    </div>
                  </div>

                  {latestViolationsCount !== null && (
                    <span className="shrink-0 text-[11px] sm:text-xs font-medium text-slate-500 tabular-nums">
                      최근 위반 {latestViolationsCount}건
                    </span>
                  )}
                </div>

                {/* 하단 행: 총 검사 기록 · 평균 점수 + 전체 누적 위반 건수 */}
                <div className="pt-2.5 border-t border-slate-200/80 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500 tabular-nums">
                  <span>
                    총 {Math.max(1, inspCount)}건의 검사 기록
                    {avgScore && (
                      <>
                        {" · "}
                        <strong className="font-bold text-slate-700">평균 점수: {avgScore}점</strong>
                      </>
                    )}
                  </span>
                  {entries.length > 0 && (
                    <span className="text-[11px] sm:text-xs font-medium text-slate-500">
                      전체 누적 위반 {totalViolationsCount}건
                    </span>
                  )}
                </div>
              </div>
            );
          })()}

          <div className="flex flex-wrap items-center gap-2 pt-1">
            <a
              href={officialUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="px-4 py-2.5 rounded-xl bg-emerald-700 text-white text-xs font-bold hover:bg-emerald-800 transition"
            >
              {isGda
                ? "🌾 농무부(GDA) 공식 라이선스 조회 ↗"
                : "🏛️ 보건국 공식 원본 리포트 열기 ↗"}
            </a>
            <a
              href={mapUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="px-4 py-2.5 rounded-xl bg-slate-100 text-slate-800 border border-slate-300 text-xs font-bold hover:bg-slate-200 transition"
            >
              📍 구글 지도에서 보기 ↗
            </a>
          </div>
        </section>
        {/* 2. 회차별 검사 이력 & 위반 조항 상세 리스트 */}
        {hasScore && entries.length > 0 && (
          <section className="space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-extrabold text-slate-900">
                📋 공식 위생점검 이력 및 감점 사유 ({entries.length}회)
              </h2>
              <span className="text-xs text-slate-400">최신순 정렬</span>
            </div>

            {entries.map((entry, idx) => {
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
                  className="bg-white rounded-2xl border border-slate-200/90 shadow-sm p-4 sm:p-5 space-y-3"
                >
                  <div className="flex items-center justify-between gap-2 border-b border-slate-100 pb-3">
                    <div className="flex items-center gap-2.5">
                      <span
                        className={`px-3 py-1 rounded-lg text-xs font-extrabold border tabular-nums ${badgeCls}`}
                      >
                        {entry.grade} / {entry.score}
                      </span>
                      <div>
                        <p className="text-sm font-extrabold text-slate-900 tabular-nums">
                          {entry.date}
                        </p>
                        <p className="text-[11px] text-slate-400">
                          {entry.inspection_type === "Follow-Up"
                            ? "재검 (Follow-Up Inspection)"
                            : "정기 위생점검 (Routine Inspection)"}
                        </p>
                      </div>
                    </div>

                    <span
                      className={`px-2.5 py-1 rounded-full text-xs font-bold ${
                        vCount > 0
                          ? "bg-amber-50 text-amber-800 border border-amber-200"
                          : "bg-emerald-50 text-emerald-700 border border-emerald-200"
                      }`}
                    >
                      {vCount > 0 ? `위반·시정 ${vCount}건` : "감점 없음 (0건)"}
                    </span>
                  </div>

                  {entry.summary_ko && (
                    <p className="text-xs text-slate-600 leading-relaxed">
                      {entry.summary_ko}
                    </p>
                  )}

                  {violations.length > 0 && (
                    <div className="space-y-2.5">
                      {violations.map((v, vIdx) => {
                        if (typeof v === "string") {
                          return (
                            <div
                              key={vIdx}
                              className="p-3 rounded-xl bg-slate-50 border border-slate-200/80 text-xs text-slate-700"
                            >
                              {v}
                            </div>
                          );
                        }
                        const vd = v as ViolationDetail;
                        return (
                          <div
                            key={vIdx}
                            className="p-3.5 rounded-xl bg-slate-50/80 border border-slate-200/90 space-y-1.5"
                          >
                            <div className="flex items-start justify-between gap-2">
                              <p className="text-xs sm:text-sm font-bold text-slate-900">
                                {vd.title_ko}
                              </p>
                              <div className="flex items-center gap-1 shrink-0">
                                {vd.is_critical && (
                                  <span className="px-2 py-0.5 rounded bg-rose-50 border border-rose-200 text-rose-700 text-[10px] font-bold">
                                    위험 항목
                                  </span>
                                )}
                                {vd.points_deducted > 0 && (
                                  <span className="px-2 py-0.5 rounded bg-white border border-slate-200 text-slate-700 text-[10px] font-bold tabular-nums">
                                    -{vd.points_deducted}점
                                  </span>
                                )}
                              </div>
                            </div>
                            {vd.comment_ko && (
                              <p className="text-xs text-slate-600 whitespace-pre-line leading-relaxed">
                                {vd.comment_ko}
                              </p>
                            )}
                            {vd.code && (
                              <p className="text-[11px] font-mono text-slate-400">
                                조항 코드: {vd.code}
                              </p>
                            )}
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
        {!hasScore && isGda && (
          <section className="bg-indigo-50/70 border border-indigo-200/80 rounded-2xl p-5 space-y-2">
            <h2 className="text-sm font-extrabold text-indigo-950">
              🌾 조지아주 농무부(GDA) 정식 식품영업 허가 업소
            </h2>
            {cleanPermit && (
              <p className="text-xs font-bold text-indigo-800">
                허가번호: #{cleanPermit} {gdaExpiry ? `· 유효기간: ${gdaExpiry}` : ""}
              </p>
            )}
            <p className="text-xs text-indigo-900/90 leading-relaxed">
              떡집·베이커리·반찬·정육·마트 등은 일반 식당 보건국(DPH) 숫자 점수제 대신 조지아 농무부(GDA) 식품안전국 관할로 정기 위생점검을 받습니다.
            </p>
          </section>
        )}

        {/* 3. 같은 도시 인근 A등급 우수 한인 업소 추천 */}
        {nearbyGood.length > 0 && (
          <section className="space-y-3">
            <h2 className="text-base font-extrabold text-slate-900">
              ✨ {item.city_ko} 인근 A등급(90점 이상) 한인 업소
            </h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
              {nearbyGood.map((nb) => (
                <Link
                  key={nb.id}
                  href={`/restaurants/${nb.id}`}
                  className="bg-white rounded-xl p-3.5 border border-slate-200/90 shadow-sm hover:border-emerald-300 transition flex items-center justify-between gap-2"
                >
                  <div className="min-w-0">
                    <p className="text-sm font-bold text-slate-900 truncate">
                      {nb.ko_name}
                    </p>
                    <p className="text-[11px] text-slate-500 truncate mt-0.5">
                      {nb.address}
                    </p>
                  </div>
                  <span
                    className={`shrink-0 px-2.5 py-1 rounded-full text-xs font-bold border tabular-nums ${getBadgeStyle(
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
        <footer className="bg-white rounded-2xl p-4 border border-slate-200/80 text-[11px] text-slate-500 leading-relaxed space-y-1">
          <p className="font-bold text-slate-700">공공데이터 출처 및 면책 고지</p>
          <p>
            본 페이지의 위생점수 및 인허가 정보는 조지아주 보건국(GA DPH·GNR) 및 조지아 농무부(GDA)가 공개한 공식 기록을 바탕으로 제공되며, 특정 점검 시점의 결과입니다. 본 사이트는 해당 정부 기관이나 개별 업소와 제휴·보증 관계가 아니며, 가장 정확한 원문은 상단 공식 조회 링크에서 확인하실 수 있습니다.
          </p>
        </footer>
      </main>
    </div>
  );
}
