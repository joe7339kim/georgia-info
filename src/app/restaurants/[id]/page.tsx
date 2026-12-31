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

  const avgStr =
    typeof item.avg_score === "number"
      ? ` (다회차 평균 ${item.avg_score.toFixed(1)}점)`
      : "";
  const violations: string[] = Array.isArray(item.latest_violations_summary)
    ? item.latest_violations_summary.filter(
        (v: string) =>
          v &&
          !v.includes("지적된 위반 사항이 없습니다") &&
          !v.includes("원본 리포트에서 확인")
      )
    : [];
  const violationNote =
    violations.length > 0
      ? ` 주요 점검 항목: ${violations.slice(0, 2).join(", ")}.`
      : "";

  const title = `${item.ko_name} (${item.en_name}) 위생점수 ${item.score_or_grade} - ${item.city_ko}`;
  const description = `${item.city_ko}(${item.county}) 소재 ${item.ko_name}의 조지아 보건국·농무부 공식 검사 점수 ${item.score_or_grade}${avgStr} 및 상세 이력.${violationNote}`;
  const pageUrl = ["https://georgia-info.vercel.app", "restaurants", item.id].join("/");

  return {
    title,
    description,
    alternates: {
      canonical: pageUrl,
    },
    openGraph: {
      title,
      description,
      url: pageUrl,
      type: "website",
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

  const numericScore = extractNumericScore(item);
  const hasScore = numericScore !== null;
  const isGda = isGdaItem(item);
  const entries = historyMap[item.id] || [];

  const [rawGdaNum, gdaExpiry] = String(item.permit_number || "").split("|");
  const cleanPermit = String(rawGdaNum || "")
    .replace(/^GDA-/i, "")
    .trim();

  const officialUrl =
  (item.report_url && !item.report_url.includes("LicenseSearch")
    ? item.report_url
    : "") ||
  (isGda
    ? ["https://agr" + ".georgia.gov", "search-licenses"].join("/")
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

    const jsonLd: Record<string, any> = {
      "@context": "https://schema.org",
      "@type": "Restaurant",
      name: item.ko_name,
      alternateName: item.en_name,
      url: ["https://georgia-info.vercel.app", "restaurants", item.id].join("/"),
      address: {
        "@type": "PostalAddress",
        streetAddress: item.address || "",
        addressLocality: item.city || "",
        addressRegion: "GA",
        addressCountry: "US",
      },
      ...(item.phone ? { telephone: item.phone } : {}),
      ...(hasScore && numericScore !== null
        ? {
            aggregateRating: {
              "@type": "AggregateRating",
              ratingValue:
                typeof item.avg_score === "number"
                  ? Number(item.avg_score.toFixed(1))
                  : numericScore,
              bestRating: 100,
              worstRating: 0,
              ratingCount: Math.max(1, Number(item.inspection_count) || 1),
            },
          }
        : {}),
    };  

  return (
    <div className="min-h-screen bg-[#F8FAFC] text-slate-900 pb-20">
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
      />

      <header className="bg-white border-b border-slate-200/80">
        <div className="max-w-3xl mx-auto px-4 py-4 flex items-center justify-between gap-2">
          <Link
            href="/"
            className="inline-flex items-center gap-1.5 text-sm font-bold text-slate-700 hover:text-emerald-700 transition"
          >
            ← 전체 한인 식당 위생조회 홈
          </Link>
          <span className="text-xs font-semibold text-slate-400">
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
