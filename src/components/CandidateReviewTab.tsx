"use client";

import React, { useState, useMemo, useEffect } from "react";

interface CandidateReviewTabProps {
  onStatus: (msg: string) => void;
  onError: (msg: string) => void;
}

type PickMode = "cand" | "custom" | "gda" | "delete" | "skip";

interface EditFields {
  ko_name: string;
  en_name: string;
  city: string;
  county: string;
  address: string;
  phone: string;
  specialty: string;
}

export default function CandidateReviewTab({ onStatus, onError }: CandidateReviewTabProps) {
  const [candItems, setCandItems] = useState<any[]>([]);
  const [candStats, setCandStats] = useState({ total: 0, reviewed: 0 });
  const [candFilter, setCandFilter] = useState<"all" | "has_cand" | "no_cand" | "unreviewed">("unreviewed");
  const [picks, setPicks] = useState<Record<string, { mode: PickMode; value: string }>>({});
  const [editedMap, setEditedMap] = useState<Record<string, EditFields>>({});
  const [editingKey, setEditingKey] = useState<string | null>(null);
  const [researchingKey, setResearchingKey] = useState<string | null>(null);
  const [applyingKey, setApplyingKey] = useState<string | null>(null);
  const [unlockedKeys, setUnlockedKeys] = useState<Record<string, boolean>>({});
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
      const initEdits: Record<string, EditFields> = {};
      for (const it of data.items || []) {
        initEdits[it.key] = {
          ko_name: it.ko_name || "",
          en_name: it.en_name || "",
          city: it.city || "",
          county: it.county || "",
          address: it.address || "",
          phone: it.phone || "",
          specialty: it.specialty || "",
        };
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
      setEditedMap(initEdits);
      setEditingKey(null);
    } catch {
      onError("후보 API 통신 중 오류가 발생했습니다.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchCandidates();
  }, []);

  const isItemModified = (it: any) => {
    const cur = editedMap[it.key];
    if (!cur) return false;
    return (
      cur.ko_name.trim() !== (it.ko_name || "").trim() ||
      cur.en_name.trim() !== (it.en_name || "").trim() ||
      cur.city.trim() !== (it.city || "").trim() ||
      cur.county.trim() !== (it.county || "").trim() ||
      cur.address.trim() !== (it.address || "").trim() ||
      cur.phone.trim() !== (it.phone || "").trim() ||
      cur.specialty.trim() !== (it.specialty || "").trim()
    );
  };

  const hasSavedDiffFromOriginal = (it: any) => {
    return (
      (it.ko_name || "") !== (it.orig_ko_name || "") ||
      (it.en_name || "") !== (it.orig_en_name || "") ||
      (it.address || "") !== (it.orig_address || "") ||
      Boolean(it.saved_exact_name) ||
      Boolean(it.saved_regulator)
    );
  };

  const handleCancelEdit = (it: any) => {
    setEditedMap((prev) => ({
      ...prev,
      [it.key]: {
        ko_name: it.ko_name || "",
        en_name: it.en_name || "",
        city: it.city || "",
        county: it.county || "",
        address: it.address || "",
        phone: it.phone || "",
        specialty: it.specialty || "",
      },
    }));
    setEditingKey(null);
  };

  const handleResetToOriginal = async (it: any) => {
    if (!window.confirm(`'${it.ko_name}' 항목의 수정 내역 및 확정 상태를 초기 원본으로 되돌리시겠습니까?`)) {
      return;
    }
    setSaving(true);
    onStatus("");
    onError("");
    try {
      const res = await fetch("/api/admin/candidates", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          decisions: [
            {
              key: it.key,
              row_index: it.row_index,
              action: "reset",
              edited_fields: {
                ko_name: it.orig_ko_name,
                en_name: it.orig_en_name,
                city: it.orig_city,
                county: it.orig_county,
                address: it.orig_address,
                phone: it.orig_phone,
                specialty: it.orig_specialty,
              },
            },
          ],
        }),
      });
      const data = await res.json();
      if (res.ok) {
        onStatus(`'${it.orig_ko_name}' 항목이 초기 원본 상태로 복구되었습니다.`);
        await fetchCandidates();
      } else {
        onError(data.error || "원본 복구 실패");
      }
    } catch {
      onError("네트워크 오류가 발생했습니다.");
    } finally {
      setSaving(false);
    }
  };

  const handleResearchSingle = async (it: any) => {
    setResearchingKey(it.key);
    onStatus("");
    onError("");
    try {
      // 1) 해당 업소에 미저장 수정 내용이 있으면 이 업소 1건만 먼저 CSV에 저장
      if (isItemModified(it)) {
        const saveRes = await fetch("/api/admin/candidates", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            decisions: [
              {
                key: it.key,
                row_index: it.row_index,
                action: "edit_only",
                edited_fields: editedMap[it.key],
              },
            ],
          }),
        });
        const saveData = await saveRes.json();
        if (!saveRes.ok) {
          onError(saveData.error || "변경된 주소 자동 저장 실패");
          return;
        }
      }

      // 2) 해당 업소 1건만 새 주소 기준으로 보건국 재검색
      const res = await fetch("/api/admin/candidates", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ mode: "research", row_index: it.row_index }),
      });
      const data = await res.json();
      if (!res.ok) {
        onError(data.error || "재검색 중 오류가 발생했습니다.");
        return;
      }

      // 3) 최신 후보 목록을 받아오되, 다른 카드의 미저장 수정/선택 상태는 그대로 유지
      const listRes = await fetch("/api/admin/candidates");
      const listData = await listRes.json();
      if (listRes.ok && listData.items) {
        setCandItems(listData.items);
        setCandStats(listData.stats || { total: 0, reviewed: 0 });

        const updatedTarget = listData.items.find((x: any) => x.key === it.key);
        if (updatedTarget) {
          setEditedMap((prev) => ({
            ...prev,
            [it.key]: {
              ko_name: updatedTarget.ko_name || "",
              en_name: updatedTarget.en_name || "",
              city: updatedTarget.city || "",
              county: updatedTarget.county || "",
              address: updatedTarget.address || "",
              phone: updatedTarget.phone || "",
              specialty: updatedTarget.specialty || "",
            },
          }));
        }
        setEditingKey((prev) => (prev === it.key ? null : prev));
      }

      onStatus(`'${editedMap[it.key]?.ko_name || it.ko_name}' 저장 및 새 주소 후보 재검색 완료`);
    } catch {
      onError("재검색 요청 중 네트워크 오류가 발생했습니다.");
    } finally {
      setResearchingKey(null);
    }
  };

  const handleApplySingleScore = async (it: any) => {
    const p = picks[it.key];
    let exactName = "";
    let matchedCand: any = null;
  
    if (p?.mode === "cand" && p.value) {
      exactName = p.value;
      matchedCand = (it.candidates || []).find((c: any) => c.suggested_name === p.value) || null;
    } else if (p?.mode === "custom" && p.value.trim()) {
      exactName = p.value.trim();
    } else if (it.saved_exact_name) {
      exactName = it.saved_exact_name;
      matchedCand = (it.candidates || []).find((c: any) => c.suggested_name === it.saved_exact_name) || null;
    }
  
    if (!exactName) {
      onError("먼저 우측에서 보건국 후보를 선택하거나 등록명을 직접 입력해 주세요.");
      return;
    }
  
    setApplyingKey(it.key);
    onStatus("");
    onError("");
    try {
      const res = await fetch("/api/admin/candidates", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          mode: "apply_single",
          key: it.key,
          row_index: it.row_index,
          edited_fields: isItemModified(it) ? editedMap[it.key] : undefined,
          exact_name: exactName,
          candidate: matchedCand,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        onError(data.error || "점수 즉시 반영 실패");
        return;
      }
  
      const listRes = await fetch("/api/admin/candidates");
      const listData = await listRes.json();
      if (listRes.ok && listData.items) {
        setCandItems(listData.items);
        setCandStats(listData.stats || { total: 0, reviewed: 0 });
      }
      setEditingKey((prev) => (prev === it.key ? null : prev));
      onStatus(data.message);
    } catch {
      onError("네트워크 오류가 발생했습니다.");
    } finally {
      setApplyingKey(null);
    }
  };
  
  const handleSave = async () => {
    const decisions: any[] = [];
    for (const it of candItems) {
      if (it.applied_score && !unlockedKeys[it.key]) continue;
      const p = picks[it.key];
      const modified = isItemModified(it);
      if ((!p || p.mode === "skip") && !modified) continue;

      const base: any = { key: it.key, row_index: it.row_index };
      if (modified) base.edited_fields = editedMap[it.key];

      if (p?.mode === "cand" && p.value) {
        decisions.push({ ...base, action: "match", exact_name: p.value });
      } else if (p?.mode === "custom" && p.value.trim()) {
        decisions.push({ ...base, action: "match", exact_name: p.value.trim() });
      } else if (p?.mode === "gda") {
        decisions.push({ ...base, action: "gda" });
      } else if (p?.mode === "delete") {
        decisions.push({ ...base, action: "delete" });
      } else if (modified) {
        decisions.push({ ...base, action: "edit_only" });
      }
    }

    if (decisions.length === 0) {
      onError("저장할 선택 항목이나 수정된 내용이 없습니다.");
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
            const isLocked = Boolean(it.applied_score) && !unlockedKeys[it.key];
            const curPick = picks[it.key];
            const ef = editedMap[it.key] || {
              ko_name: it.ko_name,
              en_name: it.en_name,
              city: it.city,
              county: it.county,
              address: it.address,
              phone: it.phone,
              specialty: it.specialty,
            };
            const modified = isItemModified(it);
            const mapsQuery = encodeURIComponent(`${ef.en_name || ef.ko_name} ${ef.city} GA`.trim());
            const mapsUrl = ["https://www" + ".google.com", "maps", "search", "?api=1&query=" + mapsQuery].join("/");

            return (
              <div
                key={it.key}
                className={`bg-white rounded-2xl border overflow-hidden shadow-sm grid grid-cols-1 md:grid-cols-12 ${
                  curPick?.mode === "delete" || it.saved_regulator === "DELETE"
                    ? "border-red-300 bg-red-50/20"
                    : modified
                    ? "border-amber-400"
                    : it.reviewed
                    ? "border-emerald-300"
                    : "border-gray-200"
                }`}
              >
                <div className="md:col-span-5 bg-gray-50 p-4 border-b md:border-b-0 md:border-r border-gray-200 space-y-2">
                  <div className="flex flex-wrap items-center justify-between gap-1.5">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="px-2 py-0.5 rounded bg-blue-100 text-blue-800 text-[11px] font-bold">
                        #{it.row_index} · {ef.city} ({ef.county})
                      </span>
                      {modified && (
                        <span className="px-2 py-0.5 rounded bg-amber-100 text-amber-900 text-[11px] font-bold">
                          미저장 수정됨
                        </span>
                      )}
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
                    {it.applied_score && (
                      <button
                        type="button"
                        onClick={() =>
                          setUnlockedKeys((prev) => ({ ...prev, [it.key]: !prev[it.key] }))
                        }
                        className={`px-2 py-0.5 rounded border text-[11px] font-bold transition ${
                          isLocked
                            ? "bg-amber-50 border-amber-300 text-amber-800 hover:bg-amber-100"
                            : "bg-gray-200 border-gray-300 text-gray-700"
                        }`}
                      >
                        {isLocked ? "🔓 잠금 해제" : "🔒 다시 잠금"}
                      </button>
                    )}
                    <a
                      href={mapsUrl}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="px-2 py-0.5 rounded bg-white border border-gray-300 text-[11px] font-bold text-gray-700 hover:bg-emerald-50 hover:text-emerald-800 hover:border-emerald-300 transition"
                    >
                      📍 구글 맵 확인 ↗
                    </a>
                  </div>
                  {editingKey === it.key ? (
                    <div className="space-y-2 pt-1 bg-white p-3 rounded-xl border border-amber-300 text-xs">
                      <div className="grid grid-cols-2 gap-1.5">
                        <div>
                          <p className="text-[11px] font-bold text-gray-600 mb-0.5">한글 상호명</p>
                          <input type="text" value={ef.ko_name} onChange={(e) => setEditedMap((prev) => ({ ...prev, [it.key]: { ...ef, ko_name: e.target.value } }))} className="w-full px-2 py-1 rounded border border-gray-300" />
                        </div>
                        <div>
                          <p className="text-[11px] font-bold text-gray-600 mb-0.5">영문 상호명</p>
                          <input type="text" value={ef.en_name} onChange={(e) => setEditedMap((prev) => ({ ...prev, [it.key]: { ...ef, en_name: e.target.value } }))} className="w-full px-2 py-1 rounded border border-gray-300" />
                        </div>
                      </div>
                      <div className="grid grid-cols-2 gap-1.5">
                        <div>
                          <p className="text-[11px] font-bold text-gray-600 mb-0.5">도시 (City)</p>
                          <input type="text" value={ef.city} onChange={(e) => setEditedMap((prev) => ({ ...prev, [it.key]: { ...ef, city: e.target.value } }))} className="w-full px-2 py-1 rounded border border-gray-300" />
                        </div>
                        <div>
                          <p className="text-[11px] font-bold text-gray-600 mb-0.5">카운티 (County)</p>
                          <input type="text" value={ef.county} onChange={(e) => setEditedMap((prev) => ({ ...prev, [it.key]: { ...ef, county: e.target.value } }))} className="w-full px-2 py-1 rounded border border-gray-300" />
                        </div>
                      </div>
                      <div>
                        <p className="text-[11px] font-bold text-gray-600 mb-0.5">전체 주소</p>
                        <input type="text" value={ef.address} onChange={(e) => setEditedMap((prev) => ({ ...prev, [it.key]: { ...ef, address: e.target.value } }))} className="w-full px-2 py-1 rounded border border-gray-300" />
                      </div>
                      <div className="grid grid-cols-2 gap-1.5">
                        <div>
                          <p className="text-[11px] font-bold text-gray-600 mb-0.5">전화번호</p>
                          <input type="text" value={ef.phone} onChange={(e) => setEditedMap((prev) => ({ ...prev, [it.key]: { ...ef, phone: e.target.value } }))} className="w-full px-2 py-1 rounded border border-gray-300" />
                        </div>
                        <div>
                          <p className="text-[11px] font-bold text-gray-600 mb-0.5">세부 업종</p>
                          <input type="text" value={ef.specialty} onChange={(e) => setEditedMap((prev) => ({ ...prev, [it.key]: { ...ef, specialty: e.target.value } }))} className="w-full px-2 py-1 rounded border border-gray-300" />
                        </div>
                      </div>
                      <div className="flex justify-end gap-1.5 pt-1">
                        <button type="button" onClick={() => handleCancelEdit(it)} className="px-2.5 py-1 rounded bg-gray-100 text-gray-700 text-[11px] font-bold hover:bg-gray-200">
                          수정 취소
                        </button>
                        <button type="button" onClick={() => setEditingKey(null)} className="px-2.5 py-1 rounded bg-gray-900 text-white text-[11px] font-bold hover:bg-gray-800">
                          입력 완료
                        </button>
                      </div>
                    </div>
                  ) : (
                    <>
                      <h3 className="text-base font-bold text-gray-900">{ef.ko_name}</h3>
                      <p className="text-xs font-semibold text-gray-700">{ef.en_name}</p>
                      <p className="text-xs text-gray-600">📍 {ef.address}</p>
                      <p className="text-xs text-gray-500">
                        🏷️ {ef.specialty} {ef.phone ? `· 📞 ${ef.phone}` : ""}
                      </p>
                      {!isLocked ? (
                        <div className="flex flex-wrap items-center gap-1.5 pt-1">
                          <button type="button" onClick={() => setEditingKey(it.key)} className="px-2.5 py-1 rounded-lg bg-white border border-gray-300 text-[11px] font-bold text-gray-800 hover:bg-gray-100">
                            ✏️ 정보 수정
                          </button>
                          {modified && (
                            <button type="button" onClick={() => handleCancelEdit(it)} className="px-2.5 py-1 rounded-lg bg-amber-100 text-amber-900 text-[11px] font-bold hover:bg-amber-200">
                              ✖️ 편집 취소
                            </button>
                          )}
                          {hasSavedDiffFromOriginal(it) && (
                            <button type="button" onClick={() => handleResetToOriginal(it)} disabled={saving} className="px-2.5 py-1 rounded-lg bg-gray-200 text-gray-700 text-[11px] font-bold hover:bg-gray-300">
                              ↩️ 원본 복구
                            </button>
                          )}
                          <button type="button" onClick={() => handleResearchSingle(it)} disabled={researchingKey === it.key || saving} className="px-2.5 py-1 rounded-lg bg-emerald-50 border border-emerald-300 text-emerald-800 text-[11px] font-bold hover:bg-emerald-100 disabled:opacity-50">
                            {researchingKey === it.key ? "⏳ 재검색 중..." : "🔄 새 주소로 후보 재검색"}
                          </button>
                          <button
                            type="button"
                            onClick={() => handleApplySingleScore(it)}
                            disabled={applyingKey === it.key || saving}
                            className="px-2.5 py-1 rounded-lg bg-emerald-700 text-white text-[11px] font-bold hover:bg-emerald-800 disabled:opacity-50"
                          >
                            {applyingKey === it.key ? "⏳ 반영 중..." : "✅ 점수 즉시 반영"}
                          </button>
                        </div>
                      ) : (
                        <p className="text-[11px] text-emerald-700 font-semibold pt-1">
                          ✅ 위생점수({it.applied_score})가 실서비스 JSON에 반영되어 보호 중입니다.
                        </p>
                      )}                        
                    </>
                  )}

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
                <div className={`md:col-span-7 p-4 space-y-2 ${isLocked ? "pointer-events-none opacity-65" : ""}`}>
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
                          onClick={() => setPicks((prev) => ({ ...prev, [it.key]: { mode: "cand", value: c.suggested_name } }))}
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
                      onClick={() => setPicks((prev) => ({ ...prev, [it.key]: { mode: "custom", value: curPick?.mode === "custom" ? curPick.value : "" } }))}
                      className="flex items-center gap-1.5 cursor-pointer"
                    >
                      <input type="radio" name={`pick_${it.key}`} checked={curPick?.mode === "custom"} readOnly />
                      <span className="font-semibold">직접 입력:</span>
                      <input
                        type="text"
                        value={curPick?.mode === "custom" ? curPick.value : ""}
                        placeholder="보건국 공식 등록명"
                        onClick={(e) => e.stopPropagation()}
                        onFocus={() => setPicks((prev) => ({ ...prev, [it.key]: { mode: "custom", value: curPick?.mode === "custom" ? curPick.value : "" } }))}
                        onChange={(e) => setPicks((prev) => ({ ...prev, [it.key]: { mode: "custom", value: e.target.value } }))}
                        className="px-2.5 py-1 rounded-lg border border-gray-300 text-xs w-44"
                      />
                    </div>

                    <div onClick={() => setPicks((prev) => ({ ...prev, [it.key]: { mode: "gda", value: "" } }))} className="flex items-center gap-1.5 font-bold text-indigo-800 cursor-pointer">
                      <input type="radio" name={`pick_${it.key}`} checked={curPick?.mode === "gda"} readOnly />
                      <span>🌾 농무부(GDA)</span>
                    </div>

                    <div onClick={() => setPicks((prev) => ({ ...prev, [it.key]: { mode: "delete", value: "" } }))} className="flex items-center gap-1.5 font-bold text-red-700 cursor-pointer">
                      <input type="radio" name={`pick_${it.key}`} checked={curPick?.mode === "delete"} readOnly />
                      <span>🗑️ 폐업/제외</span>
                    </div>

                    <div onClick={() => setPicks((prev) => ({ ...prev, [it.key]: { mode: "skip", value: "" } }))} className="flex items-center gap-1.5 text-gray-500 cursor-pointer">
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
