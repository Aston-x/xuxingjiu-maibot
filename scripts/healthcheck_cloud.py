#!/usr/bin/env python3
"""云端精简栈健康探针（6 项：服务状态 / 回环端口 / 磁盘 / SQLite / 近期错误 / TG 轮询）。"""

import shutil
import socket
import sqlite3
import subprocess
import sys
from pathlib import Path

MB = Path.home() / "xuxingjiu" / "MaiBot"
ok = True


def check(label: str, cond: bool, detail: str) -> None:
    global ok
    print(f"[{'OK' if cond else 'FAIL'}] {label}: {detail}")
    if not cond:
        ok = False


p = subprocess.run(["systemctl", "is-active", "xuxingjiu.service"], capture_output=True, text=True)
check("service", p.stdout.strip() == "active", p.stdout.strip())

with socket.socket() as s:
    s.settimeout(2)
    port_ok = s.connect_ex(("127.0.0.1", 8001)) == 0
check("port_8001", port_ok, "127.0.0.1:8001")

free_gb = shutil.disk_usage("/").free / (1024 ** 3)
check("disk_free", free_gb > 2.0, f"{free_gb:.1f} GB")

mf_db = MB / "data" / "plugins" / "memfade.memory" / "memfade.db"
if mf_db.exists():
    with sqlite3.connect(f"file:{mf_db}?mode=ro", uri=True) as conn:
        res = conn.execute("PRAGMA quick_check").fetchone()[0]
    check("memfade_db", res == "ok", res)
else:
    check("memfade_db", False, "missing")

j = subprocess.run(
    ["journalctl", "-u", "xuxingjiu.service", "--since", "5 minutes ago", "--no-pager"],
    capture_output=True, text=True, errors="replace",
)
err_cnt = sum(1 for ln in j.stdout.splitlines() if ("[ERROR]" in ln or "Traceback" in ln or "注册失败" in ln))
check("recent_errors", err_cnt == 0, f"{err_cnt} errors in 5m")

tg_ok = ("Telegram 适配器开始轮询" in j.stdout) or (
    subprocess.run(
        ["journalctl", "-u", "xuxingjiu.service", "-n", "120", "--no-pager"],
        capture_output=True, text=True, errors="replace",
    ).stdout.find("Telegram 适配器开始轮询") >= 0
)
check("tg_polling", tg_ok, "started")

sys.exit(0 if ok else 1)
