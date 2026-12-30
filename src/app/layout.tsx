import type { Metadata, Viewport } from "next";
import "./globals.css";
import { Analytics } from "@vercel/analytics/react";

export const metadata: Metadata = {
  metadataBase: new URL("https://vercel.app"),
  title: {
    default: "조지아 한인 식당 위생·인허가 조회 | 보건국 위생점수 & 농무부 GDA",
    template: "%s | 조지아 한인 식당 위생조회",
  },
  description:
    "둘루스·스와니·존스크릭·도라빌·뷰포드 한인 식당의 조지아 보건국(GNR·DPH) 최신 위생점수, 감점 사유, 농무부(GDA) 정식 인허가 정보를 한곳에서 확인하세요.",
  keywords: [
    "조지아 한인 식당",
    "애틀랜타 한인 식당",
    "둘루스 식당 위생점수",
    "스와니 식당 위생",
    "존스크릭 식당 위생점수",
    "귀넷 보건국 위생점수",
    "조지아 농무부 GDA",
    "조지아 한인 생활정보",
  ],
  openGraph: {
    type: "website",
    locale: "ko_KR",
    url: "https://vercel.app",
    siteName: "조지아 한인 식당 위생·인허가 조회",
    title: "조지아 한인 식당 위생·인허가 조회 | 보건국 점수 & 감점 내역",
    description:
      "둘루스·스와니·존스크릭 한인 식당의 최신 위생점수, 과거 점검 이력, 농무부(GDA) 식품영업 인허가를 무료로 조회하세요.",
  },
  twitter: {
    card: "summary_large_image",
    title: "조지아 한인 식당 위생·인허가 조회",
    description:
      "조지아 한인 식당·베이커리·떡집의 공식 보건국 위생점수와 농무부 인허가 현황을 한눈에 확인하세요.",
  },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#F8FAFC",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="ko" className="h-full antialiased">
      <body className="min-h-full bg-[#F8FAFC] text-slate-900">
        {children}
        <Analytics />
      </body>
    </html>
  );
}
