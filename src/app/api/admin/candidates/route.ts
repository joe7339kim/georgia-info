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
  s = s.replace(
    /^.*?(Inspections List|Any Letter Grade\s*A\s*B\s*C\s*U)\s*/i,
    ""
  );
  s = s.replace(
    /\s+\d{1,6}\s+[A-Za-z0-9\s.#-]+(?:Rd|Road|St|Street|Blvd|Ave|Hwy|Pkwy|Dr|Ln|Way|Cir|Ct|Pl)\b.*$/i,
    ""
  );
  return s.replace(/^[|\-:\s]+|[|\-:\s]+$/g, "");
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
  if (!fs.existsSync(CAND_JSON)) {
    return NextResponse.json({ items: [], stats: { total: 0, reviewed: 0 } });
  }

  const candGroups = JSON.parse(fs.readFileSync(CAND_JSON, "utf-8"));
  const scoredByKey = new Map<string, string>();
  const usedSnippets: Array<{ ko: string; raw: string }> = [];

  if (fs.existsSync(REST_JSON)) {
    const restList = JSON.parse(fs.readFileSync(REST_JSON, "utf-8"));
    for (const item of restList) {
      const ko = String(item.ko_name || "").trim();
      const num = extractNum(item.address || "");
      const sc = String(item.score_or_grade || "");
      if (sc.includes("/")) {
        scoredByKey.set(`${ko}|${num}`, sc);
        const rawDet = String(item.raw_details || "").toUpperCase();
        if (rawDet) usedSnippets.push({ ko, raw: rawDet });
      }
    }
  }

  const { rows: masterRows } = readMasterCsv();
  const sameAddrMap = new Map<string, any[]>();
  const masterByIndex = new Map<number, Record<string, string>>();

  masterRows.forEach((r, idx) => {
    const rowIndex = idx + 1;
    masterByIndex.set(rowIndex, r);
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
  const sortedEntries = Object.entries(candGroups).sort(
    (a: any, b: any) => (a[1].row_index || 0) - (b[1].row_index || 0)
  );

  for (const [key, grp] of sortedEntries as [string, any][]) {
    const rowIndex = grp.row_index;
    const mRow = masterByIndex.get(rowIndex) || {};
    const curCity = mRow.city || grp.city || "";
    const curAddr = mRow.address || grp.address || "";
    const num = extractNum(curAddr);

    const siblings = (sameAddrMap.get(`${curCity.toLowerCase()}|${num}`) || []).filter(
      (s) => s.row_index !== rowIndex
    );

    const enrichedCandidates = (grp.candidates || []).map((c: any) => {
      const suggestedName = cleanRegisteredName(c.raw_header || "");
      let alreadyUsedBy = "";
      if (suggestedName.length >= 4) {
        const up = suggestedName.toUpperCase();
        const found = usedSnippets.find(
          (u) => u.ko !== (mRow.ko_name || grp.ko_name) && u.raw.includes(up)
        );
        if (found) alreadyUsedBy = found.ko;
      }
      return { ...c, suggested_name: suggestedName, already_used_by: alreadyUsedBy };
    });

    const savedExact = (mRow.health_exact_name || "").trim();
    const savedReg = (mRow.regulator || "").trim().toUpperCase();
    const isDone = Boolean(savedExact || savedReg === "GDA" || savedReg === "DELETE" || grp.reviewed);
    if (isDone) reviewedCount++;

    const appliedScore = scoredByKey.get(`${mRow.ko_name || grp.ko_name}|${num}`) || "";
    
    items.push({
      key,
      row_index: rowIndex,
      orig_ko_name: grp.ko_name || "",
      orig_en_name: grp.en_name || "",
      orig_city: grp.city || "",
      orig_county: grp.county || "",
      orig_address: grp.address || "",
      orig_specialty: grp.specialty || "",
      orig_phone: grp.phone || "",
      ko_name: mRow.ko_name || grp.ko_name || "",
      en_name: mRow.en_name || grp.en_name || "",
      city: curCity,
      county: mRow.county || grp.county || "",
      address: curAddr,
      specialty: mRow.specialty || grp.specialty || "",
      phone: mRow.phone ?? grp.phone ?? "",
      siblings,
      candidates: enrichedCandidates,
      saved_exact_name: savedExact,
      saved_regulator: savedReg,
      applied_score: appliedScore,
      reviewed: isDone,
    });
  }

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

    // 단일 업소 새 주소 기준 후보 재검색 액션
    if (body.mode === "research") {
      const rowIndex = Number(body.row_index);
      const scriptPath = path.join(ROOT_DIR, "refresh_single_candidate.py");
      execFileSync("python", [scriptPath, String(rowIndex)], {
        cwd: ROOT_DIR,
        timeout: 60000,
      });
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
