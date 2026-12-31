"use client";

import React, { useState, useEffect } from "react";

interface ReportModalProps {
  isOpen: boolean;
  presetItem: any;
  lang: string;
  onClose: () => void;
  onToast: (msg: string) => void;
}

export default function ReportModal({
  isOpen,
  presetItem,
  lang,
  onClose,
  onToast,
}: ReportModalProps) {
  const [reportType, setReportType] = useState("update");
  const [reportTargetName, setReportTargetName] = useState("");
  const [reportCity, setReportCity] = useState("");
  const [reportDetails, setReportDetails] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!isOpen) return;
    if (presetItem) {
      setReportType("update");
      setReportTargetName(
        lang === "ko"
          ? `${presetItem.ko_name} (${presetItem.en_name})`
          : `${presetItem.en_name} (${presetItem.ko_name})`
      );
      setReportCity(
        lang === "ko"
          ? `${presetItem.city_ko} (${presetItem.address})`
          : `${presetItem.city} (${presetItem.address})`
      );
      setReportDetails("");
    } else {
      setReportType("new");
      setReportTargetName("");
      setReportCity("");
      setReportDetails("");
    }
  }, [isOpen, presetItem, lang]);

  if (!isOpen) return null;
  const isKo = lang === "ko";

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!reportTargetName.trim() || !reportDetails.trim()) {
      onToast(
        isKo
          ? "업소명과 제보 내용을 입력해 주세요."
          : "Please enter the place name and details."
      );
      return;
    }
    setSubmitting(true);
    const typeLabels: Record<string, string> = {
      new: "신규 업소·병원 등록 요청",
      update: "기존 정보(주소·전화·진료과) 수정",
      score: "위생점수·등급 업데이트 제보",
      closed: "폐업·영업종료 신고",
    };

    try {
      const res = await fetch("https://formspree.io/f/xbgyqjyv", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json",
        },
        body: JSON.stringify({
          제보유형: typeLabels[reportType] || reportType,
          업소_학교명: reportTargetName,
          도시_주소: reportCity || "미입력",
          상세내용: reportDetails,
          언어모드: lang,
        }),
      });
      if (res.ok) {
        onClose();
        onToast(
          isKo
            ? "✅ 소중한 제보가 접수되었습니다! 감사합니다."
            : "✅ Thank you! Your report has been submitted."
        );
      } else {
        onToast(
          isKo
            ? "전송 중 오류가 발생했습니다. 잠시 후 다시 시도해 주세요."
            : "Submission failed. Please try again."
        );
      }
    } catch {
      onToast(
        isKo
          ? "네트워크 오류가 발생했습니다. 인터넷 연결을 확인해 주세요."
          : "Network error. Please check your connection."
      );
    } finally {
      setSubmitting(false);
    }
  };
  return (
    <div
      onClick={() => !submitting && onClose()}
      className="fixed inset-0 bg-black/50 flex items-center justify-center p-4 z-[60]"
    >
      <div
        onClick={(e) => e.stopPropagation()}
        className="bg-white rounded-2xl max-w-md w-full p-6 shadow-2xl space-y-4"
      >
        <div className="flex items-start justify-between gap-2">
          <div>
            <p className="text-[11px] font-bold tracking-wider text-emerald-700 uppercase">
              COMMUNITY FEEDBACK
            </p>
            <h3 className="text-lg font-extrabold text-gray-900 mt-0.5">
              {isKo ? "정보 수정 · 신규 업소 제보" : "Suggest Edit or New Place"}
            </h3>
          </div>
          <button
            onClick={() => !submitting && onClose()}
            aria-label="Close report modal"
            className="w-8 h-8 rounded-full bg-gray-100 hover:bg-gray-200 text-gray-600 flex items-center justify-center text-sm font-bold"
          >
            ✕
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-3.5">
          <div>
            <label className="block text-xs font-bold text-gray-700 mb-1.5">
              {isKo ? "제보 유형" : "Report Type"}
            </label>
            <div className="grid grid-cols-2 gap-1.5">
              {[
                {
                  id: "new",
                  ko: "신규 업소 등록",
                  en: "New Place",
                  icon: (
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-3.5 h-3.5 shrink-0">
                      <circle cx="12" cy="12" r="10" />
                      <path d="M8 12h8" />
                      <path d="M12 8v8" />
                    </svg>
                  ),
                },
                {
                  id: "update",
                  ko: "정보·주소 수정",
                  en: "Update Info",
                  icon: (
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-3.5 h-3.5 shrink-0">
                      <path d="M17 3a2.85 2.83 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5Z" />
                      <path d="m15 5 4 4" />
                    </svg>
                  ),
                },
                {
                  id: "score",
                  ko: "위생점수 제보",
                  en: "Health Score",
                  icon: (
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-3.5 h-3.5 shrink-0">
                      <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10" />
                      <path d="m9 12 2 2 4-4" />
                    </svg>
                  ),
                },
                {
                  id: "closed",
                  ko: "폐업·영업종료",
                  en: "Closed",
                  icon: (
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-3.5 h-3.5 shrink-0">
                      <circle cx="12" cy="12" r="10" />
                      <path d="m4.9 4.9 14.2 14.2" />
                    </svg>
                  ),
                },
              ].map((t) => (
                <button
                  type="button"
                  key={t.id}
                  onClick={() => setReportType(t.id)}
                  className={`inline-flex items-center gap-1.5 px-2.5 py-2 rounded-xl border text-xs font-semibold text-left transition ${
                    reportType === t.id
                      ? "bg-emerald-700 text-white border-emerald-700 shadow-sm"
                      : "bg-gray-50 text-gray-700 border-gray-200 hover:bg-gray-100"
                  }`}
                >
                  {t.icon}
                  <span>{isKo ? t.ko : t.en}</span>
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-xs font-bold text-gray-700 mb-1">
              {isKo ? "업소명 *" : "Place Name *"}
            </label>
            <input
              type="text"
              required
              value={reportTargetName}
              onChange={(e) => setReportTargetName(e.target.value)}
              placeholder={
                isKo ? "예: 둘루스 ○○순두부" : "e.g., Duluth Korean Restaurant"
              }
              className="w-full px-3 py-2 rounded-xl bg-gray-50 border border-gray-200 text-sm focus:bg-white focus:outline-none focus:ring-2 focus:ring-emerald-600"
            />
          </div>

          <div>
            <label className="block text-xs font-bold text-gray-700 mb-1">
              {isKo ? "도시 또는 주소 (선택)" : "City or Address (Optional)"}
            </label>
            <input
              type="text"
              value={reportCity}
              onChange={(e) => setReportCity(e.target.value)}
              placeholder={
                isKo
                  ? "예: 스와니 / 1234 Peachtree Industrial Blvd"
                  : "e.g., Suwanee / Street Address"
              }
              className="w-full px-3 py-2 rounded-xl bg-gray-50 border border-gray-200 text-sm focus:bg-white focus:outline-none focus:ring-2 focus:ring-emerald-600"
            />
          </div>

          <div>
            <label className="block text-xs font-bold text-gray-700 mb-1">
              {isKo ? "상세 제보 내용 *" : "Details *"}
            </label>
            <textarea
              rows={3}
              required
              value={reportDetails}
              onChange={(e) => setReportDetails(e.target.value)}
              placeholder={
                isKo
                  ? "변경된 주소, 전화번호, 최신 위생점수 또는 신규 오픈 정보를 자유롭게 적어주세요."
                  : "Share updated address, phone number, latest inspection score, or new opening info."
              }
              className="w-full px-3 py-2 rounded-xl bg-gray-50 border border-gray-200 text-sm focus:bg-white focus:outline-none focus:ring-2 focus:ring-emerald-600 resize-none"
            />
          </div>

          <div className="flex items-center justify-end gap-2 pt-1">
            <button
              type="button"
              disabled={submitting}
              onClick={onClose}
              className="px-4 py-2 rounded-xl bg-gray-100 text-gray-700 text-xs font-semibold hover:bg-gray-200 transition"
            >
              {isKo ? "취소" : "Cancel"}
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="px-5 py-2 rounded-xl bg-emerald-700 text-white text-xs font-bold hover:bg-emerald-800 disabled:opacity-50 transition shadow-sm"
            >
              {submitting
                ? isKo
                  ? "전송 중..."
                  : "Sending..."
                : isKo
                ? "제보 보내기"
                : "Submit Report"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
