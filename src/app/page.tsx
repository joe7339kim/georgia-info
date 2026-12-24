"use client";

import React, { useState, useMemo, useEffect, useRef } from "react";
import rawData from "../../sample_data.json";

const h = React.createElement;

export default function Home() {
  const [lang, setLang] = useState("ko");
  const [selectedCategories, setSelectedCategories] = useState([]);
  const [selectedCities, setSelectedCities] = useState([]);
  const [selectedSpecialties, setSelectedSpecialties] = useState([]);
  const [selectedSchoolLevels, setSelectedSchoolLevels] = useState(["high"]);
  const [openDropdown, setOpenDropdown] = useState(null);
  const [sortBy, setSortBy] = useState("recent");
  const [searchQuery, setSearchQuery] = useState("");
  const [visibleCount, setVisibleCount] = useState(10);
  const [showTopBtn, setShowTopBtn] = useState(false);
  const [selectedItem, setSelectedItem] = useState(null);
  const [favorites, setFavorites] = useState([]);
  const [onlyFavorites, setOnlyFavorites] = useState(false);
  const [onlyScored, setOnlyScored] = useState(false);
  const [copiedToast, setCopiedToast] = useState("");
  const filterBarRef = useRef(null);
  const [showScoreTip, setShowScoreTip] = useState(false);
  const scoreTipTimerRef = useRef(null);
  const [reportModalOpen, setReportModalOpen] = useState(false);
  const [reportType, setReportType] = useState("update");
  const [reportTargetName, setReportTargetName] = useState("");
  const [reportCity, setReportCity] = useState("");
  const [reportDetails, setReportDetails] = useState("");
  const [reportSubmitting, setReportSubmitting] = useState(false);

  const openReportModal = (presetItem = null) => {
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
    setReportModalOpen(true);
  };

  const handleReportSubmit = async (e) => {
    e.preventDefault();
    if (!reportTargetName.trim() || !reportDetails.trim()) {
      showToast(
        lang === "ko"
          ? "업소명과 제보 내용을 입력해 주세요."
          : "Please enter the place name and details."
      );
      return;
    }
    setReportSubmitting(true);
    const typeLabels = {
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
        setReportModalOpen(false);
        setReportTargetName("");
        setReportCity("");
        setReportDetails("");
        showToast(
          lang === "ko"
            ? "✅ 소중한 제보가 접수되었습니다! 감사합니다."
            : "✅ Thank you! Your report has been submitted."
        );
      } else {
        showToast(
          lang === "ko"
            ? "전송 중 오류가 발생했습니다. 잠시 후 다시 시도해 주세요."
            : "Submission failed. Please try again."
        );
      }
    } catch {
      showToast(
        lang === "ko"
          ? "네트워크 오류가 발생했습니다. 인터넷 연결을 확인해 주세요."
          : "Network error. Please check your connection."
      );
    } finally {
      setReportSubmitting(false);
    }
  };

  const triggerScoreTip = () => {
    setShowScoreTip(true);
    if (scoreTipTimerRef.current) clearTimeout(scoreTipTimerRef.current);
    scoreTipTimerRef.current = setTimeout(() => {
      setShowScoreTip(false);
    }, 2000);
  };  

  useEffect(() => {
    try {
      const saved = localStorage.getItem("georgia_info_favs");
      if (saved) setFavorites(JSON.parse(saved));
    } catch {}

    const handleScroll = () => setShowTopBtn(window.scrollY > 300);
    const handleClickOutside = (e) => {
      if (!e.target.closest("[data-dropdown-zone]")) {
        setOpenDropdown(null);
      }
    };
    window.addEventListener("scroll", handleScroll);
    document.addEventListener("mousedown", handleClickOutside);
    document.addEventListener("touchstart", handleClickOutside);
    return () => {
      window.removeEventListener("scroll", handleScroll);
      document.removeEventListener("mousedown", handleClickOutside);
      document.removeEventListener("touchstart", handleClickOutside);
    };
  }, []);

  useEffect(() => {
    setVisibleCount(10);
  }, [selectedCategories, selectedCities, selectedSpecialties, selectedSchoolLevels, searchQuery, sortBy, onlyFavorites, onlyScored]);

  const showToast = (msg) => {
    setCopiedToast(msg);
    setTimeout(() => setCopiedToast(""), 2200);
  };

  const toggleFavorite = (e, id) => {
    if (e) e.stopPropagation();
    setFavorites((prev) => {
      const exists = prev.includes(id);
      const next = exists ? prev.filter((item) => item !== id) : [...prev, id];
      try {
        localStorage.setItem("georgia_info_favs", JSON.stringify(next));
      } catch {}
      showToast(
        exists
          ? lang === "ko" ? "즐겨찾기에서 해제되었습니다." : "Removed from saved."
          : lang === "ko" ? "★ 즐겨찾기에 저장되었습니다." : "★ Saved to favorites."
      );
      return next;
    });
  };

  const handleCopyAddress = (address) => {
    if (navigator.clipboard) {
      navigator.clipboard.writeText(address);
      showToast(lang === "ko" ? "📋 주소가 복사되었습니다." : "📋 Address copied.");
    }
  };

  const handleShareItem = async (item) => {
    const isKo = lang === "ko";
    const siteUrl = "https://georgia-info.vercel.app";
    const mapUrl = [
      "https://www" + ".google.com",
      "maps",
      "search",
      "?api=1&query=" + encodeURIComponent(item.address),
    ].join("/");

    const catEmoji =
      item.category === "restaurant" ? "🍽️" : item.category === "school" ? "🏫" : "🏥";
    const catName = getCategoryLabel(item.category, item.category_label);
    const cityName = isKo ? item.city_ko : item.city;
    const title = isKo ? `${item.ko_name} (${item.en_name})` : `${item.en_name} (${item.ko_name})`;
    const badgeText = isKo ? item.score_or_grade : item.score_or_grade_en;
    const summary = isKo ? item.ai_summary : item.ai_summary_en;

    const lines = [
      isKo
        ? `${catEmoji} [조지아 한인 생활정보] ${catName}`
        : `${catEmoji} [Georgia Local Info] ${catName}`,
      `━━━━━━━━━━━━━━━━━━`,
      `📌 ${title}`,
      isKo ? `🏅 등급/지표: ${badgeText}` : `🏅 Rating/Score: ${badgeText}`,
      isKo
        ? `📍 지역/주소: ${cityName} (${item.county}) · ${item.address}`
        : `📍 Location: ${cityName} (${item.county}) · ${item.address}`,
      ``,
    ];

    if (item.category === "restaurant") {
      const dm = isKo ? item.dining_metrics : item.dining_metrics_en;
      if (dm) {
        lines.push(
          isKo ? `📋 검사 유형·추이: ${dm.history}` : `📋 Inspection & History: ${dm.history}`,
          isKo ? `⚠️ 주요 감점 내역: ${dm.deduction}` : `⚠️ Key Deduction: ${dm.deduction}`,
          isKo ? `✅ 현장 시정 여부: ${dm.cos}` : `✅ Corrected On-Site: ${dm.cos}`,
          isKo ? `🔁 반복 위반 여부: ${dm.repeat}` : `🔁 Repeat Violation: ${dm.repeat}`,
          ``
        );
      }
    } else if (item.category === "school") {
      const m = isKo ? item.school_metrics : item.school_metrics_en;
      if (m) {
        lines.push(
          isKo ? `🏫 초·중·고 클러스터: ${m.cluster}` : `🏫 School Cluster: ${m.cluster}`,
          isKo ? `📊 주정부 학업 성취도: ${m.academics}` : `📊 Academic Proficiency: ${m.academics}`,
          isKo ? `🎓 대입·특화 지표: ${m.college_prep}` : `🎓 College & Programs: ${m.college_prep}`,
          isKo ? `🌏 재학생 구성: ${m.demographics}` : `🌏 Student Demographics: ${m.demographics}`,
          ``
        );
      }
    } else if (item.category === "hospital") {
      const hm = isKo ? item.hospital_metrics : item.hospital_metrics_en;
      if (hm) {
        lines.push(
          isKo ? `🚨 응급·외상 등급: ${hm.emergency}` : `🚨 ER & Trauma Level: ${hm.emergency}`,
          isKo ? `🏥 주요 특화 진료: ${hm.specialties}` : `🏥 Specialized Centers: ${hm.specialties}`,
          isKo ? `🗣️ 한국어 지원: ${hm.korean_support}` : `🗣️ Korean Support: ${hm.korean_support}`,
          isKo ? `⭐ 연방 평가·보험: ${hm.rating_insurance}` : `⭐ Rating & Insurance: ${hm.rating_insurance}`,
          ``
        );
      }
    }

    if (summary) {
      lines.push(
        isKo ? `📝 상세 리포트` : `📝 Detailed Report`,
        summary.detailed_report,
        ``
      );
      if (summary.tip) {
        lines.push(
          isKo ? `💡 지역·정착 팁: ${summary.tip}` : `💡 Local Tip: ${summary.tip}`,
          ``
        );
      }
    }

    lines.push(
      `━━━━━━━━━━━━━━━━━━`,
      isKo ? `🗺️ 구글 지도: ${mapUrl}` : `🗺️ Google Maps: ${mapUrl}`,
      isKo ? `🔎 더 많은 정보: ${siteUrl}` : `🔎 More Info: ${siteUrl}`
    );

    const formattedText = lines.join("\n");
    const toastMsg = isKo
      ? "💬 카톡 공유용 상세 정보가 복사되었습니다!"
      : "💬 Detailed info copied for sharing!";

    try {
      await navigator.clipboard.writeText(formattedText);
      showToast(toastMsg);
    } catch {
      const textarea = document.createElement("textarea");
      textarea.value = formattedText;
      document.body.appendChild(textarea);
      textarea.select();
      document.execCommand("copy");
      document.body.removeChild(textarea);
      showToast(toastMsg);
    }
  };

  const toggleCategory = (id) => {
    setSelectedCategories((prev) => {
      const next = prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id];
      if (!next.includes("hospital")) setSelectedSpecialties([]);
      if (!next.includes("school")) setSelectedSchoolLevels(["high"]);
      if (next.length > 0 && !next.includes("restaurant")) setOnlyScored(false);
      return next;
    });
  };

  const toggleCity = (id) => {
    setSelectedCities((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const toggleSpecialty = (id) => {
    setSelectedSpecialties((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const toggleSchoolLevel = (id) => {
    setSelectedSchoolLevels((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const resetAllFilters = () => {
    setSelectedCategories([]);
    setSelectedCities([]);
    setSelectedSpecialties([]);
    setSelectedSchoolLevels(["high"]);
    setSearchQuery("");
    setOnlyFavorites(false);
    setOnlyScored(false);
  };

  const matchSchoolLevel = (item, levelIds) => {
    if (levelIds.length === 0) return true;
    const text = `${item.en_name} ${item.ko_name}`.toLowerCase();
    const isElem = text.includes("elementary") || text.includes("초등");
    const isMid = text.includes("middle") || text.includes("중학") || text.includes("중교");
    const isHigh =
      text.includes("high") ||
      text.includes("고등") ||
      text.includes("고교") ||
      text.includes("gsmst") ||
      text.includes("academy") ||
      (!isElem && !isMid);

    return levelIds.some((lid) => {
      if (lid === "high") return isHigh;
      if (lid === "middle") return isMid;
      if (lid === "elementary") return isElem;
      return true;
    });
  };

  const matchMedicalSpecialty = (item, specIds) => {
    if (specIds.length === 0) return true;
    const text = `${item.ko_name} ${item.en_name} ${item.raw_details || ""} ${
      item.hospital_metrics ? item.hospital_metrics.specialties : ""
    }`.toLowerCase();

    return specIds.some((sid) => {
      if (sid === "er") return text.includes("acute") || text.includes("종합병원") || text.includes("urgent") || text.includes("응급");
      if (sid === "internal") return text.includes("internal") || text.includes("family") || text.includes("primary") || text.includes("내과") || text.includes("가정의학");
      if (sid === "peds_obgyn") return text.includes("pediatric") || text.includes("ob/gyn") || text.includes("소아") || text.includes("산부인과");
      if (sid === "dental") return text.includes("dent") || text.includes("치과");
      if (sid === "oriental") return text.includes("acupuncture") || text.includes("oriental") || text.includes("chiropractic") || text.includes("rehab") || text.includes("한의원") || text.includes("척추");
      if (sid === "eye_ent") return text.includes("ophthalm") || text.includes("optom") || text.includes("otolaryngol") || text.includes("안과") || text.includes("이비인후과");
      if (sid === "derm_etc") return text.includes("dermatol") || text.includes("mental") || text.includes("psych") || text.includes("surgery") || text.includes("podiatr") || text.includes("allergy") || text.includes("피부과") || text.includes("정신건강") || text.includes("외과") || text.includes("전문의 클리닉");
      return true;
    });
  };

  const extractNumericScore = (item) => {
    const match = String(item.score_or_grade || "").match(/(\d{2,3})/);
    return match ? parseInt(match[1], 10) : null;
  };

  const filteredItems = useMemo(() => {
    const list = rawData.filter((item) => {
      if (onlyFavorites && !favorites.includes(item.id)) return false;
      if (onlyScored && (item.category !== "restaurant" || extractNumericScore(item) === null)) {
        return false;
      }
      const matchCat =
        selectedCategories.length === 0 || selectedCategories.includes(item.category);
      const matchCity =
        selectedCities.length === 0 || selectedCities.includes(item.city);
      const matchSpec =
        item.category !== "hospital" || matchMedicalSpecialty(item, selectedSpecialties);
      const matchLevel =
        item.category !== "school" || matchSchoolLevel(item, selectedSchoolLevels);
      const q = searchQuery.toLowerCase().trim();
      const matchSearch =
        !q ||
        item.ko_name.toLowerCase().includes(q) ||
        item.en_name.toLowerCase().includes(q) ||
        item.city_ko.toLowerCase().includes(q) ||
        item.city.toLowerCase().includes(q) ||
        (item.raw_details && item.raw_details.toLowerCase().includes(q)) ||
        (item.school_metrics && item.school_metrics.cluster.toLowerCase().includes(q));
      return matchCat && matchCity && matchSpec && matchLevel && matchSearch;
    });

    return [...list].sort((a, b) => {
      if (sortBy === "score_desc" || sortBy === "score_asc") {
        const sa = extractNumericScore(a);
        const sb = extractNumericScore(b);
        if (sa === null && sb === null) return b.updated_date.localeCompare(a.updated_date);
        if (sa === null) return 1;
        if (sb === null) return -1;
        return sortBy === "score_desc" ? sb - sa : sa - sb;
      }
      if (sortBy === "recent") return b.updated_date.localeCompare(a.updated_date);
      const nameA = lang === "ko" ? a.ko_name : a.en_name;
      const nameB = lang === "ko" ? b.ko_name : b.en_name;
      return nameA.localeCompare(nameB);
    });
  }, [selectedCategories, selectedCities, selectedSpecialties, selectedSchoolLevels, searchQuery, sortBy, lang, onlyFavorites, onlyScored, favorites]);

  const visibleItems = filteredItems.slice(0, visibleCount);

  const getBadgeStyle = (color) => {
    if (color === "green") return "bg-emerald-50 text-emerald-700 border-emerald-200";
    if (color === "yellow") return "bg-amber-50 text-amber-700 border-amber-200";
    if (color === "blue") return "bg-blue-50 text-blue-700 border-blue-200";
    if (color === "purple") return "bg-purple-50 text-purple-700 border-purple-200";
    return "bg-gray-100 text-gray-700 border-gray-200";
  };

  const getCategoryLabel = (cat, defaultKo) => {
    if (lang === "ko") return defaultKo;
    if (cat === "restaurant") return "Dining Health";
    if (cat === "school") return "Schools";
    if (cat === "hospital") return "Hospitals";
    return cat;
  };

  const categories = [
    { id: "restaurant", ko: "식당 위생", en: "Dining" },
    { id: "school", ko: "학교·학군", en: "Schools" },
    { id: "hospital", ko: "병원·의료", en: "Hospitals" },
  ];

  const cities = [
    { id: "Duluth", ko: "둘루스", en: "Duluth" },
    { id: "Suwanee", ko: "스와니", en: "Suwanee" },
    { id: "Johns Creek", ko: "존스크릭", en: "Johns Creek" },
    { id: "Buford", ko: "뷰포드", en: "Buford" },
    { id: "Lawrenceville", ko: "로렌스빌", en: "Lawrenceville" },
    { id: "Norcross", ko: "노크로스", en: "Norcross" },
    { id: "Doraville", ko: "도라빌", en: "Doraville" },
    { id: "Chamblee", ko: "챔블리", en: "Chamblee" },
    { id: "Alpharetta", ko: "알파레타", en: "Alpharetta" },
    { id: "Cumming", ko: "커밍", en: "Cumming" },
    { id: "Sugar Hill", ko: "슈가힐", en: "Sugar Hill" },
    { id: "Braselton", ko: "브래즐턴", en: "Braselton" },
    { id: "Dunwoody", ko: "던우디", en: "Dunwoody" },
    { id: "Lilburn", ko: "릴번", en: "Lilburn" },
    { id: "Snellville", ko: "스넬빌", en: "Snellville" },
    { id: "Atlanta", ko: "애틀랜타", en: "Atlanta" },
  ];

  const specialties = [
    { id: "er", ko: "종합병원·응급", en: "Hospitals & ER" },
    { id: "internal", ko: "내과·가정의학", en: "Internal / Family" },
    { id: "peds_obgyn", ko: "소아과·산부인과", en: "Peds & OB/GYN" },
    { id: "dental", ko: "치과", en: "Dental" },
    { id: "oriental", ko: "한의원·통증재활", en: "Acupuncture & Rehab" },
    { id: "eye_ent", ko: "안과·이비인후과", en: "Eye & ENT" },
    { id: "derm_etc", ko: "피부·정신·외과", en: "Derm, Mental & Specialty" },
  ];

  const schoolLevels = [
    { id: "high", ko: "고등학교", en: "High School" },
    { id: "middle", ko: "중학교", en: "Middle School" },
    { id: "elementary", ko: "초등학교", en: "Elementary" },
  ];

  const showMedicalBar = selectedCategories.includes("hospital");
  const showSchoolBar = selectedCategories.includes("school");
  const hasActiveFilters =
    onlyFavorites ||
    selectedCategories.length > 0 ||
    selectedCities.length > 0 ||
    selectedSpecialties.length > 0 ||
    (showSchoolBar && selectedSchoolLevels.length > 0);
    return h(
      "div",
      { className: "min-h-screen bg-[#F9F8F4] text-gray-900 pb-20" },
      openDropdown &&
      h("div", {
        onClick: () => setOpenDropdown(null),
        className: "fixed inset-0 z-20 bg-transparent",
      }),
      copiedToast &&
        h(
          "div",
          {
            className:
              "fixed bottom-20 left-1/2 -translate-x-1/2 bg-gray-900/95 text-white text-xs font-semibold px-4 py-2.5 rounded-full shadow-lg z-50 transition",
          },
          copiedToast
        ),
      h(
        "header",
        { className: "max-w-3xl mx-auto pt-6 px-4" },
        h(
          "div",
          { className: "flex justify-end mb-4" },
          h(
            "div",
            { className: "inline-flex rounded-full bg-white p-1 shadow-sm border border-gray-200" },
            h(
              "button",
              {
                onClick: () => setLang("ko"),
                className: `px-3 py-1 rounded-full text-xs font-semibold transition ${
                  lang === "ko" ? "bg-gray-900 text-white" : "text-gray-600"
                }`,
              },
              "한국어"
            ),
            h(
              "button",
              {
                onClick: () => setLang("en"),
                className: `px-3 py-1 rounded-full text-xs font-semibold transition ${
                  lang === "en" ? "bg-gray-900 text-white" : "text-gray-600"
                }`,
              },
              "English"
            )
          )
        ),
        h(
          "div",
          { className: "text-center mb-4" },
          h("p", { className: "text-xs font-bold tracking-widest text-emerald-700 mb-1" }, "GWINNETT · FULTON · FORSYTH"),
          h(
            "h1",
            { className: "text-2xl sm:text-3xl font-extrabold text-gray-900" },
            lang === "ko" ? "조지아 한인 생활정보" : "Georgia Local Info Guide"
          ),
          h(
            "p",
            { className: "text-sm text-gray-500 mt-1" },
            lang === "ko"
              ? "식당 위생, 학교·학군, 병원·의료를 한 화면에서 찾아보세요."
              : "Search restaurant inspections, schools, and hospitals in one place."
          )
        )
      ),
      h(
        "div",
        {
          ref: filterBarRef,
          className: "sticky top-0 z-30 bg-[#F9F8F4]/95 backdrop-blur-sm border-b border-gray-200/70 py-3 mb-4",
        },
        h(
          "div",
          { className: "max-w-3xl mx-auto px-4" },
          h(
            "div",
            { className: "flex flex-wrap sm:flex-nowrap items-center gap-2" },
            h(
              "div",
              { className: "relative w-full sm:flex-1 min-w-0" },
              h("input", {
                type: "text",
                value: searchQuery,
                onChange: (e) => setSearchQuery(e.target.value),
                placeholder: lang === "ko" ? "상호, 학교, 진료과, 도시 검색..." : "Search name, school, specialty, city...",
                className:
                  "w-full pl-3.5 pr-9 py-2.5 rounded-xl bg-white border border-gray-200 shadow-sm text-sm focus:outline-none focus:ring-2 focus:ring-emerald-600",
              }),
              searchQuery &&
                h(
                  "button",
                  {
                    onClick: () => setSearchQuery(""),
                    "aria-label": "Clear search",
                    className:
                      "absolute right-2.5 top-1/2 -translate-y-1/2 w-5 h-5 rounded-full bg-gray-200 text-gray-600 hover:bg-gray-300 flex items-center justify-center text-xs font-bold",
                  },
                  "×"
                )
            ),
            h(
              "div",
              { className: "flex items-center gap-2 shrink-0" },
              h(
                "div",
                { className: "relative", "data-dropdown-zone": "true" },
                h(
                  "button",
                  {
                    onClick: () => setOpenDropdown(openDropdown === "cat" ? null : "cat"),
                    className: `px-3 py-2.5 rounded-xl border text-xs font-semibold flex items-center gap-1.5 shadow-sm transition ${
                      selectedCategories.length > 0
                        ? "bg-gray-900 text-white border-gray-900"
                        : "bg-white text-gray-700 border-gray-200 hover:bg-gray-50"
                    }`,
                  },
                  lang === "ko" ? "카테고리" : "Topics",
                  selectedCategories.length > 0 &&
                    h("span", { className: "bg-emerald-500 text-white text-[10px] px-1.5 py-0.2 rounded-full" }, selectedCategories.length),
                  h("span", { className: "text-[10px]" }, "▼")
                ),
                openDropdown === "cat" &&
                  h(
                    "div",
                    {
                      className:
                        "absolute left-0 sm:right-0 sm:left-auto mt-1.5 w-44 bg-white rounded-xl shadow-lg border border-gray-200 py-1.5 z-50",
                    },
                    h(
                      "button",
                      {
                        onClick: () => {
                          setSelectedCategories([]);
                          setSelectedSpecialties([]);
                        },
                        className:
                          "w-full px-3.5 py-2 text-left text-xs flex items-center justify-between hover:bg-gray-50 border-b border-gray-100",
                      },
                      h(
                        "span",
                        { className: selectedCategories.length === 0 ? "font-bold text-gray-900" : "text-gray-600" },
                        lang === "ko" ? "전체" : "All Topics"
                      ),
                      h(
                        "span",
                        { className: selectedCategories.length === 0 ? "text-emerald-600 font-bold" : "text-gray-300" },
                        selectedCategories.length === 0 ? "✓" : "○"
                      )
                    ),
                    categories.map((cat) => {
                      const checked = selectedCategories.includes(cat.id);
                      return h(
                        "button",
                        {
                          key: cat.id,
                          onClick: () => toggleCategory(cat.id),
                          className:
                            "w-full px-3.5 py-2 text-left text-xs flex items-center justify-between hover:bg-gray-50",
                        },
                        h("span", { className: checked ? "font-bold text-gray-900" : "text-gray-700" }, lang === "ko" ? cat.ko : cat.en),
                        h("span", { className: checked ? "text-emerald-600 font-bold" : "text-gray-300" }, checked ? "✓" : "○")
                      );
                    })
                  )
              ),
              h(
                "div",
                { className: "relative", "data-dropdown-zone": "true" },
                h(
                  "button",
                  {
                    onClick: () => setOpenDropdown(openDropdown === "city" ? null : "city"),
                    className: `px-3 py-2.5 rounded-xl border text-xs font-semibold flex items-center gap-1.5 shadow-sm transition ${
                      selectedCities.length > 0
                        ? "bg-emerald-700 text-white border-emerald-700"
                        : "bg-white text-gray-700 border-gray-200 hover:bg-gray-50"
                    }`,
                  },
                  lang === "ko" ? "도시·지역" : "Cities",
                  selectedCities.length > 0 &&
                    h("span", { className: "bg-white text-emerald-800 text-[10px] px-1.5 py-0.2 rounded-full font-bold" }, selectedCities.length),
                  h("span", { className: "text-[10px]" }, "▼")
                ),
                openDropdown === "city" &&
                  h(
                    "div",
                    {
                      className:
                        "absolute right-0 mt-1.5 w-44 max-h-64 overflow-y-auto bg-white rounded-xl shadow-lg border border-gray-200 py-1.5 z-50",
                    },
                    h(
                      "button",
                      {
                        onClick: () => setSelectedCities([]),
                        className:
                          "w-full px-3.5 py-2 text-left text-xs flex items-center justify-between hover:bg-gray-50 border-b border-gray-100",
                      },
                      h(
                        "span",
                        { className: selectedCities.length === 0 ? "font-bold text-emerald-800" : "text-gray-600" },
                        lang === "ko" ? "전체 지역" : "All Areas"
                      ),
                      h(
                        "span",
                        { className: selectedCities.length === 0 ? "text-emerald-600 font-bold" : "text-gray-300" },
                        selectedCities.length === 0 ? "✓" : "○"
                      )
                    ),
                    cities.map((city) => {
                      const checked = selectedCities.includes(city.id);
                      return h(
                        "button",
                        {
                          key: city.id,
                          onClick: () => toggleCity(city.id),
                          className:
                            "w-full px-3.5 py-2 text-left text-xs flex items-center justify-between hover:bg-gray-50",
                        },
                        h("span", { className: checked ? "font-bold text-emerald-800" : "text-gray-700" }, lang === "ko" ? city.ko : city.en),
                        h("span", { className: checked ? "text-emerald-600 font-bold" : "text-gray-300" }, checked ? "✓" : "○")
                      );
                    })
                  )
              ),
              showMedicalBar &&
              h(
                "div",
                { className: "relative", "data-dropdown-zone": "true" },
                h(
                  "button",
                  {
                    onClick: () => setOpenDropdown(openDropdown === "spec" ? null : "spec"),
                    className: `px-3 py-2.5 rounded-xl border text-xs font-semibold flex items-center gap-1.5 shadow-sm transition ${
                      selectedSpecialties.length > 0
                        ? "bg-purple-700 text-white border-purple-700"
                        : "bg-purple-50 text-purple-800 border-purple-200 hover:bg-purple-100"
                    }`,
                  },
                  lang === "ko" ? "진료과" : "Specialty",
                  selectedSpecialties.length > 0 &&
                    h("span", { className: "bg-white text-purple-800 text-[10px] px-1.5 py-0.2 rounded-full font-bold" }, selectedSpecialties.length),
                  h("span", { className: "text-[10px]" }, "▼")
                ),
                openDropdown === "spec" &&
                  h(
                    "div",
                    {
                      className:
                        "absolute right-0 mt-1.5 w-48 max-h-64 overflow-y-auto bg-white rounded-xl shadow-lg border border-gray-200 py-1.5 z-50",
                    },
                    h(
                      "button",
                      {
                        onClick: () => setSelectedSpecialties([]),
                        className:
                          "w-full px-3.5 py-2 text-left text-xs flex items-center justify-between hover:bg-gray-50 border-b border-gray-100",
                      },
                      h(
                        "span",
                        { className: selectedSpecialties.length === 0 ? "font-bold text-purple-800" : "text-gray-600" },
                        lang === "ko" ? "전체 진료과" : "All Specialties"
                      ),
                      h(
                        "span",
                        { className: selectedSpecialties.length === 0 ? "text-purple-600 font-bold" : "text-gray-300" },
                        selectedSpecialties.length === 0 ? "✓" : "○"
                      )
                    ),
                    specialties.map((sp) => {
                      const checked = selectedSpecialties.includes(sp.id);
                      return h(
                        "button",
                        {
                          key: sp.id,
                          onClick: () => toggleSpecialty(sp.id),
                          className:
                            "w-full px-3.5 py-2 text-left text-xs flex items-center justify-between hover:bg-gray-50",
                        },
                        h("span", { className: checked ? "font-bold text-purple-800" : "text-gray-700" }, lang === "ko" ? sp.ko : sp.en),
                        h("span", { className: checked ? "text-purple-600 font-bold" : "text-gray-300" }, checked ? "✓" : "○")
                      );
                    })
                  )
              ),
            showSchoolBar &&
              h(
                "div",
                { className: "relative", "data-dropdown-zone": "true" },
                h(
                  "button",
                  {
                    onClick: () => setOpenDropdown(openDropdown === "level" ? null : "level"),
                    className: `px-3 py-2.5 rounded-xl border text-xs font-semibold flex items-center gap-1.5 shadow-sm transition ${
                      selectedSchoolLevels.length > 0
                        ? "bg-blue-700 text-white border-blue-700"
                        : "bg-blue-50 text-blue-800 border-blue-200 hover:bg-blue-100"
                    }`,
                  },
                  lang === "ko" ? "학교급" : "Grade Level",
                  selectedSchoolLevels.length > 0 &&
                    h("span", { className: "bg-white text-blue-800 text-[10px] px-1.5 py-0.2 rounded-full font-bold" }, selectedSchoolLevels.length),
                  h("span", { className: "text-[10px]" }, "▼")
                ),
                openDropdown === "level" &&
                  h(
                    "div",
                    { className: "absolute right-0 mt-1.5 w-44 bg-white rounded-xl shadow-lg border border-gray-200 py-1.5 z-50" },
                    h(
                      "button",
                      {
                        onClick: () => setSelectedSchoolLevels([]),
                        className: "w-full px-3.5 py-2 text-left text-xs flex items-center justify-between hover:bg-gray-50 border-b border-gray-100",
                      },
                      h("span", { className: selectedSchoolLevels.length === 0 ? "font-bold text-blue-800" : "text-gray-600" }, lang === "ko" ? "전체 학교급" : "All Levels"),
                      h("span", { className: selectedSchoolLevels.length === 0 ? "text-blue-600 font-bold" : "text-gray-300" }, selectedSchoolLevels.length === 0 ? "✓" : "○")
                    ),
                    schoolLevels.map((lv) => {
                      const checked = selectedSchoolLevels.includes(lv.id);
                      return h(
                        "button",
                        {
                          key: lv.id,
                          onClick: () => toggleSchoolLevel(lv.id),
                          className: "w-full px-3.5 py-2 text-left text-xs flex items-center justify-between hover:bg-gray-50",
                        },
                        h("span", { className: checked ? "font-bold text-blue-800" : "text-gray-700" }, lang === "ko" ? lv.ko : lv.en),
                        h("span", { className: checked ? "text-blue-600 font-bold" : "text-gray-300" }, checked ? "✓" : "○")
                      );
                    })
                  )
              )
          )
        ),
        hasActiveFilters &&
          h(
            "div",
            { className: "flex flex-wrap items-center gap-1.5 mt-2" },
            onlyFavorites &&
              h(
                "button",
                {
                  onClick: () => setOnlyFavorites(false),
                  className:
                    "inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-amber-500 text-white text-[11px] font-semibold hover:bg-amber-600",
                },
                lang === "ko" ? "★ 찜한 목록만" : "★ Saved only",
                h("span", { className: "text-amber-100 ml-0.5" }, "×")
              ),
            selectedCategories.map((catId) => {
              const found = categories.find((c) => c.id === catId);
              return h(
                "button",
                {
                  key: catId,
                  onClick: () => toggleCategory(catId),
                  className:
                    "inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-gray-900 text-white text-[11px] font-medium hover:bg-gray-700",
                },
                found ? (lang === "ko" ? found.ko : found.en) : catId,
                h("span", { className: "text-gray-400 ml-0.5" }, "×")
              );
            }),
            selectedCities.map((cityId) => {
              const found = cities.find((c) => c.id === cityId);
              return h(
                "button",
                {
                  key: cityId,
                  onClick: () => toggleCity(cityId),
                  className:
                    "inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-emerald-700 text-white text-[11px] font-medium hover:bg-emerald-800",
                },
                found ? (lang === "ko" ? found.ko : found.en) : cityId,
                h("span", { className: "text-emerald-200 ml-0.5" }, "×")
              );
            }),
            selectedSpecialties.map((spId) => {
              const found = specialties.find((s) => s.id === spId);
              return h(
                "button",
                {
                  key: spId,
                  onClick: () => toggleSpecialty(spId),
                  className:
                    "inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-purple-700 text-white text-[11px] font-medium hover:bg-purple-800",
                },
                found ? (lang === "ko" ? found.ko : found.en) : spId,
                h("span", { className: "text-purple-200 ml-0.5" }, "×")
              );
            }),
            showSchoolBar &&
              selectedSchoolLevels.map((lvId) => {
                const found = schoolLevels.find((l) => l.id === lvId);
                return h(
                  "button",
                  {
                    key: lvId,
                    onClick: () => toggleSchoolLevel(lvId),
                    className: "inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-blue-700 text-white text-[11px] font-medium hover:bg-blue-800",
                  },
                  found ? (lang === "ko" ? found.ko : found.en) : lvId,
                  h("span", { className: "text-blue-200 ml-0.5" }, "×")
                );
              }),
            h(
              "button",
              {
                onClick: resetAllFilters,
                className: "text-[11px] text-gray-500 underline ml-1 hover:text-gray-800",
              },
              lang === "ko" ? "전체 해제" : "Clear all"
            )
          )
      )
    ),
    h(
      "main",
      { className: "max-w-3xl mx-auto px-4" },
      h(
        "div",
        { className: "flex items-center justify-between mb-3 gap-2" },
        h(
          "div",
          { className: "flex items-center gap-1.5 min-w-0" },
          h(
            "p",
            { className: "text-xs text-gray-500 whitespace-nowrap" },
            lang === "ko" ? `총 ${filteredItems.length}곳` : `${filteredItems.length}`
          ),
          h(
            "button",
            {
              onClick: () => setOnlyFavorites((prev) => !prev),
              className: `px-2 py-1 rounded-full text-xs font-semibold border transition flex items-center gap-1 whitespace-nowrap ${
                onlyFavorites
                  ? "bg-amber-500 text-white border-amber-500 shadow-sm"
                  : "bg-white text-gray-700 border-gray-200 hover:bg-amber-50"
              }`,
            },
            h("span", { className: onlyFavorites ? "text-white" : "text-amber-500" }, "★"),
            lang === "ko" ? `찜 (${favorites.length})` : `Saved (${favorites.length})`
          ),
          (selectedCategories.length === 0 || selectedCategories.includes("restaurant")) &&
            h(
              "div",
              { className: "relative inline-flex" },
              h(
                "button",
                {
                  onClick: () => setOnlyScored((prev) => !prev),
                  onMouseEnter: triggerScoreTip,
                  onMouseLeave: () => setShowScoreTip(false),
                  className: `px-2 py-1 rounded-full text-xs font-semibold border transition whitespace-nowrap ${
                    onlyScored
                      ? "bg-emerald-700 text-white border-emerald-700 shadow-sm"
                      : "bg-white text-gray-700 border-gray-200 hover:bg-emerald-50"
                  }`,
              },
              lang === "ko"
                ? [
                    h("span", { key: "m", className: "sm:hidden" }, "✅ 점수 공개만"),
                    h("span", { key: "d", className: "hidden sm:inline" }, "✅ 위생점수 공개만"),
                  ]
                : [
                    h("span", { key: "m", className: "sm:hidden" }, "✅ With Score"),
                    h("span", { key: "d", className: "hidden sm:inline" }, "✅ Scored Dining Only"),
                  ]
            ),
            showScoreTip &&
              h(
                "div",
                {
                  className:
                    "absolute left-1/2 -translate-x-1/2 bottom-full mb-1.5 px-2.5 py-1.5 rounded-lg bg-gray-900/95 text-white text-[11px] font-medium whitespace-nowrap shadow-md pointer-events-none z-50",
                },
                lang === "ko"
                  ? "보건국 위생점수가 공개된 식당만 표시합니다"
                  : "Shows only restaurants with published health scores"
              )
            )
        ),
        // 모바일 전용: 정렬 드롭다운 (sm:hidden)
        h(
          "div",
          { className: "relative sm:hidden shrink-0", "data-dropdown-zone": "true" },
          h(
            "button",
            {
              onClick: (e) => {
                e.stopPropagation();
                setOpenDropdown(openDropdown === "sort" ? null : "sort");
              },
              className:
                "px-2.5 py-1 rounded-lg bg-white border border-gray-200 shadow-sm text-xs font-semibold text-gray-800 flex items-center gap-1 whitespace-nowrap",
            },
            lang === "ko" ? "정렬: " : "Sort: ",
            sortBy === "recent"
              ? lang === "ko" ? "최신순" : "Recent"
              : sortBy === "name"
              ? lang === "ko" ? "이름순" : "Name"
              : sortBy === "score_desc"
              ? lang === "ko" ? "점수 높은순" : "Score High"
              : lang === "ko" ? "점수 낮은순" : "Score Low",
            h("span", { className: "text-[9px] text-gray-500" }, "▼")
          ),
          openDropdown === "sort" &&
            h(
              "div",
              {
                onClick: (e) => e.stopPropagation(),
                className:
                  "absolute right-0 mt-1.5 w-36 bg-white rounded-xl shadow-lg border border-gray-200 py-1 z-50",
              },
              [
                { id: "recent", ko: "최신순", en: "Recent" },
                { id: "name", ko: "이름순", en: "Name" },
                ...(selectedCategories.length === 0 || selectedCategories.includes("restaurant")
                  ? [
                      { id: "score_desc", ko: "점수 높은순 ↓", en: "Score High ↓" },
                      { id: "score_asc", ko: "점수 낮은순 ↑", en: "Score Low ↑" },
                    ]
                  : []),
                ].map((opt) =>
                  h(
                    "button",
                    {
                      key: opt.id,
                      onMouseDown: (e) => {
                        e.preventDefault();
                        e.stopPropagation();
                        setSortBy(opt.id);
                        setOpenDropdown(null);
                      },
                      className:
                        "w-full px-3 py-2 text-left text-xs flex items-center justify-between hover:bg-gray-50",
                    },
                    h(
                      "span",
                      { className: sortBy === opt.id ? "font-bold text-gray-900" : "text-gray-700" },
                      lang === "ko" ? opt.ko : opt.en
                    ),
                    sortBy === opt.id && h("span", { className: "text-emerald-600 font-bold" }, "✓")
                  )
                )  
            )
        ),
        // PC/태블릿 전용: 기존 가로 정렬 버튼 (hidden sm:flex)
        h(
          "div",
          { className: "hidden sm:flex items-center gap-1 text-xs shrink-0" },
          h(
            "button",
            {
              onClick: () => setSortBy("recent"),
              className: `px-2 py-1 rounded-lg transition ${
                sortBy === "recent" ? "bg-gray-200 font-bold text-gray-900" : "text-gray-500"
              }`,
            },
            lang === "ko" ? "최신순" : "Recent"
          ),
          h(
            "button",
            {
              onClick: () => setSortBy("name"),
              className: `px-2 py-1 rounded-lg transition ${
                sortBy === "name" ? "bg-gray-200 font-bold text-gray-900" : "text-gray-500"
              }`,
            },
            lang === "ko" ? "이름순" : "Name"
          ),
          (selectedCategories.length === 0 || selectedCategories.includes("restaurant")) &&
            h(
              "button",
              {
                onClick: () => setSortBy(sortBy === "score_desc" ? "score_asc" : "score_desc"),
                className: `px-2 py-1 rounded-lg transition ${
                  sortBy === "score_desc" || sortBy === "score_asc"
                    ? "bg-emerald-100 font-bold text-emerald-900"
                    : "text-gray-500 hover:text-gray-800"
                }`,
              },
              sortBy === "score_asc"
                ? lang === "ko" ? "점수 낮은순 ↑" : "Score Low ↑"
                : lang === "ko" ? "점수 높은순 ↓" : "Score High ↓"
            )
        )
      ),
      filteredItems.length === 0
        ? h(
            "div",
            { className: "bg-white rounded-2xl border border-gray-200 p-10 text-center space-y-3" },
            h(
              "p",
              { className: "text-sm font-semibold text-gray-700" },
              onlyFavorites && favorites.length === 0
                ? lang === "ko"
                  ? "아직 찜한 장소가 없습니다. 카드 오른쪽의 별표(☆)를 눌러 저장해 보세요."
                  : "No saved places yet. Tap the star (☆) on any card to save it."
                : lang === "ko"
                ? "선택하신 조건에 맞는 결과가 없습니다."
                : "No matching results found."
            ),
            h(
              "button",
              {
                onClick: resetAllFilters,
                className:
                  "px-4 py-2 rounded-xl bg-gray-900 text-white text-xs font-semibold hover:bg-gray-800 transition",
              },
              lang === "ko" ? "전체 조건 초기화" : "Reset filters"
            )
          )
        : h(
            "div",
            { className: "space-y-3" },
            visibleItems.map((item, idx) => {
              const metrics = lang === "ko" ? item.school_metrics : item.school_metrics_en;
              const dMetrics = lang === "ko" ? item.dining_metrics : item.dining_metrics_en;
              const hMetrics = lang === "ko" ? item.hospital_metrics : item.hospital_metrics_en;
              const summary = lang === "ko" ? item.ai_summary : item.ai_summary_en;
              const badgeText = lang === "ko" ? item.score_or_grade : item.score_or_grade_en;
              const isFav = favorites.includes(item.id);
              return h(
                "div",
                {
                  key: `${item.id}-${idx}`,
                  onClick: () => setSelectedItem(item),
                  className:
                    "bg-white rounded-2xl p-4 sm:p-5 border border-gray-200/80 shadow-sm hover:shadow-md transition cursor-pointer flex justify-between items-start gap-3",
                },
                h(
                  "div",
                  { className: "space-y-1 min-w-0" },
                  h(
                    "div",
                    { className: "flex items-center gap-1.5 text-xs text-gray-500" },
                    h("span", { className: "font-medium text-emerald-700" }, getCategoryLabel(item.category, item.category_label)),
                    h("span", null, "·"),
                    h("span", null, lang === "ko" ? item.city_ko : item.city),
                    h("span", null, "·"),
                    h("span", null, item.county)
                  ),
                  h("h2", { className: "text-lg font-bold text-gray-900" }, lang === "ko" ? item.ko_name : item.en_name),
                  h("p", { className: "text-xs text-gray-400" }, lang === "ko" ? item.en_name : item.ko_name),
                  metrics &&
                    h(
                      "p",
                      { className: "text-xs font-medium text-blue-700 bg-blue-50/70 inline-block px-2 py-0.5 rounded-md mt-1" },
                      `🏫 ${metrics.cluster}`
                    ),
                  dMetrics &&
                    h(
                      "p",
                      { className: "text-xs font-medium text-emerald-800 bg-emerald-50/80 inline-block px-2 py-0.5 rounded-md mt-1" },
                      `📋 ${dMetrics.history}`
                    ),
                  hMetrics &&
                    h(
                      "p",
                      { className: "text-xs font-medium text-purple-800 bg-purple-50/80 inline-block px-2 py-0.5 rounded-md mt-1" },
                      `🚨 ${hMetrics.emergency}`
                    ),
                  h(
                    "p",
                    { className: "text-sm text-gray-700 pt-1 line-clamp-2" },
                    summary.one_line
                  ),
                  h(
                    "p",
                    { className: "text-[11px] text-gray-400 pt-1" },
                    lang === "ko"
                      ? `업데이트 ${item.updated_date} · 눌러서 자세히 보기`
                      : `Updated ${item.updated_date} · Click for details`
                  )
                ),
                h(
                  "div",
                  { className: "flex flex-col items-end gap-2 shrink-0" },
                  h(
                    "span",
                    { className: `px-3 py-1 rounded-full text-xs font-bold border ${getBadgeStyle(item.status_color)}` },
                    badgeText
                  ),
                  h(
                    "button",
                    {
                      onClick: (e) => toggleFavorite(e, item.id),
                      "aria-label": "Toggle favorite",
                      className: `w-8 h-8 rounded-full border flex items-center justify-center text-base transition ${
                        isFav
                          ? "bg-amber-50 border-amber-300 text-amber-500"
                          : "bg-gray-50 border-gray-200 text-gray-300 hover:text-amber-400"
                      }`,
                    },
                    isFav ? "★" : "☆"
                  )
                )
              );
            })
          ),
      visibleCount < filteredItems.length &&
        h(
          "div",
          { className: "mt-6 text-center" },
          h(
            "button",
            {
              onClick: () => setVisibleCount((prev) => prev + 10),
              className:
                "w-full sm:w-auto px-8 py-3 rounded-2xl bg-white border border-gray-300 shadow-sm text-sm font-bold text-gray-800 hover:bg-gray-50 transition",
            },
            lang === "ko"
              ? `더 보기 (${visibleItems.length} / ${filteredItems.length})`
              : `Load More (${visibleItems.length} / ${filteredItems.length})`
          )
        ),
        h(
          "div",
          { className: "mt-10 pt-6 border-t border-gray-200/80 text-center space-y-2" },
          h(
            "p",
            { className: "text-xs text-gray-500" },
            lang === "ko"
              ? "찾으시는 한인 식당이나 병원이 없나요? 정보를 알려주시면 검토 후 반영합니다."
              : "Missing a local Korean restaurant or clinic? Let us know!"
          ),
          h(
            "button",
            {
              onClick: () => openReportModal(null),
              className:
                "inline-flex items-center gap-1.5 px-4 py-2 rounded-full bg-white border border-gray-300 shadow-sm text-xs font-semibold text-gray-700 hover:bg-emerald-50 hover:border-emerald-300 hover:text-emerald-800 transition",
            },
            lang === "ko" ? "✍️ 신규 업소·정보 제보하기" : "✍️ Submit New Place / Feedback"
          )
        )        
    ),
    showTopBtn &&
      h(
        "button",
        {
          onClick: () => window.scrollTo({ top: 0, behavior: "smooth" }),
          className:
            "fixed bottom-6 right-6 w-11 h-11 rounded-full bg-gray-900 text-white shadow-lg flex items-center justify-center text-base font-bold hover:bg-gray-800 transition z-40",
          title: "Top",
        },
        "↑"
      ),
    selectedItem &&
      (() => {
        const m = lang === "ko" ? selectedItem.school_metrics : selectedItem.school_metrics_en;
        const dm = lang === "ko" ? selectedItem.dining_metrics : selectedItem.dining_metrics_en;
        const hm = lang === "ko" ? selectedItem.hospital_metrics : selectedItem.hospital_metrics_en;
        const s = lang === "ko" ? selectedItem.ai_summary : selectedItem.ai_summary_en;
        const bText = lang === "ko" ? selectedItem.score_or_grade : selectedItem.score_or_grade_en;
        const isModalFav = favorites.includes(selectedItem.id);
        return h(
          "div",
          {
            onClick: () => setSelectedItem(null),
            className: "fixed inset-0 bg-black/40 flex items-center justify-center p-4 z-50",
          },
          h(
            "div",
            {
              onClick: (e) => e.stopPropagation(),
              className: "bg-white rounded-2xl max-w-lg w-full p-6 shadow-xl space-y-4 max-h-[88vh] overflow-y-auto",
            },
            h(
              "div",
              { className: "flex justify-between items-start gap-2" },
              h(
                "div",
                null,
                h(
                  "span",
                  { className: "text-xs font-semibold text-emerald-700" },
                  `${getCategoryLabel(selectedItem.category, selectedItem.category_label)} · ${
                    lang === "ko" ? selectedItem.city_ko : selectedItem.city
                  } (${selectedItem.county})`
                ),
                h("h3", { className: "text-xl font-bold text-gray-900 mt-0.5" }, lang === "ko" ? selectedItem.ko_name : selectedItem.en_name),
                h("p", { className: "text-xs text-gray-500 mt-0.5" }, selectedItem.address)
              ),
              h(
                "div",
                { className: "flex items-center gap-1.5 shrink-0" },
                h(
                  "span",
                  { className: `px-3 py-1 rounded-full text-xs font-bold border ${getBadgeStyle(selectedItem.status_color)}` },
                  bText
                ),
                h(
                  "button",
                  {
                    onClick: (e) => toggleFavorite(e, selectedItem.id),
                    className: `w-8 h-8 rounded-full border flex items-center justify-center text-base transition ${
                      isModalFav
                        ? "bg-amber-50 border-amber-300 text-amber-500"
                        : "bg-gray-50 border-gray-200 text-gray-400 hover:text-amber-500"
                    }`,
                  },
                  isModalFav ? "★" : "☆"
                )
              )
            ),
            m &&
              h(
                "div",
                { className: "grid grid-cols-1 sm:grid-cols-2 gap-2.5 bg-blue-50/60 border border-blue-100 rounded-xl p-3.5 text-xs" },
                h(
                  "div",
                  { className: "bg-white p-2.5 rounded-lg border border-blue-100/80" },
                  h("p", { className: "text-gray-400 font-medium mb-0.5" }, lang === "ko" ? "🏫 초·중·고 클러스터" : "🏫 School Cluster"),
                  h("p", { className: "font-bold text-gray-800" }, m.cluster)
                ),
                h(
                  "div",
                  { className: "bg-white p-2.5 rounded-lg border border-blue-100/80" },
                  h("p", { className: "text-gray-400 font-medium mb-0.5" }, lang === "ko" ? "📊 주정부 학업 성취도" : "📊 Academic Proficiency"),
                  h("p", { className: "font-bold text-blue-800" }, m.academics)
                ),
                h(
                  "div",
                  { className: "bg-white p-2.5 rounded-lg border border-blue-100/80" },
                  h("p", { className: "text-gray-400 font-medium mb-0.5" }, lang === "ko" ? "🎓 대입·특화 지표" : "🎓 College & Programs"),
                  h("p", { className: "font-bold text-gray-800" }, m.college_prep)
                ),
                h(
                  "div",
                  { className: "bg-white p-2.5 rounded-lg border border-blue-100/80" },
                  h("p", { className: "text-gray-400 font-medium mb-0.5" }, lang === "ko" ? "🌏 재학생 구성" : "🌏 Student Demographics"),
                  h("p", { className: "font-bold text-gray-800" }, m.demographics)
                )
              ),
            dm &&
              h(
                "div",
                { className: "grid grid-cols-1 sm:grid-cols-2 gap-2.5 bg-emerald-50/60 border border-emerald-100 rounded-xl p-3.5 text-xs" },
                h(
                  "div",
                  { className: "bg-white p-2.5 rounded-lg border border-emerald-100/80" },
                  h("p", { className: "text-gray-400 font-medium mb-0.5" }, lang === "ko" ? "📋 검사 유형 · 추이" : "📋 Type & Score History"),
                  h("p", { className: "font-bold text-gray-800" }, dm.history)
                ),
                h(
                  "div",
                  { className: "bg-white p-2.5 rounded-lg border border-emerald-100/80" },
                  h("p", { className: "text-gray-400 font-medium mb-0.5" }, lang === "ko" ? "⚠️ 주요 감점 내역" : "⚠️ Key Deduction"),
                  h("p", { className: "font-bold text-amber-800" }, dm.deduction)
                ),
                h(
                  "div",
                  { className: "bg-white p-2.5 rounded-lg border border-emerald-100/80" },
                  h("p", { className: "text-gray-400 font-medium mb-0.5" }, lang === "ko" ? "✅ 현장 시정 여부" : "✅ Corrected On-Site"),
                  h("p", { className: "font-bold text-emerald-700" }, dm.cos)
                ),
                h(
                  "div",
                  { className: "bg-white p-2.5 rounded-lg border border-emerald-100/80" },
                  h("p", { className: "text-gray-400 font-medium mb-0.5" }, lang === "ko" ? "🔁 반복 위반 여부" : "🔁 Repeat Violation"),
                  h("p", { className: "font-bold text-gray-800" }, dm.repeat)
                )
              ),
              hm &&
              h(
                "div",
                { className: "grid grid-cols-1 sm:grid-cols-2 gap-2.5 bg-purple-50/60 border border-purple-100 rounded-xl p-3.5 text-xs" },
                h(
                  "div",
                  { className: "bg-white p-2.5 rounded-lg border border-purple-100/80" },
                  h("p", { className: "text-gray-400 font-medium mb-0.5" }, lang === "ko" ? "🚨 응급 · 외상 등급" : "🚨 ER & Trauma Level"),
                  h("p", { className: "font-bold text-purple-900" }, hm.emergency)
                ),
                h(
                  "div",
                  { className: "bg-white p-2.5 rounded-lg border border-purple-100/80" },
                  h("p", { className: "text-gray-400 font-medium mb-0.5" }, lang === "ko" ? "🏥 주요 특화 진료" : "🏥 Specialized Centers"),
                  h("p", { className: "font-bold text-gray-800" }, hm.specialties)
                ),
                h(
                  "div",
                  { className: "bg-white p-2.5 rounded-lg border border-purple-100/80" },
                  h("p", { className: "text-gray-400 font-medium mb-0.5" }, lang === "ko" ? "🗣️ 한국어 지원" : "🗣️ Korean Support"),
                  h("p", { className: "font-bold text-emerald-700" }, hm.korean_support)
                ),
                h(
                  "div",
                  { className: "bg-white p-2.5 rounded-lg border border-purple-100/80" },
                  h("p", { className: "text-gray-400 font-medium mb-0.5" }, lang === "ko" ? "⭐ 연방 평가 · 보험" : "⭐ Rating & Insurance"),
                  h("p", { className: "font-bold text-gray-800" }, hm.rating_insurance)
                )
              ),
            h(
              "div",
              { className: "bg-gray-50 rounded-xl p-4 space-y-2 text-sm text-gray-800 whitespace-pre-line" },
              h(
                "div",
                { className: "flex items-center justify-between gap-2" },
                h("p", { className: "font-bold text-gray-900" }, lang === "ko" ? "상세 리포트" : "Detailed Report"),
                h(
                  "button",
                  {
                    onClick: () => openReportModal(selectedItem),
                    className:
                      "text-[11px] font-semibold text-gray-500 hover:text-emerald-700 underline underline-offset-2 transition",
                  },
                  lang === "ko" ? "✏️ 정보 수정·제보" : "✏️ Suggest Edit"
                )
              ),
              h("p", { className: "leading-relaxed" }, s.detailed_report),
              s.tip &&
                h(
                  "p",
                  { className: "pt-2 text-xs text-emerald-900 bg-emerald-50/90 p-3 rounded-lg leading-relaxed" },
                  lang === "ko" ? `💡 지역·정착 팁: ${s.tip}` : `💡 Local Tip: ${s.tip}`
                )
            ),
            h(
              "div",
              { className: "flex items-center justify-between gap-1.5 pt-1" },
              h(
                "div",
                { className: "flex items-center gap-1.5 min-w-0" },
                h(
                  "a",
                  {
                    href: ["https://www" + ".google.com", "maps", "search", "?api=1&query=" + encodeURIComponent(selectedItem.address)].join("/"),
                    target: "_blank",
                    rel: "noopener noreferrer",
                    className: "px-2.5 py-2 rounded-xl bg-emerald-700 text-white text-xs font-semibold hover:bg-emerald-800 whitespace-nowrap",
                  },
                  lang === "ko" ? "📍 구글 맵" : "📍 Maps"
                ),
                h(
                  "button",
                  {
                    onClick: () => handleCopyAddress(selectedItem.address),
                    className: "hidden sm:inline-flex items-center px-2.5 py-2 rounded-xl bg-gray-100 text-gray-800 border border-gray-300 text-xs font-semibold hover:bg-gray-200 whitespace-nowrap",
                  },
                  lang === "ko" ? "📋 주소 복사" : "📋 Address"
                ),
                h(
                  "button",
                  {
                    onClick: () => handleShareItem(selectedItem),
                    className: "px-2.5 py-2 rounded-xl bg-gray-100 text-gray-800 border border-gray-300 text-xs font-semibold hover:bg-gray-200 whitespace-nowrap",
                  },
                  lang === "ko" ? "🔗 공유" : "🔗 Share"
                ),
                selectedItem.category === "restaurant" &&
                  (() => {
                    const hasScore = /\d{2,3}/.test(String(selectedItem.score_or_grade || ""));
                    return h(
                      "a",
                      {
                        href:
                          selectedItem.county === "Gwinnett"
                            ? ["https://inspections" + ".myhealthdepartment.com", "gwinnett"].join("/")
                            : ["https://dph" + ".georgia.gov", "environmental-health", "environmental-health-inspections"].join("/"),
                        target: "_blank",
                        rel: "noopener noreferrer",
                        className: `${
                          hasScore ? "hidden sm:inline-flex" : "inline-flex"
                        } items-center px-2.5 py-2 rounded-xl bg-gray-100 text-gray-800 border border-gray-300 text-xs font-semibold hover:bg-gray-200 whitespace-nowrap`,
                      },
                      lang === "ko" ? "🏛️ 보건국 조회" : "🏛️ Health Report"
                    );
                  })()
              ),
              h(
                "button",
                {
                  onClick: () => setSelectedItem(null),
                  "aria-label": "Close modal",
                  className: "shrink-0 px-2.5 sm:px-3.5 py-2 rounded-xl bg-gray-900 text-white text-xs font-semibold hover:bg-gray-800 whitespace-nowrap",
                },
                h("span", { className: "sm:hidden" }, "✕"),
                h("span", { className: "hidden sm:inline" }, lang === "ko" ? "닫기" : "Close")
              )
            )            
          )
        );
      })(),
      reportModalOpen &&
      h(
        "div",
        {
          onClick: () => !reportSubmitting && setReportModalOpen(false),
          className: "fixed inset-0 bg-black/50 flex items-center justify-center p-4 z-[60]",
        },
        h(
          "div",
          {
            onClick: (e) => e.stopPropagation(),
            className: "bg-white rounded-2xl max-w-md w-full p-6 shadow-2xl space-y-4",
          },
          h(
            "div",
            { className: "flex items-start justify-between gap-2" },
            h(
              "div",
              null,
              h(
                "p",
                { className: "text-[11px] font-bold tracking-wider text-emerald-700 uppercase" },
                lang === "ko" ? "COMMUNITY FEEDBACK" : "COMMUNITY FEEDBACK"
              ),
              h(
                "h3",
                { className: "text-lg font-extrabold text-gray-900 mt-0.5" },
                lang === "ko" ? "정보 수정 · 신규 업소 제보" : "Suggest Edit or New Place"
              )
            ),
            h(
              "button",
              {
                onClick: () => !reportSubmitting && setReportModalOpen(false),
                "aria-label": "Close report modal",
                className:
                  "w-8 h-8 rounded-full bg-gray-100 hover:bg-gray-200 text-gray-600 flex items-center justify-center text-sm font-bold",
              },
              "✕"
            )
          ),
          h(
            "form",
            { onSubmit: handleReportSubmit, className: "space-y-3.5" },
            h(
              "div",
              null,
              h(
                "label",
                { className: "block text-xs font-bold text-gray-700 mb-1.5" },
                lang === "ko" ? "제보 유형" : "Report Type"
              ),
              h(
                "div",
                { className: "grid grid-cols-2 gap-1.5" },
                [
                  { id: "new", ko: "🆕 신규 업소 등록", en: "🆕 New Place" },
                  { id: "update", ko: "✏️ 정보·주소 수정", en: "✏️ Update Info" },
                  { id: "score", ko: "🏅 위생점수 제보", en: "🏅 Health Score" },
                  { id: "closed", ko: "🚫 폐업·영업종료", en: "🚫 Closed" },
                ].map((t) =>
                  h(
                    "button",
                    {
                      type: "button",
                      key: t.id,
                      onClick: () => setReportType(t.id),
                      className: `px-2.5 py-2 rounded-xl border text-xs font-semibold text-left transition ${
                        reportType === t.id
                          ? "bg-emerald-700 text-white border-emerald-700 shadow-sm"
                          : "bg-gray-50 text-gray-700 border-gray-200 hover:bg-gray-100"
                      }`,
                    },
                    lang === "ko" ? t.ko : t.en
                  )
                )
              )
            ),
            h(
              "div",
              null,
              h(
                "label",
                { className: "block text-xs font-bold text-gray-700 mb-1" },
                lang === "ko" ? "업소 · 병원 · 학교명 *" : "Place / School Name *"
              ),
              h("input", {
                type: "text",
                required: true,
                value: reportTargetName,
                onChange: (e) => setReportTargetName(e.target.value),
                placeholder: lang === "ko" ? "예: 둘루스 ○○순두부" : "e.g., Duluth Korean Restaurant",
                className:
                  "w-full px-3 py-2 rounded-xl bg-gray-50 border border-gray-200 text-sm focus:bg-white focus:outline-none focus:ring-2 focus:ring-emerald-600",
              })
            ),
            h(
              "div",
              null,
              h(
                "label",
                { className: "block text-xs font-bold text-gray-700 mb-1" },
                lang === "ko" ? "도시 또는 주소 (선택)" : "City or Address (Optional)"
              ),
              h("input", {
                type: "text",
                value: reportCity,
                onChange: (e) => setReportCity(e.target.value),
                placeholder: lang === "ko" ? "예: 스와니 / 1234 Peachtree Industrial Blvd" : "e.g., Suwanee / Street Address",
                className:
                  "w-full px-3 py-2 rounded-xl bg-gray-50 border border-gray-200 text-sm focus:bg-white focus:outline-none focus:ring-2 focus:ring-emerald-600",
              })
            ),
            h(
              "div",
              null,
              h(
                "label",
                { className: "block text-xs font-bold text-gray-700 mb-1" },
                lang === "ko" ? "상세 제보 내용 *" : "Details *"
              ),
              h("textarea", {
                rows: 3,
                required: true,
                value: reportDetails,
                onChange: (e) => setReportDetails(e.target.value),
                placeholder:
                  lang === "ko"
                    ? "변경된 주소, 전화번호, 최신 위생점수 또는 신규 오픈 정보를 자유롭게 적어주세요."
                    : "Share updated address, phone number, latest inspection score, or new opening info.",
                className:
                  "w-full px-3 py-2 rounded-xl bg-gray-50 border border-gray-200 text-sm focus:bg-white focus:outline-none focus:ring-2 focus:ring-emerald-600 resize-none",
              })
            ),
            h(
              "div",
              { className: "flex items-center justify-end gap-2 pt-1" },
              h(
                "button",
                {
                  type: "button",
                  disabled: reportSubmitting,
                  onClick: () => setReportModalOpen(false),
                  className:
                    "px-4 py-2 rounded-xl bg-gray-100 text-gray-700 text-xs font-semibold hover:bg-gray-200 transition",
                },
                lang === "ko" ? "취소" : "Cancel"
              ),
              h(
                "button",
                {
                  type: "submit",
                  disabled: reportSubmitting,
                  className:
                    "px-5 py-2 rounded-xl bg-emerald-700 text-white text-xs font-bold hover:bg-emerald-800 disabled:opacity-50 transition shadow-sm",
                },
                reportSubmitting
                  ? lang === "ko" ? "전송 중..." : "Sending..."
                  : lang === "ko" ? "제보 보내기" : "Submit Report"
              )
            )
          )
        )
      )
  );
}
