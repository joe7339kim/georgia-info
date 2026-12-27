import { NextRequest, NextResponse } from "next/server";
import fs from "fs";
import path from "path";
import { execFileSync } from "child_process";

const ROOT_DIR = process.cwd();
const MASTER_CSV = path.join(ROOT_DIR, "raw_data", "master_restaurants.csv");
const BAK_CSV = path.join(ROOT_DIR, "raw_data", "master_restaurants.csv.bak");
const TMP_CSV = path.join(ROOT_DIR, "raw_data", "master_restaurants.csv.tmp");
const REST_JSON = path.join(ROOT_DIR, "data", "restaurants.json");
const CAND_JSON = path.join(ROOT_DIR, "raw_data", "health_candidates.json");
const CITY_TO_COUNTY: Record<string, string> = {
  duluth: "Gwinnett", suwanee: "Gwinnett", lawrenceville: "Gwinnett",
  norcross: "Gwinnett", buford: "Gwinnett", sugarhill: "Gwinnett",
  "sugar hill": "Gwinnett", dacula: "Gwinnett", lilburn: "Gwinnett",
  snellville: "Gwinnett", peachtreecorners: "Gwinnett", "peachtree corners": "Gwinnett",
  "johnscreek": "Fulton", "johns creek": "Fulton", alpharetta: "Fulton",
  roswell: "Fulton", atlanta: "Fulton", sandysprings: "Fulton", "sandy springs": "Fulton",
  milton: "Fulton", eastpoint: "Fulton", "east point": "Fulton", unioncity: "Fulton",
  doraville: "DeKalb", chamblee: "DeKalb", dunwoody: "DeKalb",
  tucker: "DeKalb", decatur: "DeKalb", stonemountain: "DeKalb", "stone mountain": "DeKalb",
  cumming: "Forsyth",
  marietta: "Cobb", smyrna: "Cobb", kennesaw: "Cobb", acworth: "Cobb", austell: "Cobb",
  woodstock: "Cherokee", canton: "Cherokee",
  gainesville: "Hall", braselton: "Jackson",
  columbus: "Muscogee", savannah: "Chatham", augusta: "Richmond",
  macon: "Bibb", warnerrobins: "Houston", "warner robins": "Houston",
  dalton: "Whitfield", lagrange: "Troup", dawsonville: "Dawson",
  fayetteville: "Fayette", stockbridge: "Henry", mcdonough: "Henry",
};

function extractNum(addr: string): string {
  const m = String(addr || "").trim().match(/^(\d+)/);
  return m ? m[1] : "";
}

function cleanRegisteredName(rawHeader: string): string {
  let s = String(rawHeader || "");

  // 1) GNR/GA 상단 UI 잔여 문구 제거 ("r Grade A B C U Inspections List ..." 순서 포함)
  s = s.replace(
    /^.*?(?:(?:Any\s+)?(?:Letter\s+)?Grade\s*A\s*B\s*C\s*U\s*)?(?:Inspections List|Current Inspections)\s*/i,
    ""
  );
  s = s.replace(/^.*?(?:Any\s+)?(?:Letter\s+)?Grade\s*A\s*B\s*C\s*U\s*/i, "");

  // 2) 일반 도로 접미사 + 국도/주도(US-29, GA-120, SR-141, Hwy 78) 기준 주소 절단
  s = s.replace(
    /\s+(?:\d{1,6}\s+)+[A-Za-z0-9\s.#-]*?(?:Rd|Road|St|Street|Blvd|Boulevard|Ave|Avenue|Hwy|Highway|Pkwy|Parkway|Dr|Drive|Ln|Lane|Way|Cir|Circle|Ct|Court|Pl|Place|Ter|Terrace|Trl|Trail|Loop|Sq|Square|Xing|Crossing|Commons|Plaza|(?:US|GA|SR|I)[-\s]?\d+)\b.*$/i,
    ""
  );

  // 3) 도로 접미사가 생략된 주소(예: "1234 Peachtree Industrial Duluth, GA 30096") 최후 방어선 절단
  s = s.replace(
    /\s+(?:\d{1,6}\s+)[A-Za-z0-9\s.#-]+,\s*GA\s*\d{5}.*$/i,
    ""
  );

  // 4) 윗줄 전화번호 잔여 숫자 제거 (예: "04) 508-7900 ")
  s = s.replace(/^(?:\(?\d{1,3}\)\s*)?\d{3}-\d{4}\s+/g, "");

  // 5) 앞뒤 특수기호 및 공백 정리
  return s.replace(/^[|\-:\s.]+|[|\-:\s]+$/g, "").trim();
}

function parseCsvLine(line: string): string[] {
  const result: string[] = [];
  let cur = "";
  let inQuotes = false;
  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (ch === '"') {
      if (inQuotes && line[i + 1] === '"') {
        cur += '"';
        i++;
      } else {
        inQuotes = !inQuotes;
      }
    } else if (ch === "," && !inQuotes) {
      result.push(cur);
      cur = "";
    } else {
      cur += ch;
    }
  }
  result.push(cur);
  return result;
}

function escapeCsvCell(val: string): string {
  const s = String(val ?? "");
  if (/[",\r\n]/.test(s)) {
    return `"${s.replace(/"/g, '""')}"`;
  }
  return s;
}

function readMasterCsv() {
  const raw = fs.readFileSync(MASTER_CSV, "utf-8").replace(/^\uFEFF/, "");
  const lines = raw.split(/\r?\n/).filter((l) => l.trim().length > 0);
  const headers = parseCsvLine(lines[0]).map((h) => h.trim());
  const rows = lines.slice(1).map((line) => {
    const vals = parseCsvLine(line);
    const obj: Record<string, string> = {};
    headers.forEach((h, idx) => {
      obj[h] = (vals[idx] ?? "").trim();
    });
    return obj;
  });
  return { headers, rows };
}

export async function GET() {
  if (process.env.NODE_ENV !== "development") {
    return NextResponse.json({ error: "로컬 개발 환경에서만 사용할 수 있습니다." }, { status: 403 });
  }

  const candGroups: Record<string, any> = fs.existsSync(CAND_JSON)
    ? JSON.parse(fs.readFileSync(CAND_JSON, "utf-8"))
    : {};

  const candByRowIndex = new Map<number, { key: string; grp: any }>();
  for (const [k, v] of Object.entries(candGroups)) {
    if (v && typeof v.row_index === "number") {
      candByRowIndex.set(v.row_index, { key: k, grp: v });
    }
  }

  const scoredByKey = new Map<string, string>();
  const usedSnippets: Array<{ ko: string; num: string; raw: string }> = [];

  if (fs.existsSync(REST_JSON)) {
    const restList = JSON.parse(fs.readFileSync(REST_JSON, "utf-8"));
    for (const item of restList) {
      const ko = String(item.ko_name || "").trim();
      const num = extractNum(item.address || "");
      const sc = String(item.score_or_grade || "");
      if (sc.includes("/")) {
        scoredByKey.set(`${ko}|${num}`, sc);
        const rawDet = String(item.raw_details || "").toUpperCase();
        if (rawDet) usedSnippets.push({ ko, num, raw: rawDet });
      }
    }
  }

  const { rows: masterRows } = readMasterCsv();
  const sameAddrMap = new Map<string, any[]>();

  masterRows.forEach((r, idx) => {
    const rowIndex = idx + 1;
    const ko = r.ko_name || "";
    const city = r.city || "";
    const num = extractNum(r.address || "");
    if (city && num) {
      const locKey = `${city.toLowerCase()}|${num}`;
      const list = sameAddrMap.get(locKey) || [];
      list.push({
        row_index: rowIndex,
        ko_name: ko,
        en_name: r.en_name || "",
        address: r.address || "",
        score: scoredByKey.get(`${ko}|${num}`) || "",
      });
      sameAddrMap.set(locKey, list);
    }
  });

  const items: any[] = [];
  let reviewedCount = 0;

  masterRows.forEach((mRow, idx) => {
    const rowIndex = idx + 1;
    const ko = mRow.ko_name || "";
    const curCity = mRow.city || "";
    const curAddr = mRow.address || "";
    const num = extractNum(curAddr);

    const appliedScore = scoredByKey.get(`${ko}|${num}`) || "";
    const foundCand = candByRowIndex.get(rowIndex);

    if (appliedScore && !foundCand) {
      return;
    }

    const key = foundCand ? foundCand.key : `${String(rowIndex).padStart(3, "0")}_${ko}`;
    const grp = foundCand ? foundCand.grp : null;

    const siblings = (sameAddrMap.get(`${curCity.toLowerCase()}|${num}`) || []).filter(
      (s) => s.row_index !== rowIndex
    );

    const enrichedCandidates = (grp?.candidates || [])
      .map((c: any) => {
        const cleanRawHeader = String(c.raw_header || "")
          .replace(/^.*?(?:(?:Any\s+)?(?:Letter\s+)?Grade\s*A\s*B\s*C\s*U\s*)?(?:Inspections List|Current Inspections)\s*/i, "")
          .replace(/^.*?(?:Any\s+)?(?:Letter\s+)?Grade\s*A\s*B\s*C\s*U\s*/i, "")
          .trim();
        const suggestedName = cleanRegisteredName(cleanRawHeader);
        let alreadyUsedBy = "";
        if (suggestedName.length >= 4 && num) {
          const up = suggestedName.toUpperCase();
          const found = usedSnippets.find(
            (u) => u.ko !== ko && u.num === num && u.raw.includes(up)
          );
          if (found) alreadyUsedBy = found.ko;
        }
        return { ...c, raw_header: cleanRawHeader, suggested_name: suggestedName, already_used_by: alreadyUsedBy };
      })
      .filter((c: any) => c.suggested_name.replace(/[^A-Za-z0-9]/g, "").length >= 2);

    const savedExact = (mRow.health_exact_name || "").trim();
    const savedReg = (mRow.regulator || "").trim().toUpperCase();
    const isDone = Boolean(
      appliedScore || savedExact || savedReg === "GDA" || savedReg === "DELETE" || grp?.reviewed
    );
    if (isDone) reviewedCount++;

    items.push({
      key,
      row_index: rowIndex,
      searched: Boolean(grp),
      orig_ko_name: grp?.ko_name || ko,
      orig_en_name: grp?.en_name || mRow.en_name || "",
      orig_city: grp?.city || curCity,
      orig_county: grp?.county || mRow.county || "",
      orig_address: grp?.address || curAddr,
      orig_specialty: grp?.specialty || mRow.specialty || "",
      orig_phone: grp?.phone ?? mRow.phone ?? "",
      ko_name: ko,
      en_name: mRow.en_name || "",
      city: curCity,
      county: mRow.county || "",
      address: curAddr,
      specialty: mRow.specialty || "",
      phone: mRow.phone || "",
      siblings,
      candidates: enrichedCandidates,
      saved_exact_name: savedExact,
      saved_regulator: savedReg,
      applied_score: appliedScore,
      reviewed: isDone,
    });
  });

  return NextResponse.json({
    items,
    stats: { total: items.length, reviewed: reviewedCount },
  });
}

export async function POST(req: NextRequest) {
  if (process.env.NODE_ENV !== "development") {
    return NextResponse.json({ error: "로컬 개발 환경에서만 사용할 수 있습니다." }, { status: 403 });
  }

  try {
    const body = await req.json();

    // 폐업/제외(DELETE) 지정된 행을 마스터 CSV에서 영구 삭제하고 JSON 즉시 동기화
    if (body.mode === "purge_deleted") {
      const { headers, rows } = readMasterCsv();
      const toDelete = rows.filter((r) => (r.regulator || "").trim().toUpperCase() === "DELETE");

      if (toDelete.length === 0) {
        return NextResponse.json({ error: "영구 삭제할 폐업/제외(DELETE) 항목이 없습니다." }, { status: 400 });
      }

      fs.copyFileSync(MASTER_CSV, BAK_CSV);

      const keptRows = rows.filter((r) => (r.regulator || "").trim().toUpperCase() !== "DELETE");
      const outLines = [headers.map(escapeCsvCell).join(",")];
      keptRows.forEach((r) => {
        outLines.push(headers.map((h) => escapeCsvCell(r[h] || "")).join(","));
      });

      fs.writeFileSync(TMP_CSV, "\uFEFF" + outLines.join("\n") + "\n", "utf-8");
      fs.renameSync(TMP_CSV, MASTER_CSV);

      // 삭제 후 밀린 row_index를 새 마스터 CSV 기준으로 자동 재정렬 (기존 검색 후보 100% 보존)
      if (fs.existsSync(CAND_JSON)) {
        const oldCands: Record<string, any> = JSON.parse(fs.readFileSync(CAND_JSON, "utf-8"));
        const newIndexByKey = new Map<string, number>();
        keptRows.forEach((r, idx) => {
          newIndexByKey.set(`${(r.ko_name || "").trim()}|${(r.address || "").trim()}`, idx + 1);
        });

        const updatedCands: Record<string, any> = {};
        for (const grp of Object.values(oldCands)) {
          if (!grp) continue;
          const lookupKey = `${String(grp.ko_name || "").trim()}|${String(grp.address || "").trim()}`;
          const newIdx = newIndexByKey.get(lookupKey);
          if (newIdx) {
            const newKey = `${String(newIdx).padStart(3, "0")}_${grp.ko_name}`;
            updatedCands[newKey] = { ...grp, row_index: newIdx };
          }
        }
        fs.writeFileSync(CAND_JSON, JSON.stringify(updatedCands, null, 2), "utf-8");
      }

      execFileSync("python", [path.join(ROOT_DIR, "sync_all_restaurants.py"), "--sync-only"], {
        cwd: ROOT_DIR,
        timeout: 30000,
      });

      return NextResponse.json({
        ok: true,
        deleted: toDelete.length,
        message: `폐업/제외(DELETE) ${toDelete.length}곳을 마스터 CSV 및 실서비스 JSON에서 영구 정리했습니다. (백업: master_restaurants.csv.bak)`,
      });
    }

    // 단일 업소 새 주소 기준 후보 재검색 액션
    if (body.mode === "research") {
      const rowIndex = Number(body.row_index);
      const scriptPath = path.join(ROOT_DIR, "refresh_single_candidate.py");
      try {
        execFileSync("python", [scriptPath, String(rowIndex)], {
          cwd: ROOT_DIR,
          timeout: 60000,
        });
      } catch (err: any) {
        if (err?.status === 43) {
          return NextResponse.json(
            { error: "🛑 보건국 서버에서 일시적인 접근 제한(403 Forbidden)이 감지되었습니다. 1~2분 후 다시 시도해 주세요." },
            { status: 429 }
          );
        }
        throw err;
      }
      return NextResponse.json({
        ok: true,
        message: `#${rowIndex} 업소의 새 주소 기준으로 보건국 후보를 재검색했습니다.`,
      });
    }

    // 단일 업소 즉시 점수 반영 (CSV 저장 + candidates.json의 점수/날짜로 restaurants.json 즉시 업데이트)
    if (body.mode === "apply_single") {
      const { key, row_index, edited_fields, exact_name, candidate } = body;
      const { headers, rows } = readMasterCsv();
      for (const col of ["regulator", "health_exact_name"]) {
        if (!headers.includes(col)) headers.push(col);
      }

      fs.copyFileSync(MASTER_CSV, BAK_CSV);
      const outLines = [headers.map(escapeCsvCell).join(",")];

      rows.forEach((r, idx) => {
        if (idx + 1 === Number(row_index)) {
          if (edited_fields) {
            if (edited_fields.ko_name !== undefined) r.ko_name = String(edited_fields.ko_name).trim();
            if (edited_fields.en_name !== undefined) r.en_name = String(edited_fields.en_name).trim();
            if (edited_fields.city !== undefined) r.city = String(edited_fields.city).trim();
            if (edited_fields.county !== undefined) r.county = String(edited_fields.county).trim();
            if (edited_fields.address !== undefined) r.address = String(edited_fields.address).trim();
            if (edited_fields.phone !== undefined) r.phone = String(edited_fields.phone).trim();
            if (edited_fields.specialty !== undefined) r.specialty = String(edited_fields.specialty).trim();
            if (edited_fields.en_name) r.search_keyword = String(edited_fields.en_name).trim();
            const cityKey = (r.city || "").trim().toLowerCase();
            if (!r.county && CITY_TO_COUNTY[cityKey]) {
              r.county = CITY_TO_COUNTY[cityKey];
            }
          }
          r.health_exact_name = String(exact_name || "").trim();
          r.regulator = "DPH";
        }
        outLines.push(headers.map((h) => escapeCsvCell(r[h] || "")).join(","));
      });

      fs.writeFileSync(TMP_CSV, "\uFEFF" + outLines.join("\n") + "\n", "utf-8");
      fs.renameSync(TMP_CSV, MASTER_CSV);

      // 보조 파이썬 스크립트로 restaurants.json 동기화 및 후보 점수 즉시 주입
      const applyScript = path.join(ROOT_DIR, "apply_single_score.py");
      execFileSync(
        "python",
        [
          applyScript,
          String(row_index),
          String(candidate?.score ?? ""),
          String(candidate?.grade ?? ""),
          String(candidate?.inspection_date ?? ""),
          String(candidate?.snippet ?? exact_name ?? ""),
        ],
        { cwd: ROOT_DIR, timeout: 30000 }
      );

      if (fs.existsSync(CAND_JSON)) {
        const candGroups = JSON.parse(fs.readFileSync(CAND_JSON, "utf-8"));
        if (key && candGroups[key]) {
          candGroups[key].reviewed = true;
          fs.writeFileSync(CAND_JSON, JSON.stringify(candGroups, null, 2), "utf-8");
        }
      }

      return NextResponse.json({
        ok: true,
        message: `#${row_index} 업소의 마스터 CSV 및 restaurants.json 위생점수가 즉시 반영되었습니다.`,
      });
    }

    const decisions: any[] = body.decisions || [];
    if (decisions.length === 0) {
      return NextResponse.json({ error: "저장할 항목이 없습니다." }, { status: 400 });
    }

    const { headers, rows } = readMasterCsv();
    for (const col of ["regulator", "health_exact_name"]) {
      if (!headers.includes(col)) headers.push(col);
    }

    fs.copyFileSync(MASTER_CSV, BAK_CSV);

    const byIndex = new Map<number, any>();
    for (const d of decisions) {
      byIndex.set(Number(d.row_index), d);
    }

    const outLines = [headers.map(escapeCsvCell).join(",")];
    rows.forEach((r, idx) => {
      const rowIndex = idx + 1;
      const d = byIndex.get(rowIndex);
      if (d) {
        const oldKo = r.ko_name || "";
        const oldAddr = r.address || "";

        if (d.edited_fields) {
          const ef = d.edited_fields;
          if (ef.ko_name !== undefined) r.ko_name = String(ef.ko_name).trim();
          if (ef.en_name !== undefined) r.en_name = String(ef.en_name).trim();
          if (ef.city !== undefined) r.city = String(ef.city).trim();
          if (ef.county !== undefined) r.county = String(ef.county).trim();
          if (ef.address !== undefined) r.address = String(ef.address).trim();
          if (ef.phone !== undefined) r.phone = String(ef.phone).trim();
          if (ef.specialty !== undefined) r.specialty = String(ef.specialty).trim();
          if (ef.en_name) r.search_keyword = String(ef.en_name).trim();

          const cityKey = (r.city || "").trim().toLowerCase();
          if (!r.county && CITY_TO_COUNTY[cityKey]) {
            r.county = CITY_TO_COUNTY[cityKey];
          }          
        }

        const addrOrNameChanged = oldKo !== (r.ko_name || "") || oldAddr !== (r.address || "");
        if (addrOrNameChanged) {
          r.health_exact_name = "";
        }

        if (d.action === "reset") {
          r.regulator = "";
          r.health_exact_name = "";
        } else if (d.action === "match") {
          r.health_exact_name = String(d.exact_name || "").trim();
          r.regulator = "DPH";
        } else if (d.action === "gda") {
          r.regulator = "GDA";
          r.health_exact_name = "";
        } else if (d.action === "delete") {
          r.regulator = "DELETE";
          r.health_exact_name = "";
        }
      }
      outLines.push(headers.map((h) => escapeCsvCell(r[h] || "")).join(","));
    });

    fs.writeFileSync(TMP_CSV, "\uFEFF" + outLines.join("\n") + "\n", "utf-8");
    fs.renameSync(TMP_CSV, MASTER_CSV);

    if (fs.existsSync(CAND_JSON)) {
      const candGroups = JSON.parse(fs.readFileSync(CAND_JSON, "utf-8"));
      for (const d of decisions) {
        if (d.key && candGroups[d.key]) {
          candGroups[d.key].reviewed = d.action !== "reset";
        }
      }
      fs.writeFileSync(CAND_JSON, JSON.stringify(candGroups, null, 2), "utf-8");
    }

    return NextResponse.json({
      ok: true,
      saved: decisions.length,
      message: `${decisions.length}건이 마스터 CSV 및 JSON에 안전하게 반영되었습니다.`,
    });
  } catch (err: any) {
    return NextResponse.json(
      { error: err?.message || "처리 중 오류가 발생했습니다." },
      { status: 500 }
    );
  }
}
