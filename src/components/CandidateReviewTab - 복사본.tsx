"use client";

import React, { useState, useMemo, useEffect } from "react";

interface CandidateReviewTabProps {
  onStatus: (msg: string) => void;
  onError: (msg: string) => void;
}

type PickMode = "cand" | "custom" | "gda" | "delete" | "skip";

export default function CandidateReviewTab({ onStatus, onError }: CandidateReviewTabProps) {
  const [candItems, setCandItems] = useState<any[]>([]);
  const [candStats, setCandStats] = useState({ total: 0, reviewed: 0 });
  const [candFilter, setCandFilter] = useState<"all" | "has_cand" | "no_cand" | "unreviewed">("all");
  const [picks, setPicks] = useState<Record<string, { mode: PickMode; value: string }>>({});
  const [editedAddrs, setEditedAddrs] = useState<Record<string, string>>({});
  const [editingAddrKey, setEditingAddrKey] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);

  const fetchCandidates = async () => {
    setLoading(true);
    onError("");
    try {
      const res = await fetch("/api/admin/candidates");
      const data = await res.json();
      if (!res.ok) {
        onError(data.error || "후보 목록을 불러오지 못했습니다.");
        return;
      }
      setCandItems(data.items || []);
      setCandStats(data.stats || { total: 0, reviewed: 0 });

      const initPicks: Record<string, { mode: PickMode; value: string }> = {};
      const initAddrs: Record<string, string> = {};
      for (const it of data.items || []) {
        initAddrs[it.key] = it.saved_address || it.address || "";
        if (it.saved_regulator === "GDA") {
          initPicks[it.key] = { mode: "gda", value: "" };
        } else if (it.saved_regulator === "DELETE") {
          initPicks[it.key] = { mode: "delete", value: "" };
        } else if (it.saved_exact_name) {
          const inCand = (it.candidates || []).some((c: any) => c.suggested_name === it.saved_exact_name);
          initPicks[it.key] = { mode: inCand ? "cand" : "custom", value: it.saved_exact_name };
        }
      }
      setPicks(initPicks);
      setEditedAddrs(initAddrs);
      setEditingAddrKey(null);
    } catch {
      onError("후보 API 통신 중 오류가 발생했습니다.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchCandidates();
  }, []);

  const handleSave = async () => {
    const decisions: any[] = [];
    for (const it of candItems) {
      const p = picks[it.key];
      const curAddr = (editedAddrs[it.key] || "").trim();
      const origAddr = (it.saved_address || it.address || "").trim();
      const addrChanged = curAddr && curAddr !== origAddr;

      if ((!p || p.mode === "skip") && !addrChanged) continue;

      const base: any = { key: it.key, row_index: it.row_index };
      if (addrChanged) base.new_address = curAddr;

      if (p?.mode === "cand" && p.value) {
        decisions.push({ ...base, action: "match", exact_name: p.value });
      } else if (p?.mode === "custom" && p.value.trim()) {
        decisions.push({ ...base, action: "match", exact_name: p.value.trim() });
      } else if (p?.mode === "gda") {
        decisions.push({ ...base, action: "gda" });
      } else if (p?.mode === "delete") {
        decisions.push({ ...base, action: "delete" });
      } else if (addrChanged) {
        decisions.push({ ...base, action: "addr_only" });
      }
    }

    if (decisions.length === 0) {
      onError("저장할 선택 항목이나 변경된 주소가 없습니다.");
      return;
    }

    setSaving(true);
    onStatus("");
    onError("");
    try {
      const res = await fetch("/api/admin/candidates", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ decisions }),
      });
      const data = await res.json();
      if (res.ok) {
        onStatus(data.message);
        await fetchCandidates();
      } else {
        onError(data.error || "저장 실패");
      }
    } catch {
      onError("네트워크 오류가 발생했습니다.");
    } finally {
      setSaving(false);
    }
  };

  const filtered = useMemo(() => {
    return candItems.filter((it) => {
      if (candFilter === "has_cand") return (it.candidates || []).length > 0;
      if (candFilter === "no_cand") return (it.candidates || []).length === 0;
      if (candFilter === "unreviewed") return !it.reviewed;
      return true;
    });
  }, [candItems, candFilter]);
  return (
    <div className="space-y-4">
      <div className="bg-white rounded-2xl p-4 border border-gray-200 shadow-sm flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-1.5">
          {[
            { id: "all", label: `전체 (${candItems.length})` },
            { id: "has_cand", label: "후보 있음" },
            { id: "no_cand", label: "후보 0건" },
            { id: "unreviewed", label: "미검수만" },
          ].map((f) => (
            <button
              key={f.id}
              type="button"
              onClick={() => setCandFilter(f.id as any)}
              className={`px-3 py-1.5 rounded-full text-xs font-bold border transition ${
                candFilter === f.id
                  ? "bg-gray-900 text-white border-gray-900"
                  : "bg-gray-50 text-gray-600 border-gray-200 hover:bg-gray-100"
              }`}
            >
              {f.label}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-3">
          <span className="text-xs text-gray-500">
            검수 완료: <strong className="text-emerald-700">{candStats.reviewed}</strong> / {candStats.total}건
          </span>
          <button
            type="button"
            onClick={handleSave}
            disabled={saving || loading}
            className="px-4 py-2 rounded-xl bg-emerald-700 text-white text-xs font-bold hover:bg-emerald-800 disabled:opacity-50 shadow-sm transition"
          >
            {saving ? "저장 중..." : "💾 로컬 마스터 CSV에 저장"}
          </button>
        </div>
      </div>

      {loading ? (
        <div className="bg-white rounded-2xl p-10 text-center text-sm text-gray-500 border border-gray-200">
          후보 데이터를 불러오는 중입니다...
        </div>
      ) : filtered.length === 0 ? (
        <div className="bg-white rounded-2xl p-10 text-center text-sm text-gray-500 border border-gray-200">
          표시할 후보 항목이 없습니다. 먼저 터미널에서 python extract_health_candidates.py를 실행해 주세요.
        </div>
      ) : (
        <div className="space-y-4">
          {filtered.map((it) => {
            const curPick = picks[it.key];
            const displayAddr = editedAddrs[it.key] ?? it.address;
            const mapsQuery = encodeURIComponent(`${it.en_name || it.ko_name} ${it.city} GA`.trim());
            const mapsUrl = ["https://www" + ".google.com", "maps", "search", "?api=1&query=" + mapsQuery].join("/");


            return (
              <div
                key={it.key}
                className={`bg-white rounded-2xl border overflow-hidden shadow-sm grid grid-cols-1 md:grid-cols-12 ${
                  curPick?.mode === "delete" || it.saved_regulator === "DELETE"
                    ? "border-red-300 bg-red-50/20"
                    : it.reviewed
                    ? "border-emerald-300"
                    : "border-gray-200"
                }`}
              >
                <div className="md:col-span-5 bg-gray-50 p-4 border-b md:border-b-0 md:border-r border-gray-200 space-y-2">
                  <div className="flex flex-wrap items-center justify-between gap-1.5">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="px-2 py-0.5 rounded bg-blue-100 text-blue-800 text-[11px] font-bold">
                        #{it.row_index} · {it.city} ({it.county})
                      </span>
                      {it.saved_exact_name && (
                        <span className="px-2 py-0.5 rounded bg-emerald-100 text-emerald-800 text-[11px] font-bold">
                          확정: {it.saved_exact_name}
                        </span>
                      )}
                      {it.saved_regulator === "GDA" && (
                        <span className="px-2 py-0.5 rounded bg-indigo-100 text-indigo-800 text-[11px] font-bold">
                          농무부 GDA
                        </span>
                      )}
                      {it.saved_regulator === "DELETE" && (
                        <span className="px-2 py-0.5 rounded bg-red-100 text-red-800 text-[11px] font-bold">
                          폐업/제외 지정됨
                        </span>
                      )}
                    </div>

                    <a
                      href={mapsUrl}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="px-2 py-0.5 rounded bg-white border border-gray-300 text-[11px] font-bold text-gray-700 hover:bg-emerald-50 hover:text-emerald-800 hover:border-emerald-300 transition"
                    >
                      📍 구글 맵 확인 ↗
                    </a>
                  </div>

                  <h3 className="text-base font-bold text-gray-900">{it.ko_name}</h3>
                  <p className="text-xs font-semibold text-gray-700">{it.en_name}</p>

                  {editingAddrKey === it.key ? (
                    <div className="space-y-1.5 pt-1">
                      <input
                        type="text"
                        value={displayAddr}
                        onChange={(e) =>
                          setEditedAddrs((prev) => ({ ...prev, [it.key]: e.target.value }))
                        }
                        className="w-full px-2.5 py-1.5 rounded-lg border border-emerald-400 bg-white text-xs"
                      />
                      <button
                        type="button"
                        onClick={() => setEditingAddrKey(null)}
                        className="px-2.5 py-1 rounded bg-gray-900 text-white text-[11px] font-bold"
                      >
                        주소 편집 완료
                      </button>
                    </div>
                  ) : (
                    <div className="flex items-start justify-between gap-1.5 text-xs text-gray-600">
                      <span>📍 {displayAddr}</span>
                      <button
                        type="button"
                        onClick={() => setEditingAddrKey(it.key)}
                        className="shrink-0 text-[11px] text-emerald-700 underline font-semibold hover:text-emerald-900"
                      >
                        주소수정
                      </button>
                    </div>
                  )}

                  <p className="text-xs text-gray-500">
                    🏷️ {it.specialty} {it.phone ? `· 📞 ${it.phone}` : ""}
                  </p>

                  {it.siblings && it.siblings.length > 0 && (
                    <div className="mt-2 bg-amber-50 border border-amber-200 rounded-xl p-2.5 text-xs space-y-1">
                      <p className="font-bold text-amber-900">
                        ⚠️ 동일 번지수 등록 마스터 업소 ({it.siblings.length}곳)
                      </p>
                      {it.siblings.map((s: any) => (
                        <p key={s.row_index} className="text-amber-800 leading-snug">
                          • <strong>{s.ko_name}</strong> ({s.en_name}){" "}
                          {s.score ? (
                            <span className="text-emerald-700 font-bold">[{s.score}]</span>
                          ) : (
                            <span className="text-gray-500">[미확보]</span>
                          )}
                        </p>
                      ))}
                    </div>
                  )}
                </div>
                <div className="md:col-span-7 p-4 space-y-2">
                  {(it.candidates || []).length === 0 ? (
                    <p className="text-xs text-gray-500 py-2">
                      검색된 보건국 후보가 없습니다. 상단 [구글 맵 확인]으로 영업 여부를 확인한 뒤 아래 옵션을 선택하세요.
                    </p>
                  ) : (
                    it.candidates.map((c: any, idx: number) => {
                      const isSelected = curPick?.mode === "cand" && curPick?.value === c.suggested_name;
                      return (
                        <div
                          key={idx}
                          onClick={() =>
                            setPicks((prev) => ({
                              ...prev,
                              [it.key]: { mode: "cand", value: c.suggested_name },
                            }))
                          }
                          className={`p-2.5 rounded-xl border text-xs cursor-pointer transition ${
                            c.already_used_by
                              ? "bg-red-50/60 border-red-200"
                              : isSelected
                              ? "bg-emerald-50 border-emerald-400"
                              : "bg-white border-gray-200 hover:border-emerald-300"
                          }`}
                        >
                          <div className="flex items-center justify-between gap-2">
                            <div className="flex items-center gap-2 font-bold text-gray-900">
                              <input type="radio" name={`pick_${it.key}`} checked={isSelected} readOnly />
                              <span>{c.suggested_name || c.raw_header}</span>
                              {c.already_used_by && (
                                <span className="px-1.5 py-0.5 rounded bg-red-100 text-red-800 text-[10px]">
                                  🔒 타 업소({c.already_used_by}) 기매칭됨
                                </span>
                              )}
                            </div>
                            <div className="shrink-0 flex items-center gap-1.5">
                              <span className="px-1.5 py-0.5 rounded bg-emerald-100 text-emerald-800 text-[10px] font-bold">
                                신뢰도 {c.confidence}점
                              </span>
                              <span className="font-bold text-gray-900">
                                {c.score} / {c.grade}
                              </span>
                            </div>
                          </div>
                          <p className="text-[11px] text-gray-500 mt-1 pl-5">
                            원문: {c.raw_header} · 검사일: {c.inspection_date}
                          </p>
                        </div>
                      );
                    })
                  )}

                  <div className="pt-2 border-t border-dashed border-gray-200 flex flex-wrap items-center gap-3 text-xs">
                    <div
                      onClick={() =>
                        setPicks((prev) => ({
                          ...prev,
                          [it.key]: { mode: "custom", value: curPick?.mode === "custom" ? curPick.value : "" },
                        }))
                      }
                      className="flex items-center gap-1.5 cursor-pointer"
                    >
                      <input type="radio" name={`pick_${it.key}`} checked={curPick?.mode === "custom"} readOnly />
                      <span className="font-semibold">직접 입력:</span>
                      <input
                        type="text"
                        value={curPick?.mode === "custom" ? curPick.value : ""}
                        placeholder="보건국 공식 등록명"
                        onClick={(e) => e.stopPropagation()}
                        onFocus={() =>
                          setPicks((prev) => ({
                            ...prev,
                            [it.key]: { mode: "custom", value: curPick?.mode === "custom" ? curPick.value : "" },
                          }))
                        }
                        onChange={(e) =>
                          setPicks((prev) => ({
                            ...prev,
                            [it.key]: { mode: "custom", value: e.target.value },
                          }))
                        }
                        className="px-2.5 py-1 rounded-lg border border-gray-300 text-xs w-44"
                      />
                    </div>

                    <div
                      onClick={() =>
                        setPicks((prev) => ({ ...prev, [it.key]: { mode: "gda", value: "" } }))
                      }
                      className="flex items-center gap-1.5 font-bold text-indigo-800 cursor-pointer"
                    >
                      <input type="radio" name={`pick_${it.key}`} checked={curPick?.mode === "gda"} readOnly />
                      <span>🌾 농무부(GDA)</span>
                    </div>

                    <div
                      onClick={() =>
                        setPicks((prev) => ({ ...prev, [it.key]: { mode: "delete", value: "" } }))
                      }
                      className="flex items-center gap-1.5 font-bold text-red-700 cursor-pointer"
                    >
                      <input type="radio" name={`pick_${it.key}`} checked={curPick?.mode === "delete"} readOnly />
                      <span>🗑️ 폐업/제외</span>
                    </div>

                    <div
                      onClick={() =>
                        setPicks((prev) => ({ ...prev, [it.key]: { mode: "skip", value: "" } }))
                      }
                      className="flex items-center gap-1.5 text-gray-500 cursor-pointer"
                    >
                      <input type="radio" name={`pick_${it.key}`} checked={!curPick || curPick.mode === "skip"} readOnly />
                      <span>보류</span>
                    </div>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
