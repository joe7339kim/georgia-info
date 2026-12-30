import { NextRequest, NextResponse } from 'next/server';
import { allInfoData, inspectionHistory } from '../../../../../../data';
import type { InspectionRecord } from '../../../../../lib/types';

export const maxDuration = 10;

interface CheckResponse {
  status: 'up_to_date' | 'updated' | 'skipped' | 'fallback';
  hasUpdate: boolean;
  checkedAt: string;
  latestRecord?: InspectionRecord;
  score_or_grade?: string;
  updated_date?: string;
  message?: string;
}

const memoryCache = new Map<string, { expiresAt: number; payload: CheckResponse }>();
const CACHE_TTL_MS = 24 * 60 * 60 * 1000; // 24시간 스로틀 캐시

const MONTHS: Record<string, string> = {
  january: '01', jan: '01',
  february: '02', feb: '02',
  march: '03', mar: '03',
  april: '04', apr: '04',
  may: '05',
  june: '06', jun: '06',
  july: '07', jul: '07',
  august: '08', aug: '08',
  september: '09', sep: '09', sept: '09',
  october: '10', oct: '10',
  november: '11', nov: '11',
  december: '12', dec: '12',
};

function normalizeDate(raw: string): string {
  const mdy = raw.match(/(\d{1,2})[-/](\d{1,2})[-/](\d{4})/);
  if (mdy) {
    return `${mdy[3]}-${mdy[1].padStart(2, '0')}-${mdy[2].padStart(2, '0')}`;
  }
  const ymd = raw.match(/(\d{4})-(\d{2})-(\d{2})/);
  if (ymd) return ymd[0];

  const textDate = raw.match(/([A-Za-z]+)\s+(\d{1,2}),\s*(\d{4})/);
  if (textDate) {
    const mm = MONTHS[textDate[1].toLowerCase()];
    if (mm) return `${textDate[3]}-${mm}-${textDate[2].padStart(2, '0')}`;
  }
  return '';
}

function calcGrade(score: number): string {
  if (score >= 90) return 'A';
  if (score >= 80) return 'B';
  if (score >= 70) return 'C';
  return 'U';
}

function translateSummaryQuick(rawViolations: string[], score: number): string {
  if (rawViolations.length === 0) {
    return score >= 100
      ? '해당 점검에서 지적된 위반 사항이 없습니다.'
      : '최신 보건국 점검 점수가 반영되었습니다. 세부 조항은 공식 원본 리포트에서 확인하실 수 있습니다.';
  }
  const rules: Array<[RegExp, string]> = [
    [/temperature|cold hold|hot hold|41|135/i, '식자재 보관 온도 기준 준수'],
    [/handwash|hand sink|soap|paper towel/i, '손 씻기 세면대 및 위생 용품 관리'],
    [/sanitizer|chlorine|quaternary|ppm/i, '식기 소독액 농도 기준 관리'],
    [/label|date mark|covered|stored/i, '식자재 라벨링 및 밀폐 보관 관리'],
    [/clean|debris|grease|floor|wall/i, '조리실 및 설비 청결 상태 관리'],
    [/pest|insect|rodent|fly/i, '해충 유입 방지 및 위생 관리'],
  ];

  const matched = new Set<string>();
  const joined = rawViolations.join(' ');
  for (const [regex, label] of rules) {
    if (regex.test(joined)) matched.add(label);
  }

  if (matched.size > 0) {
    return `정기 점검 결과 총 ${rawViolations.length}건 지적 (${Array.from(matched).slice(0, 3).join(', ')})`;
  }
  return `정기 점검 결과 총 ${rawViolations.length}건의 위반/시정 사항이 기록되었습니다.`;
}

/**
 * 귀넷 카운티 보건국 (myhealthdepartment.com) HTML 직접 조회
 */
async function fetchGwinnettLatest(permitId: string): Promise<InspectionRecord | null> {
  const baseUrl = 'https://' + 'inspections.myhealthdepartment' + '.com/gwinnett-ga';
  const url = `${baseUrl}/permit/?permitID=${encodeURIComponent(permitId)}`;
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 6500);

  try {
    const res = await fetch(url, {
      signal: controller.signal,
      headers: {
        'User-Agent':
          'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
        Accept: 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.9',
      },
      cache: 'no-store',
    });

    if (!res.ok) return null;
    const html = await res.text();
    const plain = html.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ');

    // 귀넷 포털 실제 카드 패턴: "December 28, 2026 | 95 A" 또는 숫자 날짜
    const cardMatch =
      plain.match(/([A-Za-z]+\s+\d{1,2},\s+\d{4})\s*\|?\s*\b(100|[5-9]\d)\s*([ABCU])\b/) ||
      plain.match(/(\d{1,2}\/\d{1,2}\/\d{4}|\d{4}-\d{2}-\d{2})\s*\|?\s*\b(100|[5-9]\d)\s*\/?\s*([ABCU])\b/);

    if (!cardMatch) return null;

    const date = normalizeDate(cardMatch[1]);
    const score = Number(cardMatch[2]);
    const grade = cardMatch[3] || calcGrade(score);
    if (!date || Number.isNaN(score)) return null;

    const inspType = /follow[-\s]?up/i.test(cardMatch[0]) ? 'Follow-Up' : 'Routine';

    return {
      date,
      score,
      grade,
      inspection_type: inspType,
      violation_count: 0,
      summary_ko: translateSummaryQuick([], score),
      summary_en: 'Latest inspection score synced from Gwinnett Health.',
      violations: [],
    };
  } catch {
    return null;
  } finally {
    clearTimeout(timeout);
  }
}
/**
 * 조지아 주정부 보건국 (GA DPH - FSP 허가번호 조회)
 */
async function fetchGaDphLatest(permitNumber: string, county: string): Promise<InspectionRecord | null> {
    const host = 'https://' + 'ga.healthinspections' + '.us';
    const url = `${host}/stateofgeorgia/search.cfm?permit=${encodeURIComponent(permitNumber)}`;
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 6500);
  
    try {
      const res = await fetch(url, {
        signal: controller.signal,
        headers: {
          'User-Agent':
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
          Accept: 'text/html,application/xhtml+xml',
          Referer: `${host}/${county.toLowerCase()}/`,
        },
        cache: 'no-store',
      });
  
      if (!res.ok) return null;
      const html = await res.text();
      const plain = html.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ');
  
      const dateMatch = plain.match(/(\d{1,2}[-/]\d{1,2}[-/]\d{4})/);
      const scoreMatch =
        plain.match(/CURRENT\s*SCORE[^\d]{0,20}\b(100|[5-9]\d)\b/i) ||
        plain.match(/\b(100|[5-9]\d)\s+([ABCU])\b/);
  
      if (!dateMatch || !scoreMatch) return null;
  
      const date = normalizeDate(dateMatch[1]);
      const score = Number(scoreMatch[1]);
      if (!date || Number.isNaN(score)) return null;
  
      return {
        date,
        score,
        grade: calcGrade(score),
        inspection_type: 'Routine',
        violation_count: 0,
        summary_ko: translateSummaryQuick([], score),
        summary_en: 'Latest inspection score synced from Georgia DPH.',
        violations: [],
      };
    } catch {
      return null;
    } finally {
      clearTimeout(timeout);
    }
  }
  
  export async function GET(
    _req: NextRequest,
    context: { params: Promise<{ id: string }> }
  ) {
    const { id } = await context.params;
    const now = Date.now();
  
    // 1. 인메모리 24시간 스로틀 캐시 확인
    const cached = memoryCache.get(id);
    if (cached && cached.expiresAt > now) {
      return NextResponse.json(cached.payload, {
        headers: {
          'Cache-Control': 'public, s-maxage=86400, stale-while-revalidate=3600',
          'X-Cache-Status': 'HIT',
        },
      });
    }
  
    // 2. allInfoData에서 업소 조회
    const restaurant = (allInfoData as Array<Record<string, any>>).find(
      (item) => String(item.id) === String(id)
    );
  
    if (!restaurant) {
      return NextResponse.json(
        { status: 'skipped', hasUpdate: false, checkedAt: new Date().toISOString(), message: '업소 정보 없음' },
        { status: 404 }
      );
    }
  
    const permit = String(restaurant.permit_number || '').trim();
    const county = String(restaurant.county || '').trim();
    const savedDate = String(restaurant.updated_date || '').trim();
  
    // 농무부(GDA) 또는 허가번호 미등록 업소는 제외
    if (!permit || permit.startsWith('GDA-')) {
      const skippedPayload: CheckResponse = {
        status: 'skipped',
        hasUpdate: false,
        checkedAt: new Date().toISOString(),
        message: permit.startsWith('GDA-') ? '조지아 농무부(GDA) 정기 허가 업소' : '보건국 허가번호 미연동 업소',
      };
      return NextResponse.json(skippedPayload);
    }
  
    // 최근 48시간 이내 정기 배치로 이미 갱신된 업소는 외부 호출 생략
    if (savedDate) {
      const diffDays = (now - new Date(savedDate).getTime()) / (1000 * 60 * 60 * 24);
      if (diffDays >= 0 && diffDays < 2) {
        const recentPayload: CheckResponse = {
          status: 'up_to_date',
          hasUpdate: false,
          checkedAt: new Date().toISOString(),
          updated_date: savedDate,
          score_or_grade: restaurant.score_or_grade,
        };
        memoryCache.set(id, { expiresAt: now + CACHE_TTL_MS, payload: recentPayload });
        return NextResponse.json(recentPayload, {
          headers: { 'Cache-Control': 'public, s-maxage=86400, stale-while-revalidate=3600' },
        });
      }
    }
  
    // 3. 관할 보건국 포털 실시간 조회
    const isGwinnett = county.toLowerCase() === 'gwinnett' && permit.length >= 32;
    const latestRecord = isGwinnett
      ? await fetchGwinnettLatest(permit)
      : await fetchGaDphLatest(permit, county);
  
    // 차단(403) 또는 타임아웃 시 기존 정적 데이터 안전 유지
    if (!latestRecord) {
      const fallbackPayload: CheckResponse = {
        status: 'fallback',
        hasUpdate: false,
        checkedAt: new Date().toISOString(),
        updated_date: savedDate,
        score_or_grade: restaurant.score_or_grade,
      };
      memoryCache.set(id, { expiresAt: now + 6 * 60 * 60 * 1000, payload: fallbackPayload });
      return NextResponse.json(fallbackPayload);
    }
  
    // 4. 기존 이력 대비 신규 검사 여부 판별
    const historyMap = inspectionHistory as Record<string, InspectionRecord[]>;
    const existingHistory = historyMap[id] || [];
    const latestKnownDate = existingHistory[0]?.date || savedDate;
    const hasNewerInspection = Boolean(
      latestRecord.date && (!latestKnownDate || latestRecord.date > latestKnownDate)
    );
  
    const responsePayload: CheckResponse = hasNewerInspection
      ? {
          status: 'updated',
          hasUpdate: true,
          checkedAt: new Date().toISOString(),
          latestRecord,
          score_or_grade: `${latestRecord.score} / ${latestRecord.grade}`,
          updated_date: latestRecord.date,
        }
      : {
          status: 'up_to_date',
          hasUpdate: false,
          checkedAt: new Date().toISOString(),
          updated_date: latestKnownDate,
          score_or_grade: restaurant.score_or_grade,
        };
  
    memoryCache.set(id, { expiresAt: now + CACHE_TTL_MS, payload: responsePayload });
  
    return NextResponse.json(responsePayload, {
      headers: {
        'Cache-Control': 'public, s-maxage=86400, stale-while-revalidate=3600',
      },
    });
  }
  