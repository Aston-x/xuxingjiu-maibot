#!/usr/bin/env python3
"""一致性热备脚本（SQLite backup API + 配置打包，默认保留 14 天）。"""

import datetime as dt
import shutil
import sqlite3
import tarfile
import tempfile
from pathlib import Path

BASE = Path.home() / "xuxingjiu"
MB = BASE / "MaiBot"
BK_DIR = BASE / "backups"
KEEP_DAYS = 14


def backup_sqlite(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(f"file:{src}?mode=ro", uri=True) as sconn:
        with sqlite3.connect(dst) as dconn:
            sconn.backup(dconn)


def main() -> None:
    BK_DIR.mkdir(parents=True, exist_ok=True)
    ts = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d_%H%M%S")
    out_tar = BK_DIR / f"xxj_backup_{ts}.tar.gz"
    with tempfile.TemporaryDirectory(prefix="xxj_bk_") as td:
        stage = Path(td)
        db_count = 0
        data_dir = MB / "data"
        if data_dir.exists():
            for db in sorted(data_dir.rglob("*")):
                if db.is_file() and db.suffix.lower() in (".db", ".sqlite", ".sqlite3"):
                    rel = db.relative_to(MB)
                    backup_sqlite(db, stage / rel)
                    db_count += 1
        cfg_dir = MB / "config"
        if cfg_dir.exists():
            for f in sorted(cfg_dir.glob("*.toml")):
                dst = stage / f.relative_to(MB)
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, dst)
        for f in sorted((MB / "plugins").glob("*/config.toml")):
            dst = stage / f.relative_to(MB)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dst)
        with tarfile.open(out_tar, "w:gz") as tf:
            tf.add(stage, arcname=".")
    out_tar.chmod(0o600)
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=KEEP_DAYS)
    removed = 0
    for old in sorted(BK_DIR.glob("xxj_backup_*.tar.gz")):
        mtime = dt.datetime.fromtimestamp(old.stat().st_mtime, tz=dt.timezone.utc)
        if mtime < cutoff:
            old.unlink()
            removed += 1
    print(f"[BACKUP_OK] {out_tar.name} size={out_tar.stat().st_size} dbs={db_count} removed={removed}")


if __name__ == "__main__":
    main()
