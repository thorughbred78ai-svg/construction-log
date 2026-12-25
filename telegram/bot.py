#!/usr/bin/env python3
"""Telegram query/push example for construction-log.

Standard library only, read-only queries against the local API. The bot
token is read from the environment and is never stored in this repository.
Only chat IDs listed in TELEGRAM_ALLOWED_CHAT_IDS may query or subscribe;
unauthorized chats can only use /id.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

API_BASE = os.environ.get("CONSTRUCTION_LOG_API_BASE", "http://127.0.0.1:8892").rstrip("/")
STATE_PATH = Path(os.environ.get("TELEGRAM_STATE_PATH", "telegram_subscriptions.json"))
PUSH_INTERVAL_SECS = int(os.environ.get("TELEGRAM_PUSH_INTERVAL_SECS", "1800"))
MAX_MESSAGE = 3900
PUSH_HEADING = "🔔 新施工日誌"

HELP = """施工日誌查詢 / Construction log
/status - 健康檢查與日誌概況
/logs [筆數] - 已存日誌日期（新到舊）
/log YYYY-MM-DD - 單日摘要（工程、項目數）
/latest - 最新一日摘要
/subscribe [關鍵字] - 訂閱新日誌推播
/unsubscribe、/subscriptions - 取消／查看訂閱
/id - 顯示 chat id（設定白名單用）
也可直接輸入：狀態、日誌、最新
唯讀查詢，不經 Telegram 寫入或刪除。"""


def allowed_chat_ids() -> set[str]:
    raw = os.environ.get("TELEGRAM_ALLOWED_CHAT_IDS", "")
    return {part.strip() for part in raw.split(",") if part.strip()}


def is_authorized(chat_id: Any) -> bool:
    return str(chat_id) in allowed_chat_ids()


def api_get(path: str, params: dict[str, Any] | None = None) -> Any:
    url = API_BASE + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = resp.read().decode("utf-8")
    try:
        return json.loads(body)
    except json.JSONDecodeError:
        return body.strip()


def clip(text: str) -> str:
    return text if len(text) <= MAX_MESSAGE else text[: MAX_MESSAGE - 20] + "\n…（已截斷）"


def item_id(item: dict[str, Any]) -> str:
    if item.get("_push_id"):
        return str(item["_push_id"])
    if item.get("id") is not None:
        return str(item["id"])
    raw = json.dumps(item, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def load_state() -> dict[str, Any]:
    if not STATE_PATH.exists():
        return {"subscriptions": {}}
    try:
        data = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"subscriptions": {}}
    if not isinstance(data.get("subscriptions"), dict):
        data["subscriptions"] = {}
    return data


def save_state(state: dict[str, Any]) -> None:
    tmp = STATE_PATH.with_suffix(STATE_PATH.suffix + ".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(STATE_PATH)


def subscribe(chat_id: Any, keyword: str, state: dict[str, Any]) -> str:
    items = matching_items(keyword)
    state["subscriptions"][str(chat_id)] = {
        "keyword": keyword,
        "seen_ids": [item_id(item) for item in items],
    }
    save_state(state)
    scope = keyword or "全部"
    return f"已訂閱「{scope}」推播（目前 {len(items)} 筆作為基準，不補推舊資料）。"


def new_push_messages(state: dict[str, Any]) -> list[tuple[str, str]]:
    """Return (chat_id, text) for newly seen items; updates state (dedup)."""
    messages: list[tuple[str, str]] = []
    changed = False
    for chat_id, sub in list(state.get("subscriptions", {}).items()):
        keyword = str(sub.get("keyword") or "")
        items = matching_items(keyword)
        seen = set(sub.get("seen_ids") or [])
        fresh = [item for item in items if item_id(item) not in seen]
        if fresh:
            messages.append((chat_id, format_push(fresh, keyword)))
        sub["seen_ids"] = [item_id(item) for item in items]
        changed = True
    if changed:
        save_state(state)
    return messages


def handle_text(chat_id: Any, text: str, state: dict[str, Any]) -> str:
    text = (text or "").strip()
    if text in {"/id", "id"}:
        return f"chat id: {chat_id}\n請將此值加入 TELEGRAM_ALLOWED_CHAT_IDS 後重新啟動。"
    if not is_authorized(chat_id):
        return "未授權的 chat。請先傳 /id，並由管理者加入白名單。"
    if text in ALIASES:
        text = ALIASES[text]
    parts = text.split(maxsplit=1)
    command = parts[0].split("@", 1)[0].lower() if parts else ""
    arg = parts[1].strip() if len(parts) > 1 else ""
    try:
        if command in {"/start", "/help"}:
            return HELP
        if command == "/subscribe":
            return subscribe(chat_id, arg, state)
        if command == "/unsubscribe":
            existed = state["subscriptions"].pop(str(chat_id), None) is not None
            save_state(state)
            return "已取消訂閱。" if existed else "目前沒有訂閱。"
        if command == "/subscriptions":
            sub = state["subscriptions"].get(str(chat_id))
            return f"目前訂閱：{sub.get('keyword') or '全部'}" if sub else "目前沒有訂閱。"
        result = handle_command(command, arg)
        if result is not None:
            return result
    except Exception as exc:  # keep bot alive; never echo token-bearing URLs
        return f"查詢失敗：{type(exc).__name__}。請確認本機平台已啟動（{API_BASE}）。"
    return HELP


class Telegram:
    def __init__(self, token: str):
        self.base = f"https://api.telegram.org/bot{token}"

    def call(self, method: str, payload: dict[str, Any]) -> dict[str, Any]:
        req = urllib.request.Request(
            f"{self.base}/{method}",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=40) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def send(self, chat_id: Any, text: str) -> None:
        self.call("sendMessage", {"chat_id": chat_id, "text": clip(text),
                                  "disable_web_page_preview": True})


def run_bot() -> int:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    if not token:
        print("TELEGRAM_BOT_TOKEN is required", file=sys.stderr)
        return 2
    if not allowed_chat_ids():
        print("TELEGRAM_ALLOWED_CHAT_IDS is empty; only /id will answer", file=sys.stderr)
    tg = Telegram(token)
    state = load_state()
    offset = 0
    next_push = time.monotonic() + PUSH_INTERVAL_SECS
    while True:
        try:
            data = tg.call("getUpdates", {"offset": offset, "timeout": 5})
            for update in data.get("result", []):
                offset = max(offset, int(update.get("update_id", 0)) + 1)
                message = update.get("message") or {}
                chat_id = (message.get("chat") or {}).get("id")
                if chat_id is not None and message.get("text"):
                    tg.send(chat_id, handle_text(chat_id, message["text"], state))
            if time.monotonic() >= next_push:
                for chat_id, text in new_push_messages(state):
                    if is_authorized(chat_id):
                        tg.send(chat_id, text)
                next_push = time.monotonic() + PUSH_INTERVAL_SECS
        except KeyboardInterrupt:
            return 0
        except Exception as exc:
            print(f"polling error: {type(exc).__name__}", file=sys.stderr)
            time.sleep(5)

ALIASES = {"狀態": "/status", "日誌": "/logs", "最新": "/latest"}


def log_dates() -> list[str]:
    data = api_get("/api/logs")
    dates = data.get("dates", []) if isinstance(data, dict) else []
    return sorted(str(d) for d in dates)


def log_entry(date: str) -> dict[str, Any]:
    key = urllib.parse.quote(f"siteLog:entry:{date}", safe="")
    data = api_get(f"/api/storage/{key}")
    value = data.get("value", "") if isinstance(data, dict) else ""
    try:
        parsed = json.loads(value) if isinstance(value, str) else value
    except json.JSONDecodeError:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def count_of(entry: dict[str, Any], key: str) -> int:
    value = entry.get(key)
    return len(value) if isinstance(value, list) else 0


def format_entry(date: str, entry: dict[str, Any]) -> str:
    if not entry:
        return f"📓 {date}：查無內容或格式無法解析。"
    lines = [f"📓 施工日誌 {entry.get('date', date)}"]
    if entry.get("projectName"):
        lines.append(f"工程：{entry['projectName']}")
    if entry.get("weather"):
        lines.append(f"天氣：{entry['weather']}")
    lines.append(
        f"施工項目 {count_of(entry, 'items')}｜材料 {count_of(entry, 'materials')}｜"
        f"人員機具 {count_of(entry, 'labor')}｜試驗 {count_of(entry, 'testRecords')}｜"
        f"重要事項 {count_of(entry, 'importantNoteItems')}")
    return "\n".join(lines)


def format_dates(dates: list[str], limit: int = 10) -> str:
    if not dates:
        return "📓 尚無施工日誌。"
    shown = list(reversed(dates))[:limit]
    return f"📓 施工日誌（共 {len(dates)} 天，顯示 {len(shown)} 天）\n" + "\n".join(f"• {d}" for d in shown)


def matching_items(keyword: str = "") -> list[dict[str, Any]]:
    out = []
    for date in log_dates():
        if keyword and keyword not in date:
            entry = log_entry(date)
            if keyword not in str(entry.get("projectName", "")):
                continue
        out.append({"id": date, "date": date})
    return out


def format_push(items: list[dict[str, Any]], keyword: str) -> str:
    body = "\n".join(f"• {i['date']}" for i in items[:10])
    return clip(f"{PUSH_HEADING}（{keyword or '全部'}，共 {len(items)} 天）\n{body}\n用 /log 日期 看摘要。")


def handle_command(command: str, arg: str) -> str | None:
    if command == "/status":
        health = api_get("/api/health")
        dates = log_dates()
        ok = isinstance(health, dict) and health.get("ok")
        latest = dates[-1] if dates else "無"
        return f"{'✅' if ok else '⚠️'} construction-log\n日誌天數：{len(dates)}｜最新：{latest}"
    if command == "/logs":
        limit = int(arg) if arg.isdigit() else 10
        return format_dates(log_dates(), max(1, min(limit, 30)))
    if command == "/latest":
        dates = log_dates()
        return format_entry(dates[-1], log_entry(dates[-1])) if dates else "📓 尚無施工日誌。"
    if command == "/log":
        if len(arg) != 10:
            return "用法：/log 2026-12-25"
        return format_entry(arg, log_entry(arg))
    return None


def self_test() -> int:
    os.environ["TELEGRAM_ALLOWED_CHAT_IDS"] = "123"
    state: dict[str, Any] = {"subscriptions": {}}
    assert "未授權" in handle_text(999, "/status", state)
    assert "123" in handle_text(123, "/id", state)
    text = format_entry("2026-12-25", {"date": "2026-12-25", "projectName": "示範工程", "items": [1, 2]})
    assert "示範工程" in text and "施工項目 2" in text
    assert "共 2 天" in format_dates(["2026-12-24", "2026-12-25"])
    print("self-test ok")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true", help="offline logic test")
    parser.add_argument("--dry-run", action="store_true",
                        help="query local API and print, no Telegram")
    args = parser.parse_args()
    if args.self_test:
        return self_test()
    if args.dry_run:
        print(handle_command("/status", "") or HELP)
        return 0
    return run_bot()


if __name__ == "__main__":
    raise SystemExit(main())
