'use client';

import React, { useCallback, useState } from 'react';
import LiveInspectionChecker, {
  LiveInspectionRecord,
  LiveUpdatePayload,
} from '@/components/LiveInspectionChecker';

interface RestaurantDetailClientProps {
  restaurant: Record<string, any>;
  initialHistory: LiveInspectionRecord[];
}

export default function RestaurantDetailClient({
  restaurant,
  initialHistory,
}: RestaurantDetailClientProps) {
  const [scoreOrGrade, setScoreOrGrade] = useState<string>(
    restaurant.score_or_grade || ''
  );
  const [updatedDate, setUpdatedDate] = useState<string>(
    restaurant.updated_date || ''
  );
  const [history, setHistory] = useState<LiveInspectionRecord[]>(
    initialHistory || []
  );

  const handleLiveUpdate = useCallback((payload: LiveUpdatePayload) => {
    setScoreOrGrade(payload.score_or_grade);
    setUpdatedDate(payload.updated_date);
    setHistory((prev) => {
      const exists = prev.some((item) => item.date === payload.latestRecord.date);
      if (exists) {
        return prev.map((item) =>
          item.date === payload.latestRecord.date ? payload.latestRecord : item
        );
      }
      return [payload.latestRecord, ...prev].slice(0, 5);
    });
  }, []);

  const [scoreText, gradeText] = scoreOrGrade.includes('/')
    ? scoreOrGrade.split('/').map((s) => s.trim())
    : [scoreOrGrade, ''];

  return (
    <div className="space-y-5">
      {/* 1. 실시간 최신 검사 동기화 상태 배너 */}
      <LiveInspectionChecker
        restaurantId={String(restaurant.id)}
        permitNumber={restaurant.permit_number}
        initialUpdatedDate={updatedDate}
        onUpdateDetected={handleLiveUpdate}
      />

      {/* 2. 최신 위생 점수 & 등급 요약 카드 */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-xs font-medium text-slate-500">최신 위생 점검 결과</p>
            <div className="mt-1 flex items-baseline gap-2.5">
              <span className="text-3xl font-extrabold tracking-tight text-slate-900">
                {scoreText || '점수 미등록'}
              </span>
              {gradeText && (
                <span
                  className={`rounded-lg px-2.5 py-0.5 text-sm font-bold ${
                    gradeText === 'A'
                      ? 'bg-emerald-100 text-emerald-800'
                      : gradeText === 'B'
                      ? 'bg-amber-100 text-amber-800'
                      : 'bg-rose-100 text-rose-800'
                  }`}
                >
                  {gradeText} 등급
                </span>
              )}
            </div>
          </div>
          {updatedDate && (
            <div className="text-right text-xs text-slate-500">
              <span className="block text-[11px] text-slate-400">최근 점검일</span>
              <span className="font-semibold text-slate-700">{updatedDate}</span>
            </div>
          )}
        </div>
      </div>

      {/* 3. 최근 검사 이력 & 위반 내역 타임라인 */}
      <section className="space-y-3">
        <h2 className="text-base font-bold text-slate-900">
          최근 위생 점검 이력 ({history.length}회)
        </h2>

        {history.length === 0 ? (
          <div className="rounded-xl border border-dashed border-slate-200 bg-slate-50 p-6 text-center text-sm text-slate-500">
            등록된 상세 점검 이력이 없습니다.
          </div>
        ) : (
          <div className="space-y-3">
            {history.map((record, idx) => (
              <article
                key={`${record.date}-${idx}`}
                className="rounded-xl border border-slate-200 bg-white p-4 shadow-2xs"
              >
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="font-bold text-slate-900">{record.date}</span>
                    {record.inspection_type && (
                      <span className="rounded-md bg-slate-100 px-2 py-0.5 text-xs text-slate-600">
                        {record.inspection_type}
                      </span>
                    )}
                    {idx === 0 && (
                      <span className="rounded-md bg-sky-100 px-2 py-0.5 text-[11px] font-semibold text-sky-700">
                        최신
                      </span>
                    )}
                  </div>
                  <span className="text-sm font-extrabold text-slate-900">
                    {record.score}점 / {record.grade}
                  </span>
                </div>

                {record.summary_ko && (
                  <p className="mt-2 text-sm text-slate-700">{record.summary_ko}</p>
                )}

                {record.violations && record.violations.length > 0 && (
                  <ul className="mt-3 space-y-2 border-t border-slate-100 pt-3">
                    {record.violations.map((v: any, vIdx: number) => (
                      <li
                        key={vIdx}
                        className="rounded-lg bg-slate-50 p-2.5 text-xs text-slate-700"
                      >
                        <div className="font-semibold text-slate-900">
                          {v.title_ko || v.code || '위생 지적 항목'}
                        </div>
                        <p className="mt-1 whitespace-pre-line text-slate-600">
                          {v.comment_ko || v.description_ko || v.description}
                        </p>
                      </li>
                    ))}
                  </ul>
                )}
              </article>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
