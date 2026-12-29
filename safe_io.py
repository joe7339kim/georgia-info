import csv
from datetime import datetime
import glob
import json
import os
import shutil

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BACKUP_DIR = os.path.join(BASE_DIR, "raw_data", "_backups")
MAX_BACKUPS_PER_FILE = 15


def backup_file(filepath):
    """파일이 존재하면 수정 직전에 raw_data/_backups/ 아래 타임스탬프 백업본 생성"""
    if not filepath or not os.path.exists(filepath):
        return None
    os.makedirs(BACKUP_DIR, exist_ok=True)
    base_name = os.path.basename(filepath)
    stem, ext = os.path.splitext(base_name)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:18]
    bak_path = os.path.join(BACKUP_DIR, f"{stem}_{ts}{ext}")
    shutil.copy2(filepath, bak_path)

    pattern = os.path.join(BACKUP_DIR, f"{stem}_*{ext}")
    existing = sorted(glob.glob(pattern))
    if len(existing) > MAX_BACKUPS_PER_FILE:
        for old_f in existing[:-MAX_BACKUPS_PER_FILE]:
            try:
                os.remove(old_f)
            except OSError:
                pass
    return bak_path


def safe_write_json(filepath, data):
    """기존 파일 백업 후 임시 파일(.tmp)을 거쳐 원자적(atomic) JSON 저장"""
    os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
    backup_file(filepath)
    tmp_path = f"{filepath}.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp_path, filepath)


def safe_write_csv(filepath, fieldnames, rows, encoding="utf-8-sig"):
    """기존 파일 백업 후 임시 파일(.tmp)을 거쳐 원자적(atomic) CSV 저장"""
    os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
    backup_file(filepath)
    tmp_path = f"{filepath}.tmp"
    with open(tmp_path, "w", encoding=encoding, newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    os.replace(tmp_path, filepath)
