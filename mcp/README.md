# MCP — construction-log

本專案未內建 MCP server。AI agent 目前以 `SKILL.md` + REST API（`docs/API.md`）調用。
No built-in MCP server; use SKILL.md + REST API, or map endpoints with a generic HTTP-to-MCP wrapper (example below, not shipped/tested with this project).

建議 tool 映射 Suggested mapping:
- `construction_log_health` → GET `/api/health`
- `construction_log_list_dates` → GET `/api/logs`
- `construction_log_get_entry(date)` → GET `/api/storage/siteLog%3Aentry%3A{date}`
- `construction_log_put_entry(date, value)` → PUT 同上（寫入前需使用者確認）
- `construction_log_delete_entry(date)` → DELETE 同上（需使用者確認）

Wrapper 設定範例（依所用 wrapper 文件調整）：
```json
{"mcpServers":{"construction-log":{"command":"<http-to-mcp-wrapper>","args":["--base-url","http://127.0.0.1:8892"]}}}
```
服務僅綁 127.0.0.1 且無登入，勿將 wrapper 對外暴露。
