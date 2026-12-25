import type { Metadata, Viewport } from "next";
import "./globals.css";
import { Analytics } from "@vercel/analytics/react";

export const metadata: Metadata = {
  metadataBase: new URL("https://georgia-info.vercel.app"),
  title: {
    default: "조지아 한인 생활정보 | 식당 위생·학군·병원 통합 조회",
    template: "%s | 조지아 한인 생활정보",
  },
  description:
    "둘루스·존스크릭·스와니·뷰포드·알파레타의 식당 위생점수, 공립학교 학군(CCRPI), 한인 병원·의료 정보를 한곳에서 검색합니다.",
  keywords: [
    "조지아 한인",
    "애틀랜타 한인",
    "둘루스 식당 위생점수",
    "스와니 식당 위생",
    "조지아 공립학교 학군",
    "애틀랜타 한인 병원",
    "귀넷 보건국",
    "조지아 한인 생활정보",
  ],
  openGraph: {
    type: "website",
    locale: "ko_KR",
    url: "https://georgia-info.vercel.app",
    siteName: "조지아 한인 생활정보",
    title: "조지아 한인 생활정보 | 식당 위생·학군·병원 한눈에 보기",
    description:
      "둘루스·존스크릭·스와니 한인 식당 최신 위생점수, 공립학교 학군, 한인 병원 정보를 한 화면에서 무료로 확인하세요.",
  },
  twitter: {
    card: "summary_large_image",
    title: "조지아 한인 생활정보 | 식당 위생·학군·병원",
    description:
      "둘루스·존스크릭·스와니의 식당 위생, 학교·학군, 병원·의료 정보를 한곳에서 검색합니다.",
  },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#f3eee4",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="ko" className="h-full antialiased">
      <body className="min-h-full">
        {children}
        <Analytics />
      </body>
    </html>
  );
}
