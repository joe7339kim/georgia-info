import { NextRequest, NextResponse } from "next/server";
import fs from "fs";
import path from "path";
import { execFileSync } from "child_process";

const ROOT_DIR = process.cwd();
const MASTER_JSON = path.join(ROOT_DIR, "raw_data", "master_restaurants.json");
const BACKUP_DIR = path.join(ROOT_DIR, "raw_data", "_backups");
const TMP_JSON = path.join(ROOT_DIR, "raw_data", "master_restaurants.json.tmp");
const REST_JSON = path.join(ROOT_DIR, "data", "restaurants.json");
const CAND_JSON = path.join(ROOT_DIR, "raw_data", "health_candidates.json");
const DIAG_CSV = path.join(ROOT_DIR, "raw_data", "diagnosed_unmatched.csv");

const CITY_TO_COUNTY: Record<string, string> = {
  duluth: "Gwinnett", suwanee: "Gwinnett", lawrenceville: "Gwinnett",
  norcross: "Gwinnett", buford: "Gwinnett", sugarhill: "Gwinnett",
  "sugar hill": "Gwinnett", dacula: "Gwinnett", lilburn: "Gwinnett",
  snellville: "Gwinnett", peachtreecorners: "Gwinnett", "peachtree corners": "Gwinnett",
  johnscreek: "Fulton", "johns creek": "Fulton", alpharetta: "Fulton",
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

function backupFile(targetPath: string) {
  if (!fs.existsSync(targetPath)) return;
  fs.mkdirSync(BACKUP_DIR, { recursive: true });
  const parsed = path.parse(targetPath);
  const ts = new Date().toISOString().replace(/[-:T.Z]/g, "").slice(0, 17);
  const bakPath = path.join(BACKUP_DIR, `${parsed.name}_${ts}${parsed.ext}`);
  fs.copyFileSync(targetPath, bakPath);

  const prefix = `${parsed.name}_`;
  const existing = fs
    .readdirSync(BACKUP_DIR)
    .filter((f) => f.startsWith(prefix) && f.endsWith(parsed.ext))
    .sort();
  if (existing.length > 15) {
    for (const oldFile of existing.slice(0, existing.length - 15)) {
      try {
        fs.unlinkSync(path.join(BACKUP_DIR, oldFile));
      } catch {}
    }
  }
}

function safeWriteJson(targetPath: string, data: any) {
  backupFile(targetPath);
  const content = JSON.stringify(data, null, 2) + "\n";
  const tmpPath = `${targetPath}.tmp`;
  try {
    fs.writeFileSync(tmpPath, content, "utf-8");
    fs.renameSync(tmpPath, targetPath);
  } catch (err: any) {
    if (err?.code === "EPERM" || err?.code === "EBUSY") {
      fs.writeFileSync(targetPath, content, "utf-8");
      if (fs.existsSync(tmpPath)) {
        try { fs.unlinkSync(tmpPath); } catch {}
      }
    } else {
      throw err;
    }
  }
}

function extractNum(addr: string): string {
  const m = String(addr || "").trim().match(/^(\d+)/);
  return m ? m[1] : "";
}

function cleanRegisteredName(rawHeader: string): string {
  let s = String(rawHeader || "");
  s = s.replace(
    /^.*?(?:(?:Any\s+)?(?:Letter\s+)?Grade\s*A\s*B\s*C\s*U\s*)?(?:Inspections List|Current Inspections)\s*/i,
    ""
  );
  s = s.replace(/^.*?(?:Any\s+)?(?:Letter\s+)?Grade\s*A\s*B\s*C\s*U\s*/i, "");
  s = s.replace(
    /\s+(?:\d{1,6}\s+)+[A-Za-z0-9\s.#-]*?(?:Rd|Road|St|Street|Blvd|Boulevard|Ave|Avenue|Hwy|Highway|Pkwy|Parkway|Dr|Drive|Ln|Lane|Way|Cir|Circle|Ct|Court|Pl|Place|Ter|Terrace|Trl|Trail|Loop|Sq|Square|Xing|Crossing|Commons|Plaza|(?:US|GA|SR|I)[-\s]?\d+)\b.*$/i,
    ""
  );
  s = s.replace(/\s+(?:\d{1,6}\s+)[A-Za-z0-9\s.#-]+,\s*GA\s*\d{5}.*$/i, "");
  s = s.replace(/^(?:\(?\d{1,3}\)\s*)?\d{3}-\d{4}\s+/g, "");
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

function readMasterJson(): any[] {
  if (!fs.existsSync(MASTER_JSON)) return [];
  const raw = fs.readFileSync(MASTER_JSON, "utf-8");
  const parsed = JSON.parse(raw);
  return Array.isArray(parsed) ? parsed : [];
}

function writeMasterJson(records: any[]) {
  safeWriteJson(MASTER_JSON, records);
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

  const scoredById = new Map<string, string>();
  const scoredByKey = new Map<string, string>();
  const usedSnippets: Array<{ ko: string; num: string; raw: string }> = [];

  if (fs.existsSync(REST_JSON)) {
    const restList = JSON.parse(fs.readFileSync(REST_JSON, "utf-8"));
    for (const item of restList) {
      const ko = String(item.ko_name || "").trim();
      const num = extractNum(item.address || "");
      const sc = String(item.score_or_grade || "");
      if (sc.includes("/")) {
        if (item.id) scoredById.set(String(item.id), sc);
        scoredByKey.set(`${ko}|${num}`, sc);
        const rawDet = String(item.raw_details || "").toUpperCase();
        if (rawDet) usedSnippets.push({ ko, num, raw: rawDet });
      }
    }
  }

  const masterRows = readMasterJson();
  const sameAddrMap = new Map<string, any[]>();

  const diagByRow = new Map<number, { action: string; gda: string; text: string }>();
  if (fs.existsSync(DIAG_CSV)) {
    const dRaw = fs.readFileSync(DIAG_CSV, "utf-8").replace(/^\uFEFF/, "");
    const dLines = dRaw.split(/\r?\n/).filter((l) => l.trim().length > 0);
    if (dLines.length > 1) {
      const dHeaders = parseCsvLine(dLines[0]).map((h) => h.trim());
      const idxCol = dHeaders.indexOf("row_index");
      const actCol = dHeaders.indexOf("recommended_action");
      const gdaCol = dHeaders.indexOf("gda_license_check");
      const diagCol = dHeaders.indexOf("diagnosis");
      for (const line of dLines.slice(1)) {
        const vals = parseCsvLine(line);
        const rNum = Number(vals[idxCol] || 0);
        if (rNum > 0) {
          diagByRow.set(rNum, {
            action: (vals[actCol] || "").trim(),
            gda: (vals[gdaCol] || "").trim(),
            text: (vals[diagCol] || "").trim(),
          });
        }
      }
    }
  }

  masterRows.forEach((r, idx) => {
    const rowIndex = Number(r.master_index || idx + 1);
    const ko = String(r.ko_name || "").trim();
    const city = String(r.city || "").trim();
    const num = extractNum(r.address || "");
    if (city && num) {
      const locKey = `${city.toLowerCase()}|${num}`;
      const list = sameAddrMap.get(locKey) || [];
      list.push({
        row_index: rowIndex,
        ko_name: ko,
        en_name: r.en_name || "",
        address: r.address || "",
        score: (r.id && scoredById.get(String(r.id))) || scoredByKey.get(`${ko}|${num}`) || r.verified_score || "",
      });
      sameAddrMap.set(locKey, list);
    }
  });

  const items: any[] = [];
  let reviewedCount = 0;

  masterRows.forEach((mRow, idx) => {
    const rowIndex = Number(mRow.master_index || idx + 1);
    const ko = String(mRow.ko_name || "").trim();
    const curCity = String(mRow.city || "").trim();
    const curAddr = String(mRow.address || "").trim();
    const num = extractNum(curAddr);
    const vStatus = String(mRow.verification_status || "").trim().toLowerCase();

    const appliedScore =
      (mRow.id && scoredById.get(String(mRow.id))) ||
      scoredByKey.get(`${ko}|${num}`) ||
      (vStatus === "verified" ? String(mRow.verified_score || "") : "");
    const foundCand = candByRowIndex.get(rowIndex);

    if ((vStatus === "verified" || appliedScore) && !foundCand) {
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

    const savedExact = String(mRow.health_exact_name || "").trim();
    const savedPermit = String(mRow.permit_number || "").trim();
    const savedReg = vStatus === "deleted" ? "DELETE" : String(mRow.regulator || "").trim().toUpperCase();
    const isDone = Boolean(
      vStatus === "verified" ||
      vStatus === "gda_verified" ||
      vStatus === "deleted" ||
      appliedScore ||
      savedReg === "GDA" ||
      savedReg === "DELETE" ||
      grp?.reviewed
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
      search_keyword: String(mRow.search_keyword || "").trim(),
      orig_search_keyword: String(grp?.search_keyword || mRow.search_keyword || "").trim(),      
      city: curCity,
      county: mRow.county || "",
      address: curAddr,
      specialty: mRow.specialty || "",
      phone: mRow.phone || "",
      siblings,
      candidates: enrichedCandidates,
      saved_exact_name: savedExact,
      saved_permit_number: savedPermit,
      saved_regulator: savedReg,
      applied_score: appliedScore,
      reviewed: isDone,
      diag_action: diagByRow.get(rowIndex)?.action || "",
      diag_gda: diagByRow.get(rowIndex)?.gda || "",
      diag_text: diagByRow.get(rowIndex)?.text || "",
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

    // 1) 폐업/제외(DELETE) 영구 정리
    if (body.mode === "purge_deleted") {
      const records = readMasterJson();
      const isDeleted = (r: any) =>
        String(r.verification_status || "").trim().toLowerCase() === "deleted" ||
        String(r.regulator || "").trim().toUpperCase() === "DELETE";

      const toDelete = records.filter(isDeleted);
      if (toDelete.length === 0) {
        return NextResponse.json({ error: "영구 삭제할 폐업/제외(DELETE) 항목이 없습니다." }, { status: 400 });
      }

      const deletedIndices = new Set<number>(toDelete.map((r) => Number(r.master_index)));
      const keptRows = records.filter((r) => !isDeleted(r));
      writeMasterJson(keptRows);

      if (fs.existsSync(CAND_JSON)) {
        const oldCands: Record<string, any> = JSON.parse(fs.readFileSync(CAND_JSON, "utf-8"));
        const updatedCands: Record<string, any> = {};
        for (const [k, grp] of Object.entries(oldCands)) {
          if (!grp) continue;
          if (!deletedIndices.has(Number(grp.row_index))) {
            updatedCands[k] = grp;
          }
        }
        safeWriteJson(CAND_JSON, updatedCands);
      }

      execFileSync("python", [path.join(ROOT_DIR, "sync_all_restaurants.py"), "--sync-only"], {
        cwd: ROOT_DIR,
        timeout: 30000,
      });

      return NextResponse.json({
        ok: true,
        deleted: toDelete.length,
        message: `폐업/제외(DELETE) ${toDelete.length}곳을 master_restaurants.json 및 실서비스 JSON에서 영구 정리했습니다.`,
      });
    }

    // 2) 단일 업소 새 주소 기준 후보 재검색
    if (body.mode === "research") {
      const rowIndex = Number(body.row_index);
      const scriptPath = path.join(ROOT_DIR, "refresh_single_candidate.py");
      try {
        execFileSync("python", [scriptPath, String(rowIndex)], {
          cwd: ROOT_DIR,
          timeout: 180000,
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

    // 3) 단일 업소 즉시 점수 + 허가번호 반영
    if (body.mode === "apply_single") {
      const { key, row_index, edited_fields, exact_name, candidate } = body;
      const rowIndexNum = Number(row_index);
      const records = readMasterJson();

      let isGwinnett = false;
      let existingPermit = "";

      records.forEach((r, idx) => {
        const curIdx = Number(r.master_index || idx + 1);
        if (curIdx === rowIndexNum) {
          if (edited_fields) {
            if (edited_fields.ko_name !== undefined) r.ko_name = String(edited_fields.ko_name).trim();
            if (edited_fields.en_name !== undefined) r.en_name = String(edited_fields.en_name).trim();
            if (edited_fields.city !== undefined) r.city = String(edited_fields.city).trim();
            if (edited_fields.county !== undefined) r.county = String(edited_fields.county).trim();
            if (edited_fields.address !== undefined) r.address = String(edited_fields.address).trim();
            if (edited_fields.phone !== undefined) r.phone = String(edited_fields.phone).trim();
            if (edited_fields.specialty !== undefined) r.specialty = String(edited_fields.specialty).trim();
            if (edited_fields.search_keyword !== undefined) {
              r.search_keyword = String(edited_fields.search_keyword).trim();
            } else if (!r.search_keyword && edited_fields.en_name) {
              r.search_keyword = String(edited_fields.en_name).trim();
            }            
            const cityKey = String(r.city || "").trim().toLowerCase();
            if (!r.county && CITY_TO_COUNTY[cityKey]) {
              r.county = CITY_TO_COUNTY[cityKey];
            }
          }
          r.health_exact_name = String(exact_name || "").trim();
          if (candidate?.permit_number) {
            r.permit_number = String(candidate.permit_number).trim();
          }
          isGwinnett = String(r.county || "").trim().toLowerCase() === "gwinnett";
          r.regulator = isGwinnett ? "GNR" : "DPH";
          r.verification_status = "verified";
          r.has_unapproved_candidate = false;
          if (candidate?.score && candidate?.grade) {
            r.verified_score = `${candidate.score} / ${candidate.grade}`;
          }
          if (candidate?.inspection_date) {
            r.verified_date = String(candidate.inspection_date).trim();
          }
          existingPermit = String(r.permit_number || "").trim();
        }
      });

      writeMasterJson(records);

      const applyScript = path.join(ROOT_DIR, "apply_single_score.py");
      const scoreArgs = [
        applyScript,
        String(rowIndexNum),
        String(candidate?.score ?? ""),
        String(candidate?.grade ?? ""),
        String(candidate?.inspection_date ?? ""),
        String(candidate?.snippet ?? exact_name ?? ""),
      ];
      execFileSync("python", scoreArgs, { cwd: ROOT_DIR, timeout: 30000 });

      const collectedPermit = existingPermit;
      if (fs.existsSync(CAND_JSON)) {
        const candGroups = JSON.parse(fs.readFileSync(CAND_JSON, "utf-8"));
        if (key && candGroups[key]) {
          candGroups[key].reviewed = true;
          if (collectedPermit && Array.isArray(candGroups[key].candidates)) {
            candGroups[key].candidates = candGroups[key].candidates.map((c: any) =>
              c.raw_header === candidate?.raw_header ? { ...c, permit_number: collectedPermit } : c
            );
          }
          safeWriteJson(CAND_JSON, candGroups);
        }
      }

      const permitMsg = collectedPermit ? ` (Permit: ${collectedPermit})` : "";
      return NextResponse.json({
        ok: true,
        permit_number: collectedPermit,
        message: `#${rowIndexNum} 업소의 master_restaurants.json 및 실서비스 JSON 반영 완료${permitMsg}`,
      });
    }

    // 4) 개별 카드 단순 정보 저장 (텍스트 수정 / GDA / DELETE / 원본 복구)
    const decisions: any[] = body.decisions || [];
    if (decisions.length === 0) {
      return NextResponse.json({ error: "저장할 항목이 없습니다." }, { status: 400 });
    }

    const records = readMasterJson();
    const byIndex = new Map<number, any>();
    for (const d of decisions) {
      byIndex.set(Number(d.row_index), d);
    }

    records.forEach((r, idx) => {
      const rowIndex = Number(r.master_index || idx + 1);
      const d = byIndex.get(rowIndex);
      if (d) {

        if (d.edited_fields) {
          const ef = d.edited_fields;
          if (ef.ko_name !== undefined) r.ko_name = String(ef.ko_name).trim();
          if (ef.en_name !== undefined) r.en_name = String(ef.en_name).trim();
          if (ef.city !== undefined) r.city = String(ef.city).trim();
          if (ef.county !== undefined) r.county = String(ef.county).trim();
          if (ef.address !== undefined) r.address = String(ef.address).trim();
          if (ef.phone !== undefined) r.phone = String(ef.phone).trim();
          if (ef.specialty !== undefined) r.specialty = String(ef.specialty).trim();
          if (ef.search_keyword !== undefined) {
            r.search_keyword = String(ef.search_keyword).trim();
          } else if (!r.search_keyword && ef.en_name) {
            r.search_keyword = String(ef.en_name).trim();
          }   
        } 

        const isGwinnett = String(r.county || "").trim().toLowerCase() === "gwinnett";

        if (d.action === "reset") {
          r.regulator = isGwinnett ? "GNR" : "DPH";
          r.verification_status = "target";
          r.health_exact_name = "";
          r.permit_number = "";
          r.verified_score = "";
          r.verified_date = "";
        } else if (d.action === "gda") {
          r.regulator = "GDA";
          r.verification_status = "target";
          r.health_exact_name = "";
          r.permit_number = "";
        } else if (d.action === "delete") {
          r.regulator = "DELETE";
          r.verification_status = "deleted";
          r.health_exact_name = "";
          r.permit_number = "";
        } else if (d.action === "skip") {
          if (r.regulator === "GDA" || r.regulator === "DELETE" || r.verification_status === "deleted") {
            r.regulator = isGwinnett ? "GNR" : "DPH";
            r.verification_status = "target";
          }
        }
      }
    });

    writeMasterJson(records);

    if (fs.existsSync(CAND_JSON)) {
      const candGroups = JSON.parse(fs.readFileSync(CAND_JSON, "utf-8"));
      for (const d of decisions) {
        if (d.key && candGroups[d.key]) {
          candGroups[d.key].reviewed = d.action === "gda" || d.action === "delete";
        }
      }
      safeWriteJson(CAND_JSON, candGroups);
    }

    return NextResponse.json({
      ok: true,
      saved: decisions.length,
      message: "수정된 정보가 master_restaurants.json에 안전하게 저장되었습니다.",
    });
  } catch (err: any) {
    return NextResponse.json(
      { error: err?.message || "처리 중 오류가 발생했습니다." },
      { status: 500 }
    );
  }
}
