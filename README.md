# 施工日誌（Construction Log）

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Release](https://img.shields.io/github/v/release/thorughbred78ai-svg/construction-log)](https://github.com/thorughbred78ai-svg/construction-log/releases)
[![Rust](https://img.shields.io/badge/Rust-axum-orange?logo=rust)](https://www.rust-lang.org/)

![施工日誌主畫面 / Screenshot](docs/screenshot.png)

**快速啟動 / Quick start**（Linux x86_64 預編譯版 / prebuilt binary）：

```bash
curl -L https://github.com/thorughbred78ai-svg/construction-log/releases/download/v1.0.0/construction-log-v1.0.0-linux-x86_64.tar.gz | tar xz && ./construction-log
# 開啟 http://127.0.0.1:8892  (open in browser; PORT env var to change)
```

或由原始碼建置 / Or build from source: `cargo run --release`



桃園市公共工程「施工日誌」填寫工具的 Rust 服務版：單一 axum binary 內嵌前端頁面，
日誌資料由後端持久化儲存，取代原單檔 HTML 的瀏覽器儲存。

**創作者：HHHuang**，MIT 授權（見 [LICENSE](LICENSE)）。

頁首機關標誌圖已移除，僅保留文字標題。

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
