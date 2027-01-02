# Taiwan Construction Log — Daily logs with signatures and PDF export

> **Maintenance status: frozen / 維護狀態：凍結。** No new features; security/dependency fixes only. For active development see [taiwan-qc-platform](https://github.com/thorughbred78ai-svg/taiwan-qc-platform) (Taiwan QC / PCCES platform). 本專案已凍結新功能，僅修安全與依賴問題；現役開發請見 [taiwan-qc-platform](https://github.com/thorughbred78ai-svg/taiwan-qc-platform)。


> **Pain point:** Daily construction logs are still paper-first. This digitizes logs, signatures and PDF/CSV export for Taiwan public works.

[English](#english) | [繁體中文](#zh-tw)

**One-line install:** `git clone https://github.com/thorughbred78ai-svg/construction-log && cd construction-log && cargo run --release → http://127.0.0.1:8892`

![screenshot](docs/screenshot.png)

**Ecosystem:** [Taiwan GIS AI](https://github.com/thorughbred78ai-svg/taiwan-gis-ai) · [Gov Data MCP](https://github.com/thorughbred78ai-svg/taiwan-gov-data-mcp) · [Showcase](https://thorughbred78ai-svg.github.io/)

---

<a id="zh-tw"></a>

# 施工日誌（Construction Log）

[繁體中文](#繁體中文) | [English](#english)

## 繁體中文

[![License: MIT OR Apache-2.0](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Release](https://img.shields.io/github/v/release/thorughbred78ai-svg/construction-log)](https://github.com/thorughbred78ai-svg/construction-log/releases)
[![Rust](https://img.shields.io/badge/Rust-axum-orange?logo=rust)](https://www.rust-lang.org/)

![施工日誌主畫面 / Screenshot](docs/screenshot.png)

**快速啟動 / Quick start**（Linux x86_64 預編譯版 / prebuilt binary）：

```bash
curl -L https://github.com/thorughbred78ai-svg/construction-log/releases/download/v1.0.0/construction-log-v1.0.0-linux-x86_64.tar.gz | tar xz && ./construction-log
# 開啟 http://127.0.0.1:8892  (open in browser; PORT env var to change)
```

或由原始碼建置 / Or build from source: `cargo run --release`



公共工程「施工日誌」填寫工具的 Rust 服務版：單一 axum binary 內嵌前端頁面，
日誌資料由後端持久化儲存，取代原單檔 HTML 的瀏覽器儲存。

**創作者：HHHuang**，MIT OR Apache-2.0 雙授權（見 [LICENSE](LICENSE)）。

頁首機關標誌圖已移除，僅保留文字標題。

## 語言切換

頁首有 **繁中 / EN** 按鈕，可即時切換繁體中文/English：介面字串（標題/章節/標籤/按鈕/天氣與有無選項/placeholder/tooltip/提示訊息/必填驗證，以及第一聯、第二聯列印表單與 CSV、文字摘要匯出的標籤）雙語，動態新增的列與切換日期後重繪的表單即時翻譯，偏好存 localStorage（`construction-log-lang`）。儲存資料不變：使用者輸入的內容、檔名與 API 儲存值維持原文，天氣選項顯示英譯但存入的仍是原值（晴/陰/雨）；英文模式下，使用者文字中的已知介面詞彙可能以字典翻譯顯示於匯出標籤/摘要中，但存檔內容不變。官方表單註文英譯僅供理解，正式填報仍以中文原文為準。

## 功能

- 依日期建立/切換施工日誌，自動儲存（700ms debounce），重開自動還原上次開啟日期
- 基本資料：工程名稱、契約編號、天氣（上/下午）、核定/累計/剩餘/展延工期、
  開工/竣工日期、預定/實際進度（工期與進度自動推算）
- 一、施工項目執行概況（契約數量/今日完成/累計完成，超量檢核）
- 二、工地材料管理；三、工地人員及機具管理；四、專業工程技術士設置
- 五、職安衛督導與工地行政（三態勾選）；六、施工取樣試驗紀錄
- 七、通知協力廠商辦理事項；八、重要事項記錄；自訂欄位
- 第二聯「完成工程詳細表」；填表人手寫簽名（雙聯）
- 匯出 PDF / CSV / JSON 全量備份；匯入 JSON 備份還原
- 分享：文字摘要（LINE）、PDF、CSV（Web Share / 下載）

## 架構

```
瀏覽器 ── GET / ──────────────► axum 內嵌 index.html（include_str!）
        ── /api/storage/{key} ─► key-value 持久化（白名單 key、原子寫入）
        ── /api/logs ─────────► 已存日誌日期清單
```

- 後端：Rust + axum + tokio，綁 `127.0.0.1:8892`（`PORT` 環境變數可改）
- 前端：原單檔 HTML，`window.storage` 以 shim 改走後端 API；PDF 產生用
  jsPDF + html2canvas（CDN，離線時匯出 PDF 不可用，填寫/儲存不受影響）
- 資料：`data/logs/YYYY-MM-DD.json`（每日一檔）、`data/index.json`、
  `data/lastOpen.txt`；`DATA_DIR` 環境變數可改資料目錄
- 安全：key 白名單（僅 `siteLog:index`、`siteLog:lastOpen`、
  `siteLog:entry:YYYY-MM-DD`），防路徑穿越；單筆上限 5MB；寫入前驗證
  JSON 與日期一致性

## 建置與執行

```bash
cargo build --release
./target/release/construction-log        # http://127.0.0.1:8892
PORT=9000 DATA_DIR=/path/to/data ./target/release/construction-log
```

systemd user service 範例：

```ini
[Unit]
Description=Construction log (Rust)
After=network.target

[Service]
WorkingDirectory=%h/projects/construction-log
ExecStart=%h/projects/construction-log/target/release/construction-log
Environment=PORT=8892
Environment=IDLE_TIMEOUT_SECS=600
Restart=on-failure
RestartSec=5

[Install]
WantedBy=default.target
```

## API

| 方法 | 路徑 | 說明 |
|---|---|---|
| GET | `/` | 前端頁面 |
| GET | `/api/health` | 健康檢查 |
| GET | `/api/logs` | 已存日誌日期清單 `{"dates":[...]}` |
| GET | `/api/storage/{key}` | 讀取（key 需 URL-encode） |
| PUT | `/api/storage/{key}` | 寫入 `{"value":"..."}` |
| DELETE | `/api/storage/{key}` | 刪除 |

## systemd socket activation（閒置自動停）

程式支援 systemd socket activation（無額外依賴）：由 `construction-log.socket`
常駐監聽 `127.0.0.1:8892`，第一個連線進來才喚醒 `construction-log.service`
（systemd 以 fd 3 傳入 listening socket，程式偵測 `LISTEN_FDS` 後接手）；
閒置超過 `IDLE_TIMEOUT_SECS` 秒（service 預設 600，設 0 停用）程式自行
以 exit 0 結束（`Restart=on-failure` 不會重啟），socket 仍在，下次連線
再喚醒。直接執行 binary（無 `LISTEN_FDS`）則照常自行 bind。

unit 範例在 [`systemd/`](systemd/)：

```bash
cp systemd/construction-log.service systemd/construction-log.socket ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user disable --now construction-log.service   # service 不要 enable
systemctl --user enable --now construction-log.socket     # 只 enable socket
curl http://127.0.0.1:8892/                   # 首次連線喚醒
```

## 限制

- 僅綁本機 127.0.0.1，無帳號驗證；對外提供服務前請自行加反向代理與驗證
- jsPDF/html2canvas 走 CDN；離線環境 PDF 匯出不可用
- 資料為本機檔案，請自行備份 `data/` 目錄

## 記憶體分配器

全域分配器採 [mimalloc](https://github.com/microsoft/mimalloc)（feature `mimalloc`，預設啟用）；以 `cargo build --release --no-default-features` 可改回系統分配器。小型服務建議設定環境變數 `MIMALLOC_ARENA_EAGER_COMMIT=0` 降低閒置 RSS。

## Telegram 查詢與推播範例

Telegram 查詢與推播範例：[`telegram/`](telegram/) 內含 Python 標準函式庫 bot（指令查詢＋`/subscribe` 訂閱推播去重），token 只走環境變數、chat id 白名單，詳見 [telegram/README.md](telegram/README.md)。

## English

[![License: MIT OR Apache-2.0](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Release](https://img.shields.io/github/v/release/thorughbred78ai-svg/construction-log)](https://github.com/thorughbred78ai-svg/construction-log/releases)
[![Rust](https://img.shields.io/badge/Rust-axum-orange?logo=rust)](https://www.rust-lang.org/)

![Construction Log screenshot](docs/screenshot.png)

**Quick start** (prebuilt Linux x86_64 binary):

```bash
curl -L https://github.com/thorughbred78ai-svg/construction-log/releases/download/v1.0.0/construction-log-v1.0.0-linux-x86_64.tar.gz | tar xz && ./construction-log
# Open http://127.0.0.1:8892  (PORT env var to change)
```

Or build from source: `cargo run --release`

A Rust service version of Taoyuan City's public-works "construction log" form tool: a single axum binary embeds the front-end page, and log data is persisted by the backend instead of the original single-file HTML's browser storage.

**Creator: HHHuang**, MIT licensed (see [LICENSE](LICENSE)).

The agency logo image in the header has been removed; only the text title remains.

## Language toggle

A **繁中 / EN** toggle in the header switches instantly between Traditional Chinese and English: UI strings (title, sections, labels, buttons, weather and yes/no options, placeholders, tooltips, toast messages, required-field validation, and the labels of the Sheet 1 / Sheet 2 print forms and of CSV and text-summary exports) are bilingual; dynamically added rows and the form re-rendered after switching dates are translated live, and the preference is stored in localStorage (`construction-log-lang`). Stored data is unchanged: user-entered content, file names and API storage values keep their original text, and weather options display in English while the stored value remains the original (晴/陰/雨); in English mode, known UI words inside user-entered text may display dictionary-translated in export labels/summaries, but the saved content does not change. English translations of the official form notes are for understanding only; formal reporting shall follow the Chinese original.

## Features

- Create/switch construction logs by date, with auto-save (700 ms debounce); reopening restores the last opened date
- Basic information: project name, contract number, weather (AM/PM), approved/elapsed/remaining/extended duration, start/completion dates, planned/actual progress (duration and progress are derived automatically)
- 1. Work item progress (contract quantity / completed today / cumulative completed, with over-quantity checks)
- 2. Site materials management; 3. Site personnel and equipment management; 4. Certified technicians for specialized work
- 5. Occupational safety supervision and site administration (three-state checks); 6. Sampling and test records
- 7. Items for subcontractors to handle; 8. Important matters; custom fields
- Sheet 2 "Detailed statement of completed work"; handwritten signature of the person completing the form (both sheets)
- Export PDF / CSV / full JSON backup; import a JSON backup to restore
- Share: text summary (LINE), PDF, CSV (Web Share / download)

## Architecture

```
Browser ── GET / ──────────────► axum-embedded index.html (include_str!)
         ── /api/storage/{key} ─► key-value persistence (allowlisted keys, atomic writes)
         ── /api/logs ─────────► list of saved log dates
```

- Backend: Rust + axum + tokio, bound to `127.0.0.1:8892` (changeable via the `PORT` environment variable)
- Front end: the original single-file HTML, with `window.storage` shimmed to the backend API; PDF generation uses jsPDF + html2canvas (CDN; PDF export is unavailable offline, while filling in and saving are unaffected)
- Data: `data/logs/YYYY-MM-DD.json` (one file per day), `data/index.json`, `data/lastOpen.txt`; the data directory can be changed with the `DATA_DIR` environment variable
- Security: key allowlist (only `siteLog:index`, `siteLog:lastOpen`, `siteLog:entry:YYYY-MM-DD`) preventing path traversal; 5 MB limit per entry; JSON and date consistency validated before writing

## Build and run

```bash
cargo build --release
./target/release/construction-log        # http://127.0.0.1:8892
PORT=9000 DATA_DIR=/path/to/data ./target/release/construction-log
```

Example systemd user service:

```ini
[Unit]
Description=Construction log (Rust)
After=network.target

[Service]
WorkingDirectory=%h/projects/construction-log
ExecStart=%h/projects/construction-log/target/release/construction-log
Environment=PORT=8892
Environment=IDLE_TIMEOUT_SECS=600
Restart=on-failure
RestartSec=5

[Install]
WantedBy=default.target
```

## API

| Method | Path | Description |
|---|---|---|
| GET | `/` | Front-end page |
| GET | `/api/health` | Health check |
| GET | `/api/logs` | List of saved log dates `{"dates":[...]}` |
| GET | `/api/storage/{key}` | Read (key must be URL-encoded) |
| PUT | `/api/storage/{key}` | Write `{"value":"..."}` |
| DELETE | `/api/storage/{key}` | Delete |

## systemd socket activation (idle auto-exit)

The program supports systemd socket activation (no extra dependencies): `construction-log.socket` permanently listens on `127.0.0.1:8892`, and the first incoming connection wakes `construction-log.service` (systemd passes the listening socket as fd 3; the program detects `LISTEN_FDS` and takes over). After idling longer than `IDLE_TIMEOUT_SECS` seconds (service default 600; set 0 to disable), the program exits by itself with exit code 0 (`Restart=on-failure` will not restart it); the socket remains and the next connection wakes it again. Running the binary directly (without `LISTEN_FDS`) binds as usual.

Example units are in [`systemd/`](systemd/):

```bash
cp systemd/construction-log.service systemd/construction-log.socket ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user disable --now construction-log.service   # do not enable the service
systemctl --user enable --now construction-log.socket     # enable only the socket
curl http://127.0.0.1:8892/                   # first connection wakes it
```

## Limitations

- Binds only to local 127.0.0.1 with no account authentication; add your own reverse proxy and authentication before exposing it externally
- jsPDF/html2canvas are loaded from a CDN; PDF export is unavailable in offline environments
- Data is stored in local files; back up the `data/` directory yourself

## Memory allocator

The global allocator is [mimalloc](https://github.com/microsoft/mimalloc) (feature `mimalloc`, enabled by default); build with `cargo build --release --no-default-features` to return to the system allocator. For small services, setting the environment variable `MIMALLOC_ARENA_EAGER_COMMIT=0` is recommended to reduce idle RSS.

## Telegram query & push example

Telegram query & push example: [`telegram/`](telegram/) contains a standard-library Python bot (command queries plus `/subscribe` subscription pushes with dedup); token via environment only, chat-ID allow-list — see [telegram/README.md](telegram/README.md).

<!-- related-projects -->
## AI Agent / Skill / MCP

AI agent 可依 [`SKILL.md`](SKILL.md) 調用本專案 REST API（詳見 [`docs/API.md`](docs/API.md)）；MCP 映射說明見 [`mcp/README.md`](mcp/README.md)（未內建 MCP server）。
AI agents can use this project via [`SKILL.md`](SKILL.md) and its REST API ([`docs/API.md`](docs/API.md)); see [`mcp/README.md`](mcp/README.md) for MCP mapping (no built-in MCP server).

## 相關專案 / Related projects

- 台灣水資源開放系列入口 / Taiwan Water Open Series portal: https://github.com/thorughbred78ai-svg/taiwan-water-open-series
- 全部公開專案 / All public projects: https://github.com/thorughbred78ai-svg?tab=repositories
- 創作者 / Creator: HHHuang（MIT License）

## Bind address / 綁定位址

By default the server binds `127.0.0.1` on its default port. Set `PORT` to change the port, or `BIND_ADDR=host:port` to override the full bind address (e.g. `BIND_ADDR=127.0.0.1:9000`). If the address is already in use, the program prints an error and exits non-zero. Binding a non-loopback address exposes the service to your network — do so only intentionally.

預設綁定 `127.0.0.1` 與預設埠。可用 `PORT` 改埠，或以 `BIND_ADDR=host:port` 覆寫完整綁定位址（例如 `BIND_ADDR=127.0.0.1:9000`）。位址已被占用時，程式會印出錯誤並以非零狀態退出。綁定非 loopback 位址會將服務暴露於網路，請僅在有意為之時使用。

## Batch C flagship parity / 旗艦比照改版 (2026-12-31, unreleased / 未發布)

- 日夜主題：Primer 色票 + Linear 字體/圓角/陰影，右下角切換鈕（附加 CSS/JS，
  不改原版面結構與操作），localStorage `hhhuang-theme`，預設跟隨系統。
  Day/night Primer+Linear theme via additive CSS/JS; original layout/operations unchanged.
- 六語 UI（部分翻譯）：繁體中文/English/日本語/한국어/Français/Deutsch，
  僅 AI 狀態卡與主要文案；未譯內容維持繁中/英文並如實標示。README 另有
  ja/ko/fr/de 摘要存根（非全文）。Six-language UI is partial, labelled honestly.
- 本機 AI 狀態卡：`GET /api/ai/status`、`POST /api/ai/start|stop`（僅切換本服務
  AI 閘門，不啟停共用 Ollama）；負載/溫度自動降載（≥85°C 小模型、≥90°C 延後
  推論且不升級雲端）；讀不到負載/溫度 = `cannot_judge`，不代表閒置/安全。
  AI 輸出需專家最終判斷，不取代專業判斷。
- 證據/PMTiles 標示：`GET /api/evidence` 公布證據類別（observed/satellite/
  model/registry/statistics/cannot_judge）；本套非 GIS 圖磚服務，PMTiles 不適用，明示 cannot_judge，不假造。
- 離線行為：本機服務（127.0.0.1:8892）可離線啟動；CDN/圖磚/上游即時資料
  需連網，斷網時可能空白、缺漏或過期，不得視為即時或安全結論
  （cannot_judge ≠ 安全）。未提供 service worker（除非本套另有說明）。
  Offline: local service starts offline; CDN/tiles/upstream data need connectivity.
- 截圖：docs/screenshot.png（本批以本機 headless Chromium 重拍，見 FLAGSHIP-PARITY）。
- 授權/作者：MIT · HHHuang。無密鑰、無個資；金鑰一律由使用者本機填入。
