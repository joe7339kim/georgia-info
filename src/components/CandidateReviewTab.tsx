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
  search_keyword: string;
  city: string;
  county: string;
  address: string;
  phone: string;
  specialty: string;
}

export default function CandidateReviewTab({ onStatus, onError }: CandidateReviewTabProps) {
  const [candItems, setCandItems] = useState<any[]>([]);
  const [candStats, setCandStats] = useState({ total: 0, reviewed: 0 });
  const [candFilter, setCandFilter] = useState<"all" | "has_cand" | "no_cand" | "unreviewed" | "unsearched" | "deleted">("unreviewed");
  const [page, setPage] = useState(1);
  const PAGE_SIZE = 10;
  const [picks, setPicks] = useState<Record<string, { mode: PickMode; value: string; candIdx?: number }>>({});
  const [editedMap, setEditedMap] = useState<Record<string, EditFields>>({});
  const [editingKey, setEditingKey] = useState<string | null>(null);
  const [researchingKey, setResearchingKey] = useState<string | null>(null);
  const [applyingKey, setApplyingKey] = useState<string | null>(null);
  const [unlockedKeys, setUnlockedKeys] = useState<Record<string, boolean>>({});
  const [searchQuery, setSearchQuery] = useState("");
  const [batchProgress, setBatchProgress] = useState<string | null>(null);
  const [elapsedSec, setElapsedSec] = useState(0);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [showPurgeModal, setShowPurgeModal] = useState(false);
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

      const initPicks: Record<string, { mode: PickMode; value: string; candIdx?: number }> = {};
      const initEdits: Record<string, EditFields> = {};
      for (const it of data.items || []) {
        initEdits[it.key] = {
          ko_name: it.ko_name || "",
          en_name: it.en_name || "",
          search_keyword: it.search_keyword || "",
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
          const matchedIdx = (it.candidates || []).findIndex(
            (c: any) =>
              (it.saved_permit_number && c.permit_number === it.saved_permit_number) ||
              c.suggested_name === it.saved_exact_name
          );
          initPicks[it.key] =
            matchedIdx >= 0
              ? { mode: "cand", value: it.saved_exact_name, candIdx: matchedIdx }
              : { mode: "custom", value: it.saved_exact_name };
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

  useEffect(() => {
    if (!researchingKey) {
      setElapsedSec(0);
      return;
    }
    setElapsedSec(1);
    const timer = setInterval(() => setElapsedSec((s) => s + 1), 1000);
    return () => clearInterval(timer);
  }, [researchingKey]);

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
        search_keyword: it.search_keyword || "",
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
                search_keyword: it.orig_search_keyword || "",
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
              search_keyword: updatedTarget.search_keyword || "",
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
      matchedCand =
        typeof p.candIdx === "number" && it.candidates?.[p.candIdx]
          ? it.candidates[p.candIdx]
          : (it.candidates || []).find((c: any) => c.suggested_name === p.value) || null;
    } else if (p?.mode === "custom" && p.value.trim()) {
      exactName = p.value.trim();
    } else if (it.saved_exact_name) {
      exactName = it.saved_exact_name;
      matchedCand =
        (it.candidates || []).find(
          (c: any) =>
            (it.saved_permit_number && c.permit_number === it.saved_permit_number) ||
            c.suggested_name === it.saved_exact_name
        ) || null;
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

  const handleSaveSingleInfo = async (it: any) => {
    const p = picks[it.key];
    const modified = isItemModified(it);
    let action = "edit_only";

    if (p?.mode === "gda") action = "gda";
    else if (p?.mode === "delete") action = "delete";
    else if (p?.mode === "skip" && (it.saved_regulator === "GDA" || it.saved_regulator === "DELETE")) {
      action = "skip";
    } else if (!modified) {
      onError("변경된 업소 정보나 상태(농무부/폐업)가 없습니다.");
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
          decisions: [
            {
              key: it.key,
              row_index: it.row_index,
              action,
              edited_fields: modified ? editedMap[it.key] : undefined,
            },
          ],
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        onError(data.error || "정보 저장 실패");
        return;
      }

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
              search_keyword: updatedTarget.search_keyword || "",
              city: updatedTarget.city || "",
              county: updatedTarget.county || "",
              address: updatedTarget.address || "",
              phone: updatedTarget.phone || "",
              specialty: updatedTarget.specialty || "",
            },
          }));
        }
      }
      setEditingKey((prev) => (prev === it.key ? null : prev));
      onStatus(`'${editedMap[it.key]?.ko_name || it.ko_name}' 정보가 마스터 CSV에 저장되었습니다.`);
    } catch {
      onError("네트워크 오류가 발생했습니다.");
    } finally {
      setApplyingKey(null);
    }
  };
  const filtered = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return candItems.filter((it) => {
      if (candFilter === "unsearched" && it.searched) return false;
      if (candFilter === "has_cand" && (it.candidates || []).length === 0) return false;
      if (candFilter === "no_cand" && (!it.searched || (it.candidates || []).length > 0)) return false;
      if (candFilter === "unreviewed" && it.reviewed) return false;
      if (candFilter === "deleted" && it.saved_regulator !== "DELETE") return false;

      if (q) {
        const hay = `${it.ko_name} ${it.en_name} ${it.city} ${it.address} ${it.specialty}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [candItems, candFilter, searchQuery]);

  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const safePage = Math.min(page, totalPages);
  const paginatedItems = useMemo(() => {
    const start = (safePage - 1) * PAGE_SIZE;
    return filtered.slice(start, start + PAGE_SIZE);
  }, [filtered, safePage]);

  const handleBatchSearchPage = async () => {
    const unsearchedInPage = paginatedItems.filter((it) => !it.searched && !it.reviewed);
    if (unsearchedInPage.length === 0) {
      onError("현재 페이지에는 미검색 상태인 업소가 없습니다.");
      return;
    }

    onStatus("");
    onError("");
    let done = 0;
    for (const it of unsearchedInPage) {
      done++;
      setBatchProgress(`현재 페이지 후보 조회 중 (${done} / ${unsearchedInPage.length}): ${it.ko_name}...`);
      setResearchingKey(it.key);
      try {
        if (isItemModified(it)) {
          await fetch("/api/admin/candidates", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              decisions: [{ key: it.key, row_index: it.row_index, action: "edit_only", edited_fields: editedMap[it.key] }],
            }),
          });
        }
        const res = await fetch("/api/admin/candidates", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ mode: "research", row_index: it.row_index }),
        });
        if (!res.ok) {
          const errData = await res.json();
          onError(errData.error || `${it.ko_name} 조회 중 중단됨`);
          break;
        }
        const listRes = await fetch("/api/admin/candidates");
        const listData = await listRes.json();
        if (listRes.ok && listData.items) {
          setCandItems(listData.items);
          setCandStats(listData.stats || { total: 0, reviewed: 0 });
        }
      } catch {
        onError(`${it.ko_name} 조회 중 네트워크 오류`);
        break;
      }
    }
    setResearchingKey(null);
    setBatchProgress(null);
    onStatus(`현재 페이지 미검색 업소 ${done}건의 보건국 후보 조회가 완료되었습니다.`);
  };

  const deletedItems = useMemo(
    () => candItems.filter((it) => it.saved_regulator === "DELETE"),
    [candItems]
  );

  const handlePurgeDeleted = async () => {
    if (deletedItems.length === 0) return;
    setShowPurgeModal(false);
    setSaving(true);
    onStatus("");
    onError("");
    try {
      const res = await fetch("/api/admin/candidates", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ mode: "purge_deleted" }),
      });
      const data = await res.json();
      if (!res.ok) {
        onError(data.error || "영구 정리 중 오류가 발생했습니다.");
        return;
      }
      setPicks({});
      setEditedMap({});
      setPage(1);
      await fetchCandidates();
      onStatus(data.message);
    } catch {
      onError("영구 정리 요청 중 네트워크 오류가 발생했습니다.");
    } finally {
      setSaving(false);
    }
  };
  return (
    <div className="space-y-4">
      {showPurgeModal && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-5 shadow-xl border border-gray-200 space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-bold text-red-700">
                ⚠️ 폐업/제외({deletedItems.length}곳) 영구 삭제 확인
              </h3>
              <button
                type="button"
                onClick={() => setShowPurgeModal(false)}
                className="text-gray-400 hover:text-gray-700 font-bold"
              >
                ✕
              </button>
            </div>

            <p className="text-xs text-gray-600 leading-relaxed">
              아래 업소들이 <strong>master_restaurants.csv</strong>와 실서비스 데이터에서 영구 삭제됩니다. (실행 전 <code>.bak</code> 백업 자동 생성)
            </p>

            <div className="max-h-60 overflow-y-auto rounded-xl bg-red-50/50 border border-red-200 p-3 space-y-1.5 text-xs">
              {deletedItems.map((it) => (
                <div key={it.key} className="flex items-center justify-between gap-2 border-b border-red-100 pb-1 last:border-b-0">
                  <span className="font-bold text-gray-900">#{it.row_index} {it.ko_name}</span>
                  <span className="text-gray-500">{it.city}</span>
                </div>
              ))}
            </div>

            <div className="flex justify-end gap-2 pt-1">
              <button
                type="button"
                onClick={() => setShowPurgeModal(false)}
                className="px-3.5 py-2 rounded-xl bg-gray-100 text-gray-700 text-xs font-bold hover:bg-gray-200"
              >
                취소
              </button>
              <button
                type="button"
                onClick={handlePurgeDeleted}
                disabled={saving}
                className="px-4 py-2 rounded-xl bg-red-600 text-white text-xs font-bold hover:bg-red-700 disabled:opacity-50"
              >
                {saving ? "삭제 중..." : `🗑️ ${deletedItems.length}곳 최종 영구 삭제`}
              </button>
            </div>
          </div>
        </div>
      )}

      <div className="sticky top-2 z-20 bg-white/95 backdrop-blur rounded-2xl p-3.5 border border-gray-200 shadow-md space-y-2.5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-1.5">
            {[
              { id: "unreviewed", label: "미검수만" },
              { id: "unsearched", label: "미검색만" },
              { id: "has_cand", label: "후보 있음" },
              { id: "no_cand", label: "후보 0건" },
              { id: "deleted", label: `폐업/제외 (${deletedItems.length})` },
              { id: "all", label: `전체 (${candItems.length})` },
            ].map((f) => (
              <button
                key={f.id}
                type="button"
                onClick={() => {
                  setCandFilter(f.id as any);
                  setPage(1);
                }}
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

          <div className="flex items-center gap-2">
            <span className="text-xs text-gray-500">
              완료: <strong className="text-emerald-700">{candStats.reviewed}</strong>/{candStats.total}
            </span>
            {totalPages > 1 && (
              <div className="flex items-center gap-1 bg-gray-100 px-1.5 py-1 rounded-xl border border-gray-200 text-xs">
                <button
                  type="button"
                  onClick={() => { setPage((p) => Math.max(1, p - 1)); window.scrollTo({ top: 0, behavior: "smooth" }); }}
                  disabled={safePage <= 1}
                  className="px-1.5 py-0.5 rounded font-bold text-gray-700 hover:bg-white disabled:opacity-35"
                  title="이전 페이지"
                >
                  ◀
                </button>
                <span className="px-1.5 font-extrabold text-gray-900">{safePage} / {totalPages}</span>
                <button
                  type="button"
                  onClick={() => { setPage((p) => Math.min(totalPages, p + 1)); window.scrollTo({ top: 0, behavior: "smooth" }); }}
                  disabled={safePage >= totalPages}
                  className="px-1.5 py-0.5 rounded font-bold text-gray-700 hover:bg-white disabled:opacity-35"
                  title="다음 페이지"
                >
                  ▶
                </button>
              </div>
            )}
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2 pt-1 border-t border-gray-100">
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => { setSearchQuery(e.target.value); setPage(1); }}
            placeholder="🔍 상호명(한글/영문), 도시, 주소, 업종 검색..."
            className="flex-1 min-w-[220px] px-3 py-1.5 rounded-xl bg-gray-50 border border-gray-200 text-xs focus:bg-white focus:outline-none focus:ring-2 focus:ring-emerald-600"
          />
          {deletedItems.length > 0 && (
            <button
              type="button"
              onClick={() => setShowPurgeModal(true)}
              disabled={saving || Boolean(batchProgress) || Boolean(researchingKey)}
              className="px-3.5 py-1.5 rounded-xl bg-red-600 text-white text-xs font-bold hover:bg-red-700 disabled:opacity-50 shadow-sm transition"
            >
              🧹 폐업 영구 정리 ({deletedItems.length})
            </button>
          )}
          <button
            type="button"
            onClick={handleBatchSearchPage}
            disabled={Boolean(batchProgress) || Boolean(researchingKey) || saving}
            className="px-3.5 py-1.5 rounded-xl bg-blue-600 text-white text-xs font-bold hover:bg-blue-700 disabled:opacity-50 transition"
          >
            {batchProgress ? `⏳ ${batchProgress}` : "⚡ 현재 페이지 미검색 일괄 조회"}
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
          {paginatedItems.map((it) => {
            const isLocked = Boolean(it.applied_score || it.saved_regulator === "GDA") && !unlockedKeys[it.key];
            const curPick = picks[it.key];
            const ef = editedMap[it.key] || {
              ko_name: it.ko_name,
              en_name: it.en_name,
              search_keyword: it.search_keyword || "",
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
                      {it.saved_permit_number && (() => {
                        const [pNum, pExp] = String(it.saved_permit_number).split("|");
                        return (
                          <>
                            <span className="px-2 py-0.5 rounded bg-sky-100 text-sky-800 text-[11px] font-bold">
                              Permit: {pNum}
                            </span>
                            {pExp && (
                              <span className="px-2 py-0.5 rounded bg-teal-100 text-teal-800 text-[11px] font-bold">
                                만료: {pExp}
                              </span>
                            )}
                          </>
                        );
                      })()}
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
                    {(it.applied_score || it.saved_regulator === "GDA") && (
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
                      <div>
                        <p className="text-[11px] font-bold text-indigo-700 mb-0.5">🔎 검색 키워드 (보건국 조회용)</p>
                        <input
                          type="text"
                          value={ef.search_keyword}
                          placeholder="예: TOREORE MANDOO (비워두면 영문 상호명 사용)"
                          onChange={(e) => setEditedMap((prev) => ({ ...prev, [it.key]: { ...ef, search_keyword: e.target.value } }))}
                          className="w-full px-2 py-1 rounded border border-indigo-300 bg-indigo-50/30"
                        />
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
                      {ef.search_keyword && (
                        <p className="text-[11px] text-indigo-700 font-medium">🔎 검색 키워드: {ef.search_keyword}</p>
                      )}                      
                      <p className="text-xs text-gray-600">📍 {ef.address}</p>
                      <p className="text-xs text-gray-500">
                        🏷️ {ef.specialty} {ef.phone ? `· 📞 ${ef.phone}` : ""}
                      </p>
                      {!isLocked ? (
                        <div className="flex flex-wrap items-center gap-1.5 pt-1">
                          <button type="button" onClick={() => setEditingKey(it.key)} className="px-2.5 py-1 rounded-lg bg-white border border-gray-300 text-[11px] font-bold text-gray-800 hover:bg-gray-100">
                            ✏️ 정보 수정
                          </button>
                          <button
                            type="button"
                            onClick={() => handleSaveSingleInfo(it)}
                            disabled={applyingKey === it.key || saving}
                            className={`px-2.5 py-1 rounded-lg text-[11px] font-bold transition disabled:opacity-50 ${
                              modified || curPick?.mode === "gda" || curPick?.mode === "delete"
                                ? "bg-amber-600 text-white hover:bg-amber-700"
                                : "bg-gray-200 text-gray-800 hover:bg-gray-300"
                            }`}
                          >
                            {applyingKey === it.key ? "⏳ 처리 중..." : "💾 정보 저장"}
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
                          {it.searched && (
                            <button type="button" onClick={() => handleResearchSingle(it)} disabled={researchingKey === it.key || saving} className="px-2.5 py-1 rounded-lg bg-emerald-50 border border-emerald-300 text-emerald-800 text-[11px] font-bold hover:bg-emerald-100 disabled:opacity-50">
                              {researchingKey === it.key ? "⏳ 재검색 중..." : "🔄 새 주소로 후보 재검색"}
                            </button>
                          )}
                          {(curPick?.mode === "cand" || (curPick?.mode === "custom" && curPick.value.trim())) && (
                            <button
                              type="button"
                              onClick={() => handleApplySingleScore(it)}
                              disabled={applyingKey === it.key || saving}
                              className="px-2.5 py-1 rounded-lg bg-emerald-700 text-white text-[11px] font-bold hover:bg-emerald-800 disabled:opacity-50"
                            >
                              {applyingKey === it.key
                                ? ef.county?.toLowerCase() === "gwinnett"
                                  ? "⏳ 귀넷 허가번호 조회 및 반영 중..."
                                  : "⏳ 반영 중..."
                                : "✅ 점수 즉시 반영"}
                            </button>
                          )}
                        </div>
                      ) : (
                        <p className="text-[11px] text-emerald-700 font-semibold pt-1">
                          {it.saved_regulator === "GDA"
                            ? (() => {
                                const [pNum, pExp] = String(it.saved_permit_number || "").split("|");
                                return `✅ 농무부(GDA) 관할${pNum ? ` (${pNum}${pExp ? ` · 만료 ${pExp}` : ""})` : ""}로 확정되어 보호 중입니다.`;
                              })()
                            : `✅ 위생점수(${it.applied_score})가 실서비스 JSON에 반영되어 보호 중입니다.`}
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
                  {(it.diag_action || it.diag_text) && !it.reviewed && (
                    <div className="mt-2 bg-indigo-50/70 border border-indigo-200 rounded-xl p-2.5 text-[11px] space-y-1">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <span className="px-1.5 py-0.5 rounded bg-indigo-600 text-white font-bold">
                          🩺 {it.diag_action}
                        </span>
                        {it.diag_gda && it.diag_gda !== "대상 아님" && (
                          <span className="px-1.5 py-0.5 rounded bg-white border border-indigo-200 text-indigo-900 font-semibold">
                            {it.diag_gda}
                          </span>
                        )}
                      </div>
                      {it.diag_text && <p className="text-indigo-900 leading-snug">{it.diag_text}</p>}
                    </div>
                  )}
                </div>

                <div className={`md:col-span-7 p-4 space-y-2 ${isLocked ? "pointer-events-none opacity-65" : ""}`}>
                  {(it.candidates || []).length === 0 ? (
                    !it.searched ? (
                      <div className="py-4 px-3.5 rounded-xl bg-blue-50/70 border border-dashed border-blue-200 flex flex-wrap items-center justify-between gap-2">
                        {researchingKey === it.key ? (
                          <div className="flex items-center gap-2.5 text-xs text-blue-900">
                            <span className="inline-block w-4 h-4 border-2 border-blue-600 border-t-transparent rounded-full animate-spin" />
                            <div>
                              <p className="font-bold">보건국 DB 다중 역검색 진행 중... ({elapsedSec}초 경과)</p>
                              <p className="text-[11px] text-blue-700">주소 · 번지수 · 핵심 키워드 순으로 자동 대조하고 있습니다.</p>
                            </div>
                          </div>
                        ) : (
                          <>
                            <p className="text-xs text-blue-900 font-medium">
                              아직 보건국 후보 조회 전입니다. 버튼을 눌러 등록 후보를 검색하세요.
                            </p>
                            <button
                              type="button"
                              onClick={() => handleResearchSingle(it)}
                              disabled={Boolean(researchingKey) || Boolean(batchProgress) || saving}
                              className="px-3.5 py-1.5 rounded-xl bg-blue-600 text-white text-xs font-bold hover:bg-blue-700 disabled:opacity-50 shadow-sm transition"
                            >
                              🔍 보건국 등록 후보 검색
                            </button>
                          </>
                        )}
                      </div>
                    ) : (
                      <p className="text-xs text-gray-500 py-2">
                        검색된 보건국 후보가 없습니다. 상단 [구글 맵 확인]으로 영업 여부를 확인한 뒤 아래 옵션을 선택하세요.
                      </p>
                    )
                  ) : (
                    it.candidates.map((c: any, idx: number) => {
                      const isSelected =
                        curPick?.mode === "cand" &&
                        (typeof curPick?.candIdx === "number"
                          ? curPick.candIdx === idx
                          : curPick?.value === c.suggested_name);
                      const exactMatchReason = (c.match_reasons || []).find(
                        (r: string) => r.includes("전화번호일치") || r.includes("허가번호일치")
                      );
                      return (
                        <div
                          key={idx}
                          onClick={() =>
                            setPicks((prev) => ({
                              ...prev,
                              [it.key]: { mode: "cand", value: c.suggested_name, candIdx: idx },
                            }))
                          }
                          className={`p-2.5 rounded-xl border text-xs cursor-pointer transition ${
                            c.already_used_by
                              ? "bg-red-50/60 border-red-200"
                              : isSelected
                              ? "bg-emerald-50 border-emerald-400"
                              : exactMatchReason
                              ? "bg-emerald-50/40 border-emerald-300 hover:border-emerald-400"
                              : "bg-white border-gray-200 hover:border-emerald-300"
                          }`}
                        >
                          <div className="flex items-center justify-between gap-2">
                            <div className="flex flex-wrap items-center gap-1.5 font-bold text-gray-900">
                              <input type="radio" name={`pick_${it.key}`} checked={isSelected} readOnly />
                              <span>{c.suggested_name || c.raw_header}</span>
                              {exactMatchReason && (
                                <span className="px-1.5 py-0.5 rounded bg-emerald-600 text-white text-[10px] font-extrabold">
                                  ✨ {exactMatchReason}
                                </span>
                              )}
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
                            {c.phone ? ` · 📞 ${c.phone}` : ""}
                            {c.permit_number ? ` · 🪪 ${c.permit_number}` : ""}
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

          {totalPages > 1 && (
            <div className="bg-white rounded-2xl p-3.5 border border-gray-200 shadow-sm flex flex-wrap items-center justify-between gap-2 text-xs">
              <span className="text-gray-500">
                표시 중: <strong>{(safePage - 1) * PAGE_SIZE + 1}</strong> ~{" "}
                <strong>{Math.min(safePage * PAGE_SIZE, filtered.length)}</strong> / 총 {filtered.length}건
              </span>
              <div className="flex items-center gap-1">
                <button
                  type="button"
                  onClick={() => {
                    setPage((p) => Math.max(1, p - 1));
                    window.scrollTo({ top: 0, behavior: "smooth" });
                  }}
                  disabled={safePage <= 1}
                  className="px-3 py-1.5 rounded-lg border border-gray-300 bg-white font-bold text-gray-700 hover:bg-gray-100 disabled:opacity-40 whitespace-nowrap"
                >
                  ← 이전
                </button>

                {Array.from({ length: totalPages }, (_, idx) => idx + 1)
                  .filter((pNum) => pNum === 1 || pNum === totalPages || Math.abs(pNum - safePage) <= 2)
                  .reduce<(number | "ellipsis")[]>((acc, pNum, idx, arr) => {
                    if (idx > 0 && pNum - arr[idx - 1] > 1) acc.push("ellipsis");
                    acc.push(pNum);
                    return acc;
                  }, [])
                  .map((item, idx) =>
                    item === "ellipsis" ? (
                      <span key={`el-${idx}`} className="px-1.5 text-gray-400 font-bold">
                        …
                      </span>
                    ) : (
                      <button
                        key={item}
                        type="button"
                        onClick={() => {
                          setPage(item);
                          window.scrollTo({ top: 0, behavior: "smooth" });
                        }}
                        className={`w-8 h-8 rounded-lg font-bold border transition ${
                          safePage === item
                            ? "bg-gray-900 text-white border-gray-900"
                            : "bg-white text-gray-700 border-gray-200 hover:bg-gray-100"
                        }`}
                      >
                        {item}
                      </button>
                    )
                  )}

                <button
                  type="button"
                  onClick={() => {
                    setPage((p) => Math.min(totalPages, p + 1));
                    window.scrollTo({ top: 0, behavior: "smooth" });
                  }}
                  disabled={safePage >= totalPages}
                  className="px-3 py-1.5 rounded-lg border border-gray-300 bg-white font-bold text-gray-700 hover:bg-gray-100 disabled:opacity-40 whitespace-nowrap"
                >
                  다음 →
                </button>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
