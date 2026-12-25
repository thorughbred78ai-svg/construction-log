# Telegram 查詢與推播範例 / Telegram query & push example

以 Python 標準函式庫（免安裝套件）串接本機 `construction-log` REST API（`http://127.0.0.1:8892`），提供 Telegram 指令查詢與訂閱推播。僅回日期與摘要計數，不整段轉傳日誌內容；寫入／刪除請用網頁介面。

A standard-library-only Python example that connects this platform's local REST API (`http://127.0.0.1:8892`) to Telegram for command queries and subscription pushes. Only dates and summary counts are returned, never the full log body; use the web UI to write or delete.

## 安全 / Security

- Bot token 只從環境變數 `TELEGRAM_BOT_TOKEN` 讀取，**不要寫入 repo、不要貼到公開聊天室**。
- 只有 `TELEGRAM_ALLOWED_CHAT_IDS` 白名單內的 chat 可查詢與訂閱；未授權者僅能用 `/id` 取得自己的 chat id。
- 訂閱狀態存於本機 `telegram_subscriptions.json`（已列入 `telegram/.gitignore`），不含 token。
- 本範例僅做唯讀查詢，不經 Telegram 寫入或刪除資料。

The token is read only from `TELEGRAM_BOT_TOKEN`; never commit it. Only allow-listed chat IDs can query or subscribe; others can only use `/id`. Queries are read-only.

## 啟動 / Run

先啟動平台（`http://127.0.0.1:8892`），向 BotFather 建立自己的 bot，然後：

```bash
export TELEGRAM_BOT_TOKEN=<your-botfather-token>  # 勿寫入 repo
export TELEGRAM_ALLOWED_CHAT_IDS=<your-chat-id>  # 多個以逗號分隔
python3 telegram/bot.py
```

不知道 chat id 時，先只設 token 啟動，對 bot 傳 `/id`，再把回覆值加入白名單並重新啟動。

可選環境變數：`CONSTRUCTION_LOG_API_BASE`（預設 `http://127.0.0.1:8892`）、`TELEGRAM_PUSH_INTERVAL_SECS`（推播檢查間隔，預設 1800 秒）、`TELEGRAM_STATE_PATH`。

## 指令 / Commands

| 指令 | 說明 |
|---|---|
| `/status` | 健康檢查與日誌概況 |
| `/logs [筆數]` | 已存日誌日期（新到舊） |
| `/log YYYY-MM-DD` | 單日摘要 |
| `/latest` | 最新一日摘要 |
| `/subscribe [關鍵字]` | 訂閱新日誌推播（不補推舊日誌） |
| `/unsubscribe、/subscriptions` | 取消／查看訂閱 |
| `/id` | 顯示 chat id |

## 測試 / Test

```bash
python3 telegram/bot.py --self-test          # 離線邏輯測試
python3 -m unittest discover -s telegram -v  # 單元測試（含 mock 推播去重）
python3 telegram/bot.py --dry-run            # 查詢本機 API 並印出，不連 Telegram
```

## 限制 / Limitations

- 範例採 long polling、單機 JSON 狀態，適合個人／小規模使用；多人正式服務請改 webhook、資料庫與權限控管。
- 推播以資料 id（或 key＋雜湊）去重，訂閱當下資料為基準、不補推舊資料；平台未啟動時不會推播。
- 僅回日期與摘要計數，不整段轉傳日誌內容；寫入／刪除請用網頁介面。
