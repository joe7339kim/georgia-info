import React, { Suspense } from "react";
import Link from "next/link";
import { notFound } from "next/navigation";
import type { Metadata } from "next";
import { allInfoData as rawData, inspectionHistory } from "../../../../data";
import { extractNumericScore, isGdaItem } from "../../../lib/infoHelpers";
import type { InspectionRecord } from "../../../lib/types";
import RestaurantDetailClient from "../../../components/RestaurantDetailClient";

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

      <RestaurantDetailClient
        item={item}
        initialEntries={entries}
        hasScore={hasScore}
        isGda={isGda}
        cleanPermit={cleanPermit}
        gdaExpiry={gdaExpiry}
        officialUrl={officialUrl}
        mapUrl={mapUrl}
        nearbyGood={nearbyGood}
      />
    </div>
  );
}
