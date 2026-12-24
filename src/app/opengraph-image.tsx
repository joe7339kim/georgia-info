import { ImageResponse } from "next/og";

//export const runtime = "edge";
export const alt = "조지아 한인 생활정보 - 식당 위생, 학교·학군, 병원·의료";
export const size = {
  width: 1200,
  height: 630,
};
export const contentType = "image/png";

export default function Image() {
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          backgroundColor: "#f3eee4",
          padding: "64px 72px",
          fontFamily: "sans-serif",
        }}
      >
        {/* 상단 뱃지 */}
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: "12px",
          }}
        >
          <div
            style={{
              backgroundColor: "#1f2937",
              color: "#f3eee4",
              fontSize: 24,
              fontWeight: 700,
              padding: "10px 22px",
              borderRadius: "999px",
              letterSpacing: "1px",
            }}
          >
            GWINNETT · FULTON · FORSYTH · DEKALB
          </div>
        </div>

        {/* 중앙 메인 타이틀 */}
        <div
          style={{
            display: "flex",
            flexDirection: "column",
            gap: "20px",
          }}
        >
          <div
            style={{
              fontSize: 76,
              fontWeight: 800,
              color: "#111827",
              lineHeight: 1.15,
              letterSpacing: "-1.5px",
            }}
          >
            조지아 한인 생활정보
          </div>
          <div
            style={{
              fontSize: 34,
              fontWeight: 500,
              color: "#4b5563",
              lineHeight: 1.4,
            }}
          >
            둘루스 · 존스크릭 · 스와니 · 뷰포드 · 알파레타 통합 조회
          </div>
        </div>

        {/* 하단 3대 핵심 카테고리 카드 */}
        <div
          style={{
            display: "flex",
            gap: "24px",
          }}
        >
          <div
            style={{
              flex: 1,
              backgroundColor: "#ffffff",
              border: "2px solid #e5e0d5",
              borderRadius: "20px",
              padding: "24px 28px",
              display: "flex",
              flexDirection: "column",
              gap: "8px",
            }}
          >
            <div style={{ fontSize: 28, fontWeight: 700, color: "#111827" }}>
              🍽️ 식당 위생점수
            </div>
            <div style={{ fontSize: 22, color: "#6b7280" }}>
              보건국 공식 A/B등급·점수
            </div>
          </div>

          <div
            style={{
              flex: 1,
              backgroundColor: "#ffffff",
              border: "2px solid #e5e0d5",
              borderRadius: "20px",
              padding: "24px 28px",
              display: "flex",
              flexDirection: "column",
              gap: "8px",
            }}
          >
            <div style={{ fontSize: 28, fontWeight: 700, color: "#111827" }}>
              🏫 학교 · 학군
            </div>
            <div style={{ fontSize: 22, color: "#6b7280" }}>
              공립학교 성적 · 영재·ESOL
            </div>
          </div>

          <div
            style={{
              flex: 1,
              backgroundColor: "#ffffff",
              border: "2px solid #e5e0d5",
              borderRadius: "20px",
              padding: "24px 28px",
              display: "flex",
              flexDirection: "column",
              gap: "8px",
            }}
          >
            <div style={{ fontSize: 28, fontWeight: 700, color: "#111827" }}>
              🏥 한인 병원·의료
            </div>
            <div style={{ fontSize: 22, color: "#6b7280" }}>
              7개 진료과 한인 의료진 검색
            </div>
          </div>
        </div>
      </div>
    ),
    {
      ...size,
    }
  );
}
