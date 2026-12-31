'use client';

import React, { useEffect, useState } from 'react';
import type { InspectionRecord } from '../lib/types';

export interface LiveUpdatePayload {
  score_or_grade: string;
  updated_date: string;
  latestRecord: InspectionRecord;
}

interface LiveInspectionCheckerProps {
  restaurantId: string;
  permitNumber?: string;
  initialUpdatedDate?: string;
  onUpdateDetected?: (payload: LiveUpdatePayload) => void;
  compact?: boolean;
}

type SyncState = 'checking' | 'up_to_date' | 'updated' | 'hidden';

export default function LiveInspectionChecker({
  restaurantId,
  permitNumber,
  initialUpdatedDate,
  onUpdateDetected,
  compact = false,
}: LiveInspectionCheckerProps) {
  const [syncState, setSyncState] = useState<SyncState>(() => {
    if (!permitNumber || permitNumber.startsWith('GDA-')) return 'hidden';
    return 'checking';
  });
  const [newDate, setNewDate] = useState<string>('');
  const [fadingOut, setFadingOut] = useState<boolean>(false);

  useEffect(() => {
    if (!restaurantId || !permitNumber || permitNumber.startsWith('GDA-')) {
      setSyncState('hidden');
      return;
    }

    setFadingOut(false);
    setSyncState('checking');

    let isMounted = true;
    const controller = new AbortController();

    async function verifyLatestInspection() {
      try {
        const res = await fetch(
          `/api/restaurants/${encodeURIComponent(restaurantId)}/check`,
          { signal: controller.signal }
        );

        if (!res.ok) {
          if (isMounted) setSyncState('up_to_date');
          return;
        }

        const data = await res.json();
        if (!isMounted) return;

        if (data.status === 'skipped') {
          setSyncState('hidden');
          return;
        }

        if (data.hasUpdate && data.latestRecord) {
          setNewDate(data.updated_date || data.latestRecord.date);
          setSyncState('updated');
          onUpdateDetected?.({
            score_or_grade: data.score_or_grade,
            updated_date: data.updated_date,
            latestRecord: data.latestRecord,
          });
        } else {
          setSyncState('up_to_date');
        }
      } catch (err: any) {
        if (err?.name !== 'AbortError' && isMounted) {
          setSyncState('up_to_date');
        }
      }
    }

    verifyLatestInspection();

    return () => {
      isMounted = false;
      controller.abort();
    };
  }, [restaurantId, permitNumber, onUpdateDetected]);

  // 'up_to_date' 또는 'updated' 상태 진입 시 3초 후 페이드 아웃 및 공간 제거
  useEffect(() => {
    if (syncState !== 'up_to_date' && syncState !== 'updated') return;

    const fadeTimer = setTimeout(() => {
      setFadingOut(true);
    }, 3000);

    const hideTimer = setTimeout(() => {
      setSyncState('hidden');
    }, 3400);

    return () => {
      clearTimeout(fadeTimer);
      clearTimeout(hideTimer);
    };
  }, [syncState]);

  if (syncState === 'hidden') return null;

  const fadeClass = fadingOut ? 'opacity-0 pointer-events-none' : 'opacity-100';
  const baseClass = compact
    ? `px-3 py-2 text-xs rounded-lg border transition-opacity duration-400 flex items-center justify-between gap-2 ${fadeClass}`
    : `px-4 py-2.5 text-xs sm:text-sm rounded-xl border transition-opacity duration-400 flex items-center justify-between gap-2 ${fadeClass}`;

  if (syncState === 'checking') {
    return (
      <div
        role="status"
        aria-live="polite"
        className={`${baseClass} bg-sky-50/80 border-sky-200 text-sky-800`}
      >
        <div className="flex items-center gap-2 font-medium">
          <span className="inline-block h-3.5 w-3.5 animate-spin rounded-full border-2 border-sky-600 border-t-transparent" />
          <span>보건국 최신 점검 기록을 확인하고 있습니다...</span>
        </div>
        {initialUpdatedDate && (
          <span className="text-[11px] text-sky-600/80 shrink-0">
            기준일 {initialUpdatedDate}
          </span>
        )}
      </div>
    );
  }

  if (syncState === 'updated') {
    return (
      <div
        role="status"
        aria-live="polite"
        className={`${baseClass} bg-emerald-50 border-emerald-300 text-emerald-900 shadow-xs`}
      >
        <div className="flex items-center gap-2 font-semibold">
          <span className="inline-flex h-2 w-2 rounded-full bg-emerald-500 animate-ping" />
          <span>✨ 방금 최신 점검 결과({newDate})가 확인되어 반영되었습니다!</span>
        </div>
        <span className="rounded-full bg-emerald-600 px-2 py-0.5 text-[10px] font-bold text-white shrink-0">
          LIVE 갱신
        </span>
      </div>
    );
  }

  return (
    <div
      role="status"
      className={`${baseClass} bg-slate-50 border-slate-200/80 text-slate-600`}
    >
      <div className="flex items-center gap-1.5 font-medium">
        <span className="text-emerald-600 font-bold">✓</span>
        <span>최신 보건국 기록과 일치합니다</span>
      </div>
      {initialUpdatedDate && (
        <span className="text-[11px] text-slate-400 shrink-0">
          최근 점검 {initialUpdatedDate}
        </span>
      )}
    </div>
  );
}
