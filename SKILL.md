---
name: construction-log
description: 施工日誌 Construction Log — read/write daily construction logs via local REST API. Use when asked to query, create, update or delete construction daily log entries, or check log dates. 查詢/新增/更新/刪除施工日誌時使用。
---

# 施工日誌 Construction Log

本機 Rust axum 服務（127.0.0.1:8892，socket activation、閒置 600 秒自動停），前端計算與表單在瀏覽器，後端僅 key-value 持久化。MIT，創作者 HHHuang。
Local Rust service; backend is key-value persistence only, UI logic runs in the browser.

## 啟動 Start
```bash
cargo build --release && ./target/release/construction-log
# or download the v1.0.0 Release binary; PORT / DATA_DIR / IDLE_TIMEOUT_SECS env vars supported
curl http://127.0.0.1:8892/api/health
```

## API（詳見 docs/API.md）
| Method | Path | 說明 |
|---|---|---|
| GET | `/api/health` | `{"ok":true}` |
| GET | `/api/logs` | 已存日誌日期清單 `{"dates":[...]}` |
| GET | `/api/storage/{key}` | 讀取；key 僅 `siteLog:index`、`siteLog:lastOpen`、`siteLog:entry:YYYY-MM-DD`（URL-encode 冒號） |
| PUT | `/api/storage/{key}` | 寫入 `{"value":"<string>"}`；entry value 為 JSON 字串且 `date` 須與 key 日期一致 |
| DELETE | `/api/storage/{key}` | 刪除該 key |

```bash
curl http://127.0.0.1:8892/api/logs
curl http://127.0.0.1:8892/api/storage/siteLog%3Aentry%3A2026-12-25
```

## 限制與安全 Limits & safety
- 僅綁 127.0.0.1、無登入驗證；寫入/刪除前應取得使用者確認，勿對外暴露。
- 單筆 value 上限 5 MiB；非法 key 回 400、不存在回 404。
- 日誌可能含人員/簽名等資料，勿將內容外傳或貼至公開處。
- No built-in MCP server; see `mcp/README.md` for wrapper mapping.
