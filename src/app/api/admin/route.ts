import { NextResponse } from "next/server";

const OWNER = "joe7339kim";
const REPO = "georgia-info";
const BRANCH = "main";

const CITY_KO_MAP: Record<string, [string, string]> = {
  Duluth: ["둘루스", "Gwinnett"],
  Suwanee: ["스와니", "Gwinnett"],
  "Johns Creek": ["존스크릭", "Fulton"],
  Buford: ["뷰포드", "Gwinnett"],
  Lawrenceville: ["로렌스빌", "Gwinnett"],
  Norcross: ["노크로스", "Gwinnett"],
  Doraville: ["도라빌", "DeKalb"],
  Chamblee: ["챔블리", "DeKalb"],
  Alpharetta: ["알파레타", "Fulton"],
  Cumming: ["커밍", "Forsyth"],
  "Sugar Hill": ["슈가힐", "Gwinnett"],
  Braselton: ["브래즐턴", "Gwinnett"],
  Dunwoody: ["던우디", "DeKalb"],
  Lilburn: ["릴번", "Gwinnett"],
  Snellville: ["스넬빌", "Gwinnett"],
  Atlanta: ["애틀랜타", "Fulton"],
};

function escapeCsvCell(val: string) {
  const s = String(val ?? "");
  if (s.includes(",") || s.includes('"') || s.includes("\n")) {
    return `"${s.replace(/"/g, '""')}"`;
  }
  return s;
}

function parseCsvLine(line: string): string[] {
  const result: string[] = [];
  let cur = "";
  let inQuotes = false;
  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (inQuotes) {
      if (ch === '"' && line[i + 1] === '"') {
        cur += '"';
        i++;
      } else if (ch === '"') {
        inQuotes = false;
      } else {
        cur += ch;
      }
    } else {
      if (ch === '"') {
        inQuotes = true;
      } else if (ch === ",") {
        result.push(cur);
        cur = "";
      } else {
        cur += ch;
      }
    }
  }
  result.push(cur);
  return result;
}

async function getGithubFile(path: string, token: string) {
  const metaUrl = ["https://api" + ".github.com", "repos", OWNER, REPO, "contents", `${path}?ref=${BRANCH}`].join("/");
  const metaRes = await fetch(metaUrl, {
    headers: {
      Authorization: `Bearer ${token}`,
      Accept: "application/vnd.github.v3+json",
    },
    cache: "no-store",
  });
  if (!metaRes.ok) throw new Error(`GitHub 파일 메타 조회 실패 (${path}): ${metaRes.status}`);
  const metaData = await metaRes.json();

  if (metaData.content && metaData.content.trim().length > 0) {
    const content = Buffer.from(metaData.content, "base64").toString("utf-8");
    return { content, sha: metaData.sha };
  }

  const blobUrl = ["https://api" + ".github.com", "repos", OWNER, REPO, "git", "blobs", metaData.sha].join("/");
  const blobRes = await fetch(blobUrl, {
    headers: {
      Authorization: `Bearer ${token}`,
      Accept: "application/vnd.github.v3+json",
    },
    cache: "no-store",
  });
  if (!blobRes.ok) throw new Error(`GitHub 대용량 파일(Blob) 조회 실패 (${path}): ${blobRes.status}`);
  const blobData = await blobRes.json();
  const content = Buffer.from(blobData.content, "base64").toString("utf-8");
  return { content, sha: metaData.sha };
}

async function updateGithubFile(
  path: string,
  newContent: string,
  sha: string,
  message: string,
  token: string
) {
  const apiUrl = ["https://api" + ".github.com", "repos", OWNER, REPO, "contents", path].join("/");
  const res = await fetch(apiUrl, {
    method: "PUT",
    headers: {
      Authorization: `Bearer ${token}`,
      Accept: "application/vnd.github.v3+json",
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      message,
      content: Buffer.from(newContent, "utf-8").toString("base64"),
      sha,
      branch: BRANCH,
    }),
  });
  if (!res.ok) {
    const err = await res.text();
    throw new Error(`GitHub 커밋 실패 (${path}): ${err}`);
  }
}
export async function POST(req: Request) {
  try {
    const body = await req.json();
    const { password, action, payload } = body;

    const adminPw = process.env.ADMIN_PASSWORD;
    const ghToken = process.env.GITHUB_TOKEN;

    if (!adminPw || !ghToken) {
      return NextResponse.json(
        { error: "서버 환경변수(ADMIN_PASSWORD 또는 GITHUB_TOKEN)가 설정되지 않았습니다." },
        { status: 500 }
      );
    }

    if (password !== adminPw) {
      return NextResponse.json({ error: "관리자 비밀번호가 일치하지 않습니다." }, { status: 401 });
    }

    if (action === "verify") {
      return NextResponse.json({ ok: true });
    }

    if (action === "trigger_crawl") {
      const allowedModes = [
        "scored-gwinnett",
        "scored-others",
        "scored-all",
        "only-new",
        "sync-only",
      ];
      const mode = payload?.mode || "scored-others";
      if (!allowedModes.includes(mode)) {
        return NextResponse.json(
          { error: `지원하지 않는 실행 모드입니다: ${mode}` },
          { status: 400 }
        );
      }
      const wfUrl = ["https://api" + ".github.com", "repos", OWNER, REPO, "actions", "workflows", "update_data.yml", "dispatches"].join("/");
      const wfRes = await fetch(wfUrl, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${ghToken}`,
          Accept: "application/vnd.github.v3+json",
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          ref: BRANCH,
          inputs: { crawl_mode: mode },
        }),
      });
      if (!wfRes.ok) {
        const errText = await wfRes.text();
        throw new Error(`워크플로우 실행 실패: ${errText}`);
      }
      return NextResponse.json({
        ok: true,
        message: `GitHub Actions 위생점수 수집(${mode})이 시작되었습니다. 완료 후 자동 커밋·배포됩니다.`,
      });
    }

    const todayStr = new Date().toLocaleDateString("en-US", {
      month: "long",
      day: "2-digit",
      year: "numeric",
    });

    const isRestaurant =
      action === "add"
        ? payload?.category === "restaurant"
        : String(payload?.id || "").includes("rest");

    const targetJsonPath = isRestaurant ? "data/restaurants.json" : "data/hospitals.json";
    const jsonFile = await getGithubFile(targetJsonPath, ghToken);
    const jsonData = JSON.parse(jsonFile.content);

    let commitMsg = "admin: update data via web console";

    if (action === "add") {
      const { category, ko_name, en_name, city, county, address, specialty } = payload;
      const [city_ko, defaultCounty] = CITY_KO_MAP[city] || [city, "Gwinnett"];
      const finalCounty = county || defaultCounty;
      const finalEn = en_name || ko_name;
      const finalSpec =
        specialty || (category === "restaurant" ? "한식 · 고기구이" : "한인 클리닉");

      const slug = `${category === "restaurant" ? "dph-rest" : "hosp"}-${city
        .toLowerCase()
        .replace(/[^a-z0-9]/g, "")}-${finalEn.toLowerCase().replace(/[^a-z0-9]/g, "")}`;

      const newItem =
        category === "restaurant"
          ? {
              id: slug,
              category: "restaurant",
              category_label: "식당 위생",
              city,
              city_ko,
              county: finalCounty,
              en_name: finalEn,
              ko_name,
              search_keyword: finalEn,
              address,
              score_or_grade: finalCounty === "Gwinnett" ? "귀넷 보건국 조회" : "주정부 DPH 조회",
              score_or_grade_en: finalCounty === "Gwinnett" ? "Gwinnett Health" : "GA DPH",
              status_color: "green",
              updated_date: todayStr,
              dining_metrics: {
                history: `${finalSpec} · ${finalCounty === "Gwinnett" ? "귀넷 보건국 관할" : "조지아 DPH 관할"}`,
                deduction: "하단 보건국 공식 조회 링크 확인",
                cos: "해당 없음",
                repeat: "해당 없음",
              },
              dining_metrics_en: {
                history: `${finalSpec} · ${finalCounty === "Gwinnett" ? "GNR Health" : "GA DPH"}`,
                deduction: "Check official health report below",
                cos: "N/A",
                repeat: "N/A",
              },
              ai_summary: {
                one_line: `${city_ko}(${finalCounty}) 소재 한인 업소 · ${finalSpec}`,
                detailed_report: `• 업소명: ${ko_name}\n• 업종: ${finalSpec}\n• 등록 주소: ${address}`,
                tip: "하단 보건국 공식 조회 버튼으로 최신 위생점수를 확인하세요.",
              },
              ai_summary_en: {
                one_line: `Korean dining in ${city} (${finalCounty} County) · ${finalSpec}`,
                detailed_report: `• Name: ${finalEn}\n• Category: ${finalSpec}\n• Address: ${address}`,
                tip: "Click Official Health Report below for the latest inspection score.",
              },
            }
          : {
              id: slug,
              category: "hospital",
              category_label: "병원·의료",
              city,
              city_ko,
              county: finalCounty,
              en_name: finalEn,
              ko_name,
              address,
              score_or_grade: finalSpec,
              score_or_grade_en: finalSpec,
              status_color: "purple",
              updated_date: todayStr,
              hospital_metrics: {
                emergency: finalSpec,
                specialties: finalSpec,
                korean_support: "한인 의료진 · 한국어 상담",
                rating_insurance: "방문 전 보험 적용 여부 문의 권장",
              },
              hospital_metrics_en: {
                emergency: finalSpec,
                specialties: finalSpec,
                korean_support: "Korean-speaking staff available",
                rating_insurance: "Call ahead to verify insurance",
              },
              ai_summary: {
                one_line: `${city_ko}(${finalCounty}) 소재 ${finalSpec} 전문 한인 의료기관입니다.`,
                detailed_report: `• 의료기관명: ${ko_name} (${finalEn})\n• 진료과목: ${finalSpec}\n• 위치: ${address}`,
                tip: "초진 예약 시 가입하신 보험(PPO/HMO) 적용 여부를 미리 확인하시기 바랍니다.",
              },
              ai_summary_en: {
                one_line: `Korean medical clinic specializing in ${finalSpec} in ${city} (${finalCounty}).`,
                detailed_report: `• Clinic: ${finalEn} (${ko_name})\n• Specialty: ${finalSpec}\n• Address: ${address}`,
                tip: "Please call ahead to confirm insurance coverage before your visit.",
              },
            };

      jsonData.unshift(newItem);
      commitMsg = `admin: add ${ko_name} (${finalEn})`;

      if (isRestaurant) {
        const masterFile = await getGithubFile("raw_data/master_restaurants.csv", ghToken);
        const cleanMaster = masterFile.content.replace(/^\uFEFF/, "").trimEnd();
        const newCsvLine = [
          escapeCsvCell(ko_name),
          escapeCsvCell(finalEn),
          escapeCsvCell(finalEn),
          escapeCsvCell(city),
          escapeCsvCell(finalCounty),
          escapeCsvCell(address),
          escapeCsvCell(finalSpec),
          "",
        ].join(",");
        await updateGithubFile(
          "raw_data/master_restaurants.csv",
          `${cleanMaster}\n${newCsvLine}\n`,
          masterFile.sha,
          commitMsg,
          ghToken
        );
      }
    } else if (action === "edit") {
      const { id, old_ko, old_en, ko_name, en_name, address, score_or_grade } = payload;
      const target = jsonData.find((x: any) => x.id === id);
      if (!target) throw new Error("대상 항목을 찾을 수 없습니다.");

      target.ko_name = ko_name;
      target.en_name = en_name;
      target.address = address;
      target.score_or_grade = score_or_grade;
      target.score_or_grade_en = score_or_grade;
      target.updated_date = todayStr;

      const scoreMatch = String(score_or_grade).match(/(\d{2,3})/);
      if (target.category === "restaurant" && scoreMatch) {
        const sc = parseInt(scoreMatch[1], 10);
        target.status_color = sc >= 90 ? "green" : sc >= 80 ? "yellow" : "red";
      }
      commitMsg = `admin: update ${ko_name}`;

      if (isRestaurant) {
        const masterFile = await getGithubFile("raw_data/master_restaurants.csv", ghToken);
        const lines = masterFile.content.replace(/^\uFEFF/, "").replace(/\r\n/g, "\n").split("\n").filter(Boolean);
        const header = lines[0];
        const updatedLines = lines.slice(1).map((line) => {
          const cols = parseCsvLine(line);
          if (cols[0] === old_ko || cols[1] === old_en) {
            cols[0] = ko_name;
            cols[1] = en_name;
            cols[2] = en_name;
            cols[5] = address;
          }
          return cols.map(escapeCsvCell).join(",");
        });
        await updateGithubFile(
          "raw_data/master_restaurants.csv",
          [header, ...updatedLines].join("\n") + "\n",
          masterFile.sha,
          commitMsg,
          ghToken
        );
      }
    } else if (action === "delete") {
      const { id, old_ko, old_en } = payload;
      const idx = jsonData.findIndex((x: any) => x.id === id);
      if (idx !== -1) jsonData.splice(idx, 1);
      commitMsg = `admin: remove ${old_ko}`;

      if (isRestaurant) {
        const masterFile = await getGithubFile("raw_data/master_restaurants.csv", ghToken);
        const lines = masterFile.content.replace(/^\uFEFF/, "").replace(/\r\n/g, "\n").split("\n").filter(Boolean);
        const header = lines[0];
        const filteredLines = lines.slice(1).filter((line) => {
          const cols = parseCsvLine(line);
          return cols[0] !== old_ko && cols[1] !== old_en;
        });
        await updateGithubFile(
          "raw_data/master_restaurants.csv",
          [header, ...filteredLines].join("\n") + "\n",
          masterFile.sha,
          commitMsg,
          ghToken
        );
      }
    }

    await updateGithubFile(
      targetJsonPath,
      JSON.stringify(jsonData, null, 2),
      jsonFile.sha,
      commitMsg,
      ghToken
    );

    return NextResponse.json({
      ok: true,
      message: "GitHub 저장소 반영 완료! 약 1~2분 후 실전 사이트에 자동 배포됩니다.",
    });
  } catch (err: any) {
    return NextResponse.json({ error: err.message || "서버 오류 발생" }, { status: 500 });
  }
}
