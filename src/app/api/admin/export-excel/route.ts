import { NextResponse } from "next/server";
import fs from "fs";
import path from "path";
import { execFileSync } from "child_process";

const RAW_DATA_DIR = path.join(process.cwd(), "raw_data");
const SCRIPT_PATH = path.join(process.cwd(), "export_restaurants_excel.py");

function getXlsxMtimes(): Map<string, number> {
  const map = new Map<string, number>();
  if (!fs.existsSync(RAW_DATA_DIR)) return map;
  for (const name of fs.readdirSync(RAW_DATA_DIR)) {
    if (name.endsWith(".xlsx") && !name.startsWith("~$")) {
      const full = path.join(RAW_DATA_DIR, name);
      map.set(full, fs.statSync(full).mtimeMs);
    }
  }
  return map;
}

export async function GET() {
  if (process.env.NODE_ENV !== "development") {
    return NextResponse.json({ error: "로컬 개발 환경에서만 사용할 수 있습니다." }, { status: 403 });
  }

  try {
    if (!fs.existsSync(SCRIPT_PATH)) {
      return NextResponse.json({ error: "export_restaurants_excel.py 파일을 찾을 수 없습니다." }, { status: 404 });
    }

    const before = getXlsxMtimes();

    const stdout = execFileSync("python", [SCRIPT_PATH], {
      cwd: process.cwd(),
      timeout: 30000,
      encoding: "utf-8",
    });

    const after = getXlsxMtimes();
    let targetPath = "";
    let latestMtime = 0;

    for (const [full, mtime] of after.entries()) {
      const prev = before.get(full) || 0;
      if (mtime > prev && mtime > latestMtime) {
        latestMtime = mtime;
        targetPath = full;
      }
    }

    if (!targetPath) {
      for (const [full, mtime] of after.entries()) {
        if (mtime > latestMtime) {
          latestMtime = mtime;
          targetPath = full;
        }
      }
    }

    if (!targetPath || !fs.existsSync(targetPath)) {
      return NextResponse.json(
        { error: `엑셀 파일이 생성되지 않았습니다. (출력: ${String(stdout || "").trim() || "없음"})` },
        { status: 500 }
      );
    }

    const fileBuffer = fs.readFileSync(targetPath);
    const filename = path.basename(targetPath);

    return new NextResponse(fileBuffer, {
      status: 200,
      headers: {
        "Content-Type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "Content-Disposition": `attachment; filename="${filename}"`,
      },
    });
  } catch (err: any) {
    return NextResponse.json(
      { error: err?.message || "엑셀 생성 중 오류가 발생했습니다." },
      { status: 500 }
    );
  }
}
