#!/usr/bin/env python3
"""独立 Telegram 日记投递器（脱敏版：目标 chat_id 与 Token 均从环境变量或本地配置读取）。"""

import datetime as dt
import json
import os
import sys
import tomllib
import urllib.request
from pathlib import Path

BASE = Path.home() / "xuxingjiu"
MB = BASE / "MaiBot"
DIARIES = MB / "data" / "plugins" / "org.orge-8.better-diary" / "diaries.json"
STATE = BASE / "diary_sent_state.json"
TG_CFG = MB / "plugins" / "exynos967_telegram-adapter" / "config.toml"


def load_token() -> str:
    env_tok = os.environ.get("TG_BOT_TOKEN", "").strip()
    if env_tok:
        return env_tok
    if TG_CFG.exists():
        cfg = tomllib.loads(TG_CFG.read_text(encoding="utf-8"))
        return str(cfg.get("telegram_bot", {}).get("token", "")).strip()
    return ""


def send_tg(token: str, chat_id: str, text: str) -> None:
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    chunks = [text[i:i + 3800] for i in range(0, len(text), 3800)] or [text]
    for chunk in chunks:
        payload = json.dumps({"chat_id": chat_id, "text": chunk}).encode("utf-8")
        req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            res = json.loads(resp.read().decode("utf-8"))
            if not res.get("ok"):
                raise RuntimeError(f"TG sendMessage failed: {res}")


def main() -> None:
    dry_run = "--dry-run" in sys.argv
    if not DIARIES.exists():
        print("[DIARY_PUSH] no diaries.json yet, skip")
        return
    data = json.loads(DIARIES.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not data:
        print("[DIARY_PUSH] empty diaries.json, skip")
        return
    state = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {"sent": []}
    sent = set(state.get("sent", []))
    today = dt.datetime.now().strftime("%Y-%m-%d")
    entry = data.get(today)
    if not isinstance(entry, dict):
        print(f"[DIARY_PUSH] no entry for {today}, skip")
        return
    if today in sent:
        print(f"[DIARY_PUSH] {today} already sent, skip")
        return
    content = str(entry.get("content") or entry.get("text") or "").strip()
    if not content:
        print(f"[DIARY_PUSH] {today} content empty, skip")
        return
    chat_id = os.environ.get("DIARY_CHAT_ID", "").strip()
    if not chat_id:
        raise RuntimeError("missing DIARY_CHAT_ID env var")
    msg = f"【日记 · {today}】\n\n{content}"
    if dry_run:
        print(f"[DIARY_PUSH DRY-RUN] would send {today} ({len(msg)} chars) to <DIARY_CHAT_ID>")
        return
    token = load_token()
    if not token:
        raise RuntimeError("missing TG_BOT_TOKEN")
    send_tg(token, chat_id, msg)
    sent.add(today)
    STATE.write_text(json.dumps({"sent": sorted(sent)}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[DIARY_PUSH OK] sent {today} ({len(msg)} chars)")


if __name__ == "__main__":
    main()
