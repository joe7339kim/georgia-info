export const CATEGORIES = [
    { id: "restaurant", ko: "식당 위생", en: "Dining" },
    { id: "school", ko: "학교·학군", en: "Schools" },
    { id: "hospital", ko: "병원·의료", en: "Hospitals" },
  ];
  
  export const CITIES = [
    { id: "Duluth", ko: "둘루스", en: "Duluth" },
    { id: "Suwanee", ko: "스와니", en: "Suwanee" },
    { id: "Johns Creek", ko: "존스크릭", en: "Johns Creek" },
    { id: "Buford", ko: "뷰포드", en: "Buford" },
    { id: "Lawrenceville", ko: "로렌스빌", en: "Lawrenceville" },
    { id: "Norcross", ko: "노크로스", en: "Norcross" },
    { id: "Peachtree Corners", ko: "피치트리코너스", en: "Peachtree Corners" },
    { id: "Doraville", ko: "도라빌", en: "Doraville" },
    { id: "Chamblee", ko: "챔블리", en: "Chamblee" },
    { id: "Alpharetta", ko: "알파레타", en: "Alpharetta" },
    { id: "Cumming", ko: "커밍", en: "Cumming" },
    { id: "Sugar Hill", ko: "슈가힐", en: "Sugar Hill" },
    { id: "Braselton", ko: "브래즐턴", en: "Braselton" },
    { id: "Dacula", ko: "다큘라", en: "Dacula" },
    { id: "Dunwoody", ko: "던우디", en: "Dunwoody" },
    { id: "Lilburn", ko: "릴번", en: "Lilburn" },
    { id: "Snellville", ko: "스넬빌", en: "Snellville" },
    { id: "Atlanta", ko: "애틀랜타", en: "Atlanta" },
    { id: "OTHER_OUTSIDE", ko: "기타 외곽 지역", en: "Other Areas" },
  ];
  
  export const POPULAR_CITIES = CITIES.slice(0, 8);
  
  export const SPECIALTIES = [
    { id: "er", ko: "종합병원·응급", en: "Hospitals & ER" },
    { id: "internal", ko: "내과·가정의학", en: "Internal / Family" },
    { id: "peds_obgyn", ko: "소아과·산부인과", en: "Peds & OB/GYN" },
    { id: "dental", ko: "치과", en: "Dental" },
    { id: "oriental", ko: "한의원·통증재활", en: "Acupuncture & Rehab" },
    { id: "eye_ent", ko: "안과·이비인후과", en: "Eye & ENT" },
    { id: "derm_etc", ko: "피부·정신·외과", en: "Derm, Mental & Specialty" },
  ];
  
  export const SCHOOL_LEVELS = [
    { id: "high", ko: "고등학교", en: "High School" },
    { id: "middle", ko: "중학교", en: "Middle School" },
    { id: "elementary", ko: "초등학교", en: "Elementary" },
  ];
  
  export function getBadgeStyle(color?: string) {
    if (color === "green") return "bg-emerald-50 text-emerald-700 border-emerald-200";
    if (color === "yellow") return "bg-amber-50 text-amber-800 border-amber-200";
    if (color === "red") return "bg-rose-50 text-rose-700 border-rose-200";
    if (color === "blue") return "bg-indigo-50 text-indigo-700 border-indigo-200";
    if (color === "purple") return "bg-purple-50 text-purple-700 border-purple-200";
    return "bg-slate-100 text-slate-700 border-slate-200";
  }

  export function isGdaItem(item: any): boolean {
    return (
      String(item?.regulator || "").toUpperCase() === "GDA" ||
      /GDA/i.test(String(item?.score_or_grade || "")) ||
      String(item?.status_color || "") === "blue"
    );
  }
    
  export function getCategoryLabel(cat: string, defaultKo: string, lang: string) {
    if (lang === "ko") return defaultKo;
    if (cat === "restaurant") return "Dining Health";
    if (cat === "school") return "Schools";
    if (cat === "hospital") return "Hospitals";
    return cat;
  }
  
  export function extractNumericScore(item: any): number | null {
    const match = String(item.score_or_grade || "").match(/(\d{2,3})/);
    return match ? parseInt(match[1], 10) : null;
  }
  
  export function parseDateTimestamp(dateStr?: string): number {
    if (!dateStr) return 0;
    const s = String(dateStr).trim();
    const mmddyyyy = s.match(/^(\d{1,2})-(\d{1,2})-(\d{4})$/);
    if (mmddyyyy) {
      return new Date(Number(mmddyyyy[3]), Number(mmddyyyy[1]) - 1, Number(mmddyyyy[2])).getTime();
    }
    const parsed = Date.parse(s);
    return Number.isNaN(parsed) ? 0 : parsed;
  }
  
  export function matchSchoolLevel(item: any, levelIds: string[]) {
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
  }
  
  export function matchMedicalSpecialty(item: any, specIds: string[]) {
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
  }
  
  export function buildShareText(item: any, lang: string): string {
    const isKo = lang === "ko";
    const siteUrl = item?.id
      ? `https://georgia-info.vercel.app{item.id}`
      : "https://georgia-info.vercel.app";    
    const mapQuery = encodeURIComponent(
      `${item.en_name || item.ko_name} ${item.address || `${item.city || ""} GA`}`.trim()
    );
    const mapUrl = [
      "https://www" + ".google.com",
      "maps",
      "search",
      "?api=1&query=" + mapQuery,
    ].join("/");
  
    const catEmoji = item.category === "restaurant" ? "🍽️" : item.category === "school" ? "🏫" : "🏥";
    const catName = getCategoryLabel(item.category, item.category_label, lang);
    const cityName = isKo ? item.city_ko : item.city;
    const title = isKo ? `${item.ko_name} (${item.en_name})` : `${item.en_name} (${item.ko_name})`;
    const badgeText = isKo ? item.score_or_grade : item.score_or_grade_en;
    const summary = isKo ? item.ai_summary : item.ai_summary_en;
  
    const lines = [
      isKo ? `${catEmoji} [조지아 한인 생활정보] ${catName}` : `${catEmoji} [Georgia Local Info] ${catName}`,
      `━━━━━━━━━━━━━━━━━━`,
      `📌 ${title}`,
      isKo ? `🏅 등급/지표: ${badgeText}` : `🏅 Rating/Score: ${badgeText}`,
      isKo ? `📍 지역/주소: ${cityName} (${item.county}) · ${item.address}` : `📍 Location: ${cityName} (${item.county}) · ${item.address}`,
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
      lines.push(isKo ? `📝 상세 리포트` : `📝 Detailed Report`, summary.detailed_report, ``);
      if (summary.tip) {
        lines.push(isKo ? `💡 지역·정착 팁: ${summary.tip}` : `💡 Local Tip: ${summary.tip}`, ``);
      }
    }
  
    lines.push(
      `━━━━━━━━━━━━━━━━━━`,
      isKo ? `🗺️ 구글 지도: ${mapUrl}` : `🗺️ Google Maps: ${mapUrl}`,
      isKo ? `🔎 더 많은 정보: ${siteUrl}` : `🔎 More Info: ${siteUrl}`
    );
  
    return lines.join("\n");
  }
  