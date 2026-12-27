"use client";

import React, { useState, useMemo, useEffect } from "react";
import { allInfoData as rawData } from "../../../data";
import CandidateReviewTab from "../../components/CandidateReviewTab";

export default function AdminPage() {
  const [password, setPassword] = useState("");
  const [authenticated, setAuthenticated] = useState(false);
  const [authLoading, setAuthLoading] = useState(false);

  const [tab, setTab] = useState<"add" | "manage" | "crawl" | "review">("add");
  const [statusMsg, setStatusMsg] = useState("");
  const [errorMsg, setErrorMsg] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [statusFading, setStatusFading] = useState(false);

  const [exportingExcel, setExportingExcel] = useState(false);

  const handleExportExcel = async () => {
    setExportingExcel(true);
    setStatusMsg("");
    setErrorMsg("");
    try {
      const res = await fetch("/api/admin/export-excel");
      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        setErrorMsg(errData.error || "엑셀 다운로드 중 오류가 발생했습니다.");
        return;
      }
      const blob = await res.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      const today = new Date().toISOString().slice(0, 10);
      a.href = url;
      a.download = `georgia_restaurants_${today}.xlsx`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
      setStatusMsg("최신 식당 데이터 엑셀 리포트 다운로드가 완료되었습니다.");
    } catch {
      setErrorMsg("엑셀 다운로드 요청 중 네트워크 오류가 발생했습니다.");
    } finally {
      setExportingExcel(false);
    }
  };  

  useEffect(() => {
    if (!statusMsg) {
      setStatusFading(false);
      return;
    }
    setStatusFading(false);
    const fadeTimer = setTimeout(() => setStatusFading(true), 2500);
    const clearTimer = setTimeout(() => {
      setStatusMsg("");
      setStatusFading(false);
    }, 3000);
  
    return () => {
      clearTimeout(fadeTimer);
      clearTimeout(clearTimer);
    };
  }, [statusMsg]);

  // 1. 신규 등록 폼 상태
  const [category, setCategory] = useState("restaurant");
  const [koName, setKoName] = useState("");
  const [enName, setEnName] = useState("");
  const [city, setCity] = useState("Duluth");
  const [county, setCounty] = useState("");
  const [address, setAddress] = useState("");
  const [specialty, setSpecialty] = useState("");

  // 2. 기존 업소 검색·수정·삭제 상태
  const [searchTerm, setSearchTerm] = useState("");
  const [editingItem, setEditingItem] = useState<any>(null);
  const [editKo, setEditKo] = useState("");
  const [editEn, setEditEn] = useState("");
  const [editAddr, setEditAddr] = useState("");
  const [editScore, setEditScore] = useState("");

  // 3. 원격 크롤러 실행 모드
  const [crawlMode, setCrawlMode] = useState("scored-others");

  const cities = [
    "Duluth", "Suwanee", "Johns Creek", "Buford", "Lawrenceville",
    "Norcross", "Doraville", "Chamblee", "Alpharetta", "Cumming",
    "Sugar Hill", "Braselton", "Dunwoody", "Lilburn", "Snellville", "Atlanta",
  ];

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setAuthLoading(true);
    setErrorMsg("");
    try {
      const res = await fetch("/api/admin", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ password, action: "verify" }),
      });
      const data = await res.json();
      if (res.ok) {
        setAuthenticated(true);
      } else {
        setErrorMsg(data.error || "비밀번호 확인 실패");
      }
    } catch {
      setErrorMsg("서버 연결 오류가 발생했습니다.");
    } finally {
      setAuthLoading(false);
    }
  };

  const callAdminApi = async (action: string, payload: any) => {
    setSubmitting(true);
    setStatusMsg("");
    setErrorMsg("");
    try {
      const res = await fetch("/api/admin", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ password, action, payload }),
      });
      const data = await res.json();
      if (res.ok) {
        setStatusMsg(data.message || "성공적으로 반영되었습니다.");
        return true;
      } else {
        setErrorMsg(data.error || "처리 중 오류가 발생했습니다.");
        return false;
      }
    } catch {
      setErrorMsg("네트워크 오류가 발생했습니다.");
      return false;
    } finally {
      setSubmitting(false);
    }
  };

  const handleAddSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!koName.trim() || !address.trim()) {
      setErrorMsg("한글 상호명과 전체 주소를 입력해 주세요.");
      return;
    }
    const ok = await callAdminApi("add", {
      category,
      ko_name: koName.trim(),
      en_name: enName.trim() || koName.trim(),
      city,
      county: county.trim(),
      address: address.trim(),
      specialty: specialty.trim(),
    });
    if (ok) {
      setKoName("");
      setEnName("");
      setCounty("");
      setAddress("");
      setSpecialty("");
    }
  };

  const startEdit = (item: any) => {
    setEditingItem(item);
    setEditKo(item.ko_name || "");
    setEditEn(item.en_name || "");
    setEditAddr(item.address || "");
    setEditScore(item.score_or_grade || "");
    setStatusMsg("");
    setErrorMsg("");
  };

  const handleEditSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingItem) return;
    const ok = await callAdminApi("edit", {
      id: editingItem.id,
      old_ko: editingItem.ko_name,
      old_en: editingItem.en_name,
      ko_name: editKo.trim(),
      en_name: editEn.trim(),
      address: editAddr.trim(),
      score_or_grade: editScore.trim(),
    });
    if (ok) setEditingItem(null);
  };

  const handleDelete = async (item: any) => {
    if (!window.confirm(`정말 '${item.ko_name} (${item.en_name})' 항목을 삭제하시겠습니까?`)) {
      return;
    }
    await callAdminApi("delete", {
      id: item.id,
      old_ko: item.ko_name,
      old_en: item.en_name,
    });
  };

  const matchedList = useMemo(() => {
    const q = searchTerm.toLowerCase().trim();
    if (!q) return rawData.slice(0, 15);
    return rawData
      .filter(
        (item: any) =>
          String(item.ko_name || "").toLowerCase().includes(q) ||
          String(item.en_name || "").toLowerCase().includes(q) ||
          String(item.address || "").toLowerCase().includes(q)
      )
      .slice(0, 30);
  }, [searchTerm]);
  if (!authenticated) {
    return (
      <div className="min-h-screen bg-[#F9F8F4] flex items-center justify-center p-4">
        <form
          onSubmit={handleLogin}
          className="bg-white rounded-2xl max-w-sm w-full p-6 shadow-md border border-gray-200 space-y-4"
        >
          <div className="text-center">
            <p className="text-xs font-bold tracking-widest text-emerald-700">ADMIN CONSOLE</p>
            <h1 className="text-xl font-extrabold text-gray-900 mt-1">조지아 한인 생활정보 관리</h1>
            <p className="text-xs text-gray-500 mt-1">관리자 비밀번호를 입력하세요.</p>
          </div>
          {errorMsg && (
            <p className="text-xs text-red-600 bg-red-50 border border-red-200 rounded-xl p-2.5 text-center font-medium">
              {errorMsg}
            </p>
          )}
          <input
            type="password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="관리자 비밀번호"
            className="w-full px-3.5 py-2.5 rounded-xl bg-gray-50 border border-gray-200 text-sm focus:bg-white focus:outline-none focus:ring-2 focus:ring-emerald-600"
          />
          <button
            type="submit"
            disabled={authLoading}
            className="w-full py-2.5 rounded-xl bg-gray-900 text-white text-sm font-bold hover:bg-gray-800 disabled:opacity-50 transition"
          >
            {authLoading ? "확인 중..." : "로그인"}
          </button>
          <div className="text-center">
            <a href="/" className="text-xs text-gray-400 underline hover:text-gray-700">
              ← 메인 서비스로 돌아가기
            </a>
          </div>
        </form>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#F9F8F4] text-gray-900 pb-16">
      <div className={`${tab === "review" ? "max-w-5xl" : "max-w-2xl"} mx-auto pt-8 px-4 space-y-5`}>
        <div className="flex items-center justify-between">
          <div>
            <p className="text-xs font-bold tracking-widest text-emerald-700">ADMIN CONSOLE</p>
            <h1 className="text-2xl font-extrabold text-gray-900">데이터 관리 대시보드</h1>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={handleExportExcel}
              disabled={exportingExcel}
              className="px-3 py-1.5 rounded-xl bg-emerald-50 border border-emerald-200 text-xs font-bold text-emerald-800 hover:bg-emerald-100 disabled:opacity-50 transition"
            >
              {exportingExcel ? "⏳ 엑셀 생성 중..." : "📊 엑셀 다운로드"}
            </button>          
            <a
              href="/"
              className="px-3 py-1.5 rounded-xl bg-white border border-gray-200 text-xs font-semibold text-gray-700 hover:bg-gray-50"
            >
              메인 보기 ↗
            </a>
          </div>
        </div>

        <div className="grid grid-cols-4 gap-2 bg-white p-1.5 rounded-2xl border border-gray-200 shadow-sm">
          <button
            onClick={() => {
              setTab("add");
              setStatusMsg("");
              setErrorMsg("");
            }}
            className={`py-2 rounded-xl text-xs font-bold transition ${
              tab === "add" ? "bg-emerald-700 text-white" : "text-gray-600 hover:bg-gray-50"
            }`}
          >
            🆕 신규 등록
          </button>
          <button
            onClick={() => {
              setTab("manage");
              setStatusMsg("");
              setErrorMsg("");
            }}
            className={`py-2 rounded-xl text-xs font-bold transition ${
              tab === "manage" ? "bg-emerald-700 text-white" : "text-gray-600 hover:bg-gray-50"
            }`}
          >
            ✏️ 수정 · 삭제
          </button>
          <button
            onClick={() => {
              setTab("crawl");
              setStatusMsg("");
              setErrorMsg("");
            }}
            className={`py-2 rounded-xl text-xs font-bold transition ${
              tab === "crawl" ? "bg-emerald-700 text-white" : "text-gray-600 hover:bg-gray-50"
            }`}
          >
            🔄 위생점수 수집
          </button>
          <button
            onClick={() => {
              setTab("review");
              setStatusMsg("");
              setErrorMsg("");
            }}
            className={`py-2 rounded-xl text-xs font-bold transition ${
              tab === "review" ? "bg-emerald-700 text-white" : "text-gray-600 hover:bg-gray-50"
            }`}
          >
            🔍 후보 검수
          </button>          
        </div>

        {statusMsg && (
          <div
            className={`bg-emerald-50 border border-emerald-200 text-emerald-900 rounded-2xl p-3.5 text-xs font-semibold flex items-center justify-between transition-opacity duration-500 ${
              statusFading ? "opacity-0" : "opacity-100"
            }`}
          >
            <span>✅ {statusMsg}</span>
            <button
              type="button"
              onClick={() => setStatusMsg("")}
              className="text-emerald-700 hover:text-emerald-950 ml-3 font-bold"
              title="닫기"
            >
              ✕
            </button>
          </div>
        )}
        {errorMsg && (
          <div className="bg-red-50 border border-red-200 text-red-700 rounded-2xl p-3.5 text-xs font-semibold">
            ⚠️ {errorMsg}
          </div>
        )}

        {tab === "add" && (
          <form
            onSubmit={handleAddSubmit}
            className="bg-white rounded-2xl p-5 border border-gray-200 shadow-sm space-y-3.5"
          >
            <h2 className="text-base font-bold text-gray-900">신규 업소 · 병원 등록</h2>
            <div className="grid grid-cols-2 gap-2">
              {[
                { id: "restaurant", label: "🍽️ 식당 · 베이커리" },
                { id: "hospital", label: "🏥 병원 · 클리닉" },
              ].map((c) => (
                <button
                  type="button"
                  key={c.id}
                  onClick={() => setCategory(c.id)}
                  className={`py-2.5 rounded-xl border text-xs font-bold transition ${
                    category === c.id
                      ? "bg-gray-900 text-white border-gray-900"
                      : "bg-gray-50 text-gray-700 border-gray-200"
                  }`}
                >
                  {c.label}
                </button>
              ))}
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-bold text-gray-700 mb-1">한글 상호명 *</label>
                <input
                  type="text"
                  required
                  value={koName}
                  onChange={(e) => setKoName(e.target.value)}
                  placeholder="예: 원도 순두부"
                  className="w-full px-3 py-2 rounded-xl bg-gray-50 border border-gray-200 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-bold text-gray-700 mb-1">영문 상호명 (보건국 검색용)</label>
                <input
                  type="text"
                  value={enName}
                  onChange={(e) => setEnName(e.target.value)}
                  placeholder="예: Won Do Tofu"
                  className="w-full px-3 py-2 rounded-xl bg-gray-50 border border-gray-200 text-sm"
                />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-bold text-gray-700 mb-1">도시 (City) *</label>
                <select
                  value={city}
                  onChange={(e) => setCity(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl bg-gray-50 border border-gray-200 text-sm"
                >
                  {cities.map((c) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-bold text-gray-700 mb-1">카운티 (비워두면 자동 지정)</label>
                <input
                  type="text"
                  value={county}
                  onChange={(e) => setCounty(e.target.value)}
                  placeholder="예: Gwinnett / Fulton"
                  className="w-full px-3 py-2 rounded-xl bg-gray-50 border border-gray-200 text-sm"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-bold text-gray-700 mb-1">전체 주소 *</label>
              <input
                type="text"
                required
                value={address}
                onChange={(e) => setAddress(e.target.value)}
                placeholder="예: 3040 Steve Reynolds Blvd Duluth GA 30096"
                className="w-full px-3 py-2 rounded-xl bg-gray-50 border border-gray-200 text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-bold text-gray-700 mb-1">세부 업종 / 진료과</label>
              <input
                type="text"
                value={specialty}
                onChange={(e) => setSpecialty(e.target.value)}
                placeholder={category === "restaurant" ? "예: 한식 · 고기구이" : "예: 내과 · 가정의학"}
                className="w-full px-3 py-2 rounded-xl bg-gray-50 border border-gray-200 text-sm"
              />
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full py-3 rounded-xl bg-emerald-700 text-white text-sm font-bold hover:bg-emerald-800 disabled:opacity-50 transition"
            >
              {submitting ? "GitHub 저장소에 반영 중..." : "저장 및 실전 사이트 배포"}
            </button>
          </form>
        )}
        {tab === "manage" && (
          <div className="space-y-4">
            <div className="bg-white rounded-2xl p-4 border border-gray-200 shadow-sm">
              <input
                type="text"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                placeholder="수정하거나 삭제할 상호명 또는 주소 검색..."
                className="w-full px-3.5 py-2.5 rounded-xl bg-gray-50 border border-gray-200 text-sm"
              />
            </div>

            {editingItem && (
              <form
                onSubmit={handleEditSave}
                className="bg-amber-50/70 rounded-2xl p-5 border border-amber-200 space-y-3"
              >
                <div className="flex justify-between items-center">
                  <h3 className="text-sm font-bold text-gray-900">✏️ 정보 수정: {editingItem.ko_name}</h3>
                  <button
                    type="button"
                    onClick={() => setEditingItem(null)}
                    className="text-xs text-gray-500 underline"
                  >
                    취소
                  </button>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                  <div>
                    <label className="block text-xs font-bold text-gray-700 mb-1">한글명</label>
                    <input
                      type="text"
                      value={editKo}
                      onChange={(e) => setEditKo(e.target.value)}
                      className="w-full px-3 py-2 rounded-xl bg-white border border-gray-200 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-bold text-gray-700 mb-1">영문명</label>
                    <input
                      type="text"
                      value={editEn}
                      onChange={(e) => setEditEn(e.target.value)}
                      className="w-full px-3 py-2 rounded-xl bg-white border border-gray-200 text-sm"
                    />
                  </div>
                </div>
                <div>
                  <label className="block text-xs font-bold text-gray-700 mb-1">주소</label>
                  <input
                    type="text"
                    value={editAddr}
                    onChange={(e) => setEditAddr(e.target.value)}
                    className="w-full px-3 py-2 rounded-xl bg-white border border-gray-200 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-gray-700 mb-1">점수 / 등급 / 진료과</label>
                  <input
                    type="text"
                    value={editScore}
                    onChange={(e) => setEditScore(e.target.value)}
                    className="w-full px-3 py-2 rounded-xl bg-white border border-gray-200 text-sm"
                  />
                </div>
                <button
                  type="submit"
                  disabled={submitting}
                  className="w-full py-2.5 rounded-xl bg-gray-900 text-white text-xs font-bold hover:bg-gray-800 disabled:opacity-50"
                >
                  {submitting ? "저장 중..." : "수정 내용 저장 및 배포"}
                </button>
              </form>
            )}

            <div className="space-y-2.5">
              {matchedList.map((item: any, idx: number) => (
                <div
                  key={`${item.id}-${idx}`}
                  className="bg-white rounded-2xl p-4 border border-gray-200 flex items-center justify-between gap-3"
                >
                  <div className="min-w-0">
                    <p className="text-sm font-bold text-gray-900 truncate">
                      {item.ko_name}{" "}
                      <span className="text-xs font-normal text-gray-400">({item.en_name})</span>
                    </p>
                    <p className="text-xs text-gray-500 truncate mt-0.5">{item.address}</p>
                    <p className="text-[11px] text-emerald-700 font-semibold mt-0.5">{item.score_or_grade}</p>
                  </div>
                  <div className="flex items-center gap-1.5 shrink-0">
                    <button
                      onClick={() => startEdit(item)}
                      className="px-2.5 py-1.5 rounded-lg bg-gray-100 hover:bg-gray-200 text-xs font-semibold text-gray-800"
                    >
                      수정
                    </button>
                    <button
                      onClick={() => handleDelete(item)}
                      disabled={submitting}
                      className="px-2.5 py-1.5 rounded-lg bg-red-50 hover:bg-red-100 text-xs font-semibold text-red-700"
                    >
                      삭제
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {tab === "crawl" && (
          <div className="bg-white rounded-2xl p-5 border border-gray-200 shadow-sm space-y-4">
            <div>
              <h2 className="text-base font-bold text-gray-900">조지아 보건부(GA DPH) 원격 위생점수 수집</h2>
              <p className="text-xs text-gray-500 mt-1">
                신규 식당을 등록하거나 주소를 수정한 뒤 아래 버튼을 누르면 클라우드 로봇이 보건국 점수를 즉시 조회해 반영합니다.
              </p>
            </div>
            <div className="space-y-2">
              {[
                { id: "scored-others", title: "기타 카운티(풀턴·포사이스 등) 확정 업소 갱신 (22곳 · 약 3~4분)" },
                { id: "scored-gwinnett", title: "귀넷 카운티(GNR) 확정 업소 갱신 (120곳 · 약 12~16분)" },
                { id: "scored-all", title: "전체 확정 업소(점수 확보) 갱신 (142곳 · 약 15~20분)" },
                { id: "only-new", title: "점수 미확보(보건국 조회) 식당 조회 (약 35분+ · 차단 주의)" },
                { id: "sync-only", title: "크롤링 없이 CSV ↔ JSON 동기화만 실행 (즉시 완료)" },
              ].map((m) => (
                <label
                  key={m.id}
                  className={`flex items-center gap-2.5 p-3 rounded-xl border text-xs font-semibold cursor-pointer ${
                    crawlMode === m.id
                      ? "bg-emerald-50 border-emerald-300 text-emerald-900"
                      : "bg-gray-50 border-gray-200 text-gray-700"
                  }`}
                >
                  <input
                    type="radio"
                    name="crawlMode"
                    checked={crawlMode === m.id}
                    onChange={() => setCrawlMode(m.id)}
                  />
                  <span>{m.title}</span>
                </label>
              ))}
            </div>
            <button
              onClick={() => callAdminApi("trigger_crawl", { mode: crawlMode })}
              disabled={submitting}
              className="w-full py-3 rounded-xl bg-gray-900 text-white text-sm font-bold hover:bg-gray-800 disabled:opacity-50 transition"
            >
              {submitting ? "실행 요청 중..." : "🚀 원격 위생점수 수집 실행"}
            </button>
          </div>
        )}
        {tab === "review" && (
          <CandidateReviewTab onStatus={setStatusMsg} onError={setErrorMsg} />
        )}        
      </div>
    </div>
  );
}
