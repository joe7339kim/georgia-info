"use client";

import { useEffect, useId, useMemo, useState } from "react";
import type { Category, Place, StatusColor } from "@/lib/types";

const categories: { id: "all" | Category; label: string }[] = [
  { id: "all", label: "전체" },
  { id: "restaurant", label: "식당 위생" },
  { id: "school", label: "학교·학군" },
  { id: "hospital", label: "병원·의료" },
];

const cities: { id: string; label: string }[] = [
  { id: "all", label: "전체 지역" },
  { id: "Duluth", label: "둘루스" },
  { id: "Johns Creek", label: "존스크릭" },
  { id: "Suwanee", label: "스와니" },
];

const badgeClass: Record<StatusColor, string> = {
  green: "bg-emerald-100 text-emerald-900 ring-emerald-300",
  yellow: "bg-amber-100 text-amber-950 ring-amber-300",
  blue: "bg-sky-100 text-sky-950 ring-sky-300",
  purple: "bg-violet-100 text-violet-950 ring-violet-300",
};

const railClass: Record<StatusColor, string> = {
  green: "border-l-emerald-500",
  yellow: "border-l-amber-400",
  blue: "border-l-sky-500",
  purple: "border-l-violet-500",
};

function reportLines(text: string) {
  return text
    .split("\n")
    .map((line) => line.replace(/^•\s*/, "").trim())
    .filter(Boolean);
}

function formatDate(value: string) {
  const [year, month, day] = value.split("-");
  if (!year || !month || !day) return value;
  return `${year}.${month}.${day}`;
}

export function Explorer({ places }: { places: Place[] }) {
  const [category, setCategory] = useState<"all" | Category>("all");
  const [city, setCity] = useState("all");
  const [query, setQuery] = useState("");
  const [selected, setSelected] = useState<Place | null>(null);
  const titleId = useId();

  const filtered = useMemo(() => {
    const needle = query.trim().toLowerCase();
    return places.filter((place) => {
      if (category !== "all" && place.category !== category) return false;
      if (city !== "all" && place.city !== city) return false;
      if (!needle) return true;
      const haystack = [
        place.ko_name,
        place.en_name,
        place.city,
        place.city_ko,
        place.county,
        place.address,
        place.category_label,
        place.score_or_grade,
        place.ai_summary.one_line,
      ]
        .join(" ")
        .toLowerCase();
      return haystack.includes(needle);
    });
  }, [places, category, city, query]);

  useEffect(() => {
    if (!selected) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") setSelected(null);
    };
    const previous = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    window.addEventListener("keydown", onKey);
    return () => {
      document.body.style.overflow = previous;
      window.removeEventListener("keydown", onKey);
    };
  }, [selected]);

  return (
    <div className="mx-auto min-h-full w-full max-w-3xl px-4 pb-16 pt-5 sm:px-6">
      <header className="mb-5">
        <p className="text-xs font-semibold tracking-[0.16em] text-emerald-800">
          GWINNETT · FULTON · FORSYTH
        </p>
        <h1 className="mt-1 text-[1.7rem] font-bold leading-tight tracking-tight text-stone-900">
          조지아 한인 생활정보
        </h1>
        <p className="mt-2 text-[15px] leading-6 text-stone-600">
          식당 위생, 학교·학군, 병원·의료를 한 화면에서 찾아보세요.
        </p>
      </header>

      <div className="sticky top-0 z-20 -mx-4 mb-4 bg-[#f3eee4]/90 px-4 py-3 backdrop-blur-md sm:-mx-6 sm:px-6">
        <label className="block">
          <span className="sr-only">장소 검색</span>
          <input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            type="search"
            placeholder='검색: 서라벌, 둘루스, Bakery, Northview'
            className="w-full rounded-2xl border border-stone-300 bg-white px-4 py-3 text-base text-stone-900 shadow-sm outline-none ring-emerald-700 placeholder:text-stone-400 focus:ring-2"
          />
        </label>

        <div className="mt-3 flex gap-2 overflow-x-auto pb-1">
          {categories.map((item) => {
            const active = category === item.id;
            return (
              <button
                key={item.id}
                type="button"
                aria-pressed={active}
                onClick={() => setCategory(item.id)}
                className={`shrink-0 rounded-full px-3.5 py-2 text-sm font-semibold transition ${
                  active
                    ? "bg-stone-900 text-white"
                    : "bg-white text-stone-700 ring-1 ring-stone-300"
                }`}
              >
                {item.label}
              </button>
            );
          })}
        </div>

        <div className="mt-2 flex gap-2 overflow-x-auto pb-1">
          {cities.map((item) => {
            const active = city === item.id;
            return (
              <button
                key={item.id}
                type="button"
                aria-pressed={active}
                onClick={() => setCity(item.id)}
                className={`shrink-0 rounded-full px-3.5 py-2 text-sm font-medium transition ${
                  active
                    ? "bg-emerald-800 text-white"
                    : "bg-white/80 text-stone-600 ring-1 ring-stone-200"
                }`}
              >
                {item.label}
              </button>
            );
          })}
        </div>
      </div>

      <p className="mb-3 text-sm font-medium text-stone-500">
        {filtered.length}곳
      </p>

      {filtered.length === 0 ? (
        <div className="rounded-3xl border border-dashed border-stone-300 bg-white/70 px-5 py-12 text-center text-stone-600">
          조건에 맞는 장소가 없습니다. 검색어나 필터를 바꿔 보세요.
        </div>
      ) : (
        <ul className="flex flex-col gap-3">
          {filtered.map((place) => (
            <li key={place.id}>
              <button
                type="button"
                onClick={() => setSelected(place)}
                className={`w-full rounded-3xl border border-stone-200 border-l-4 bg-[#fffdf8] p-4 text-left shadow-sm transition active:scale-[0.99] ${railClass[place.status_color]}`}
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <p className="text-xs font-semibold text-stone-500">
                      {place.category_label}
                      <span className="px-1.5 text-stone-300">·</span>
                      {place.city_ko}
                      <span className="px-1.5 text-stone-300">·</span>
                      {place.county}
                    </p>
                    <h2 className="mt-1 text-lg font-bold leading-snug text-stone-900">
                      {place.ko_name}
                    </h2>
                    <p className="text-sm text-stone-500">{place.en_name}</p>
                  </div>
                  <span
                    className={`shrink-0 rounded-2xl px-2.5 py-1.5 text-center text-xs font-bold leading-tight ring-1 ${badgeClass[place.status_color]}`}
                  >
                    {place.score_or_grade}
                  </span>
                </div>
                <p className="mt-3 text-[15px] leading-6 text-stone-700">
                  {place.ai_summary.one_line}
                </p>
                <p className="mt-3 text-xs text-stone-400">
                  업데이트 {formatDate(place.updated_date)} · 눌러서 자세히 보기
                </p>
              </button>
            </li>
          ))}
        </ul>
      )}

      {selected ? (
        <div
          className="fixed inset-0 z-50 flex items-end justify-center bg-stone-950/50 p-0 sm:items-center sm:p-6"
          onClick={() => setSelected(null)}
        >
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby={titleId}
            className="max-h-[92dvh] w-full overflow-y-auto rounded-t-3xl bg-[#fffdf8] p-5 shadow-2xl sm:max-w-xl sm:rounded-3xl sm:p-7"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="mb-4 flex items-start justify-between gap-3">
              <p className="text-sm font-semibold text-stone-500">
                {selected.category_label} · {selected.city_ko} · {selected.county}{" "}
                County
              </p>
              <button
                type="button"
                onClick={() => setSelected(null)}
                className="shrink-0 rounded-full bg-stone-100 px-3 py-1.5 text-sm font-semibold text-stone-700"
              >
                닫기
              </button>
            </div>

            <h2
              id={titleId}
              className="text-2xl font-bold leading-tight text-stone-950"
            >
              {selected.ko_name}
            </h2>
            <p className="mt-1 text-base text-stone-500">{selected.en_name}</p>

            <div className="mt-4 flex flex-wrap items-center gap-2">
              <span
                className={`rounded-2xl px-3 py-2 text-sm font-bold ring-1 ${badgeClass[selected.status_color]}`}
              >
                {selected.score_or_grade}
              </span>
              <span className="text-sm text-stone-500">
                기준일 {formatDate(selected.updated_date)}
              </span>
            </div>

            <p className="mt-4 text-base leading-7 text-stone-800">
              {selected.ai_summary.one_line}
            </p>
            <p className="mt-2 text-sm leading-6 text-stone-500">
              {selected.address}
            </p>

            <section className="mt-6">
              <h3 className="text-sm font-bold tracking-wide text-stone-900">
                상세 리포트
              </h3>
              <ul className="mt-2 flex flex-col gap-3">
                {reportLines(selected.ai_summary.detailed_report).map((line) => (
                  <li
                    key={line}
                    className="text-[17px] leading-7 text-stone-800"
                  >
                    {line}
                  </li>
                ))}
              </ul>
            </section>

            <section className="mt-6 rounded-2xl bg-amber-50 px-4 py-4 ring-1 ring-amber-200">
              <h3 className="text-sm font-bold text-amber-950">팁</h3>
              <p className="mt-2 text-[17px] font-medium leading-7 text-amber-950">
                {selected.ai_summary.tip}
              </p>
            </section>

            <section className="mt-6 border-t border-stone-200 pt-4">
              <h3 className="text-xs font-semibold text-stone-400">원문 기록</h3>
              <p className="mt-2 text-sm leading-6 text-stone-500">
                {selected.raw_details}
              </p>
            </section>
          </div>
        </div>
      ) : null}
    </div>
  );
}
