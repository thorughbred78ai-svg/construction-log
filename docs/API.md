# API — construction-log

Base: `http://127.0.0.1:8892`（`PORT` 可改）。無驗證，僅本機。No auth; localhost only.

| Method | Path | Request | Response |
|---|---|---|---|
| GET | `/` | — | 前端頁面 HTML |
| GET | `/api/health` | — | `{"ok":true}` |
| GET | `/api/logs` | — | `{"dates":["2026-12-25"]}`（排序後日期） |
| GET | `/api/storage/{key}` | key 需 URL-encode | `{"value":"..."}`；404 `{"error":"not found"}`；非法 key 400 |
| PUT | `/api/storage/{key}` | `{"value":"<string>"}` | `{"ok":true}`；驗證失敗 400 |
| DELETE | `/api/storage/{key}` | — | `{"ok":true}`；不存在 404 |

合法 key（其餘拒絕，防路徑穿越）：
- `siteLog:index` — value 為日期字串 JSON 陣列，如 `"[\"2026-12-25\"]"`
- `siteLog:lastOpen` — value 為 `YYYY-MM-DD`
- `siteLog:entry:YYYY-MM-DD` — value 為 JSON 字串，物件 `date` 欄位須等於 key 日期

範例 Example:
```bash
curl -X PUT http://127.0.0.1:8892/api/storage/siteLog%3Aentry%3A2026-12-25 \
  -H 'Content-Type: application/json' \
  -d '{"value":"{\"date\":\"2026-12-25\",\"weather\":\"晴\"}"}'
```
單筆上限 5 MiB。寫入為原子寫入（暫存檔 rename）至 `DATA_DIR`（預設 `data/`）。
