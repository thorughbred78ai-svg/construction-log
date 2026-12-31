//! 施工日誌 Rust 服務
//!
//! 單一 axum binary 內嵌前端頁面，後端提供 key-value 持久化 API
//! （取代原單檔 HTML 的 window.storage），日誌 JSON 存於 data/logs/。
//!
//! 創作者：HHHuang，MIT 授權。


// 全域記憶體分配器：mimalloc（Microsoft 維護，小體積、高效能；
// 可用 --no-default-features 關閉，改回系統分配器）。
#[cfg(feature = "mimalloc")]
service_core::define_global_allocator!();

use axum::{
    extract::{DefaultBodyLimit, Path},
    http::StatusCode,
    response::{Html, IntoResponse, Json},
    routing::get,
    Router,
};
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use std::path::PathBuf;

const INDEX_HTML: &str = include_str!("index.html");
/// 單筆日誌上限（含簽名圖 base64）
const MAX_VALUE_BYTES: usize = 5 * 1024 * 1024;

fn data_dir() -> PathBuf {
    std::env::var("DATA_DIR")
        .map(PathBuf::from)
        .unwrap_or_else(|_| PathBuf::from("data"))
}

fn is_valid_date(s: &str) -> bool {
    let b = s.as_bytes();
    if b.len() != 10 || b[4] != b'-' || b[7] != b'-' {
        return false;
    }
    let digits = |r: std::ops::Range<usize>| s[r].chars().all(|c| c.is_ascii_digit());
    if !(digits(0..4) && digits(5..7) && digits(8..10)) {
        return false;
    }
    let month: u32 = s[5..7].parse().unwrap_or(0);
    let day: u32 = s[8..10].parse().unwrap_or(0);
    (1..=12).contains(&month) && (1..=31).contains(&day)
}

/// 只允許前端使用的三種 key，其餘一律拒絕（防路徑穿越）
fn key_to_path(key: &str) -> Option<PathBuf> {
    let dir = data_dir();
    match key {
        "siteLog:index" => Some(dir.join("index.json")),
        "siteLog:lastOpen" => Some(dir.join("lastOpen.txt")),
        _ => {
            let date = key.strip_prefix("siteLog:entry:")?;
            if is_valid_date(date) {
                Some(dir.join("logs").join(format!("{date}.json")))
            } else {
                None
            }
        }
    }
}

fn validate_value(key: &str, value: &str) -> Result<(), String> {
    if value.len() > MAX_VALUE_BYTES {
        return Err("value too large".into());
    }
    match key {
        "siteLog:index" => {
            let v: Value = serde_json::from_str(value).map_err(|_| "index must be JSON")?;
            let arr = v.as_array().ok_or("index must be an array")?;
            if arr.iter().all(|d| d.as_str().map(is_valid_date).unwrap_or(false)) {
                Ok(())
            } else {
                Err("index must contain dates".into())
            }
        }
        "siteLog:lastOpen" => {
            if is_valid_date(value) {
                Ok(())
            } else {
                Err("lastOpen must be a date".into())
            }
        }
        _ => {
            let date = key.strip_prefix("siteLog:entry:").ok_or("bad key")?;
            let v: Value = serde_json::from_str(value).map_err(|_| "entry must be JSON")?;
            if v.get("date").and_then(Value::as_str) == Some(date) {
                Ok(())
            } else {
                Err("entry date mismatch".into())
            }
        }
    }
}

#[derive(Serialize)]
struct ValueResp {
    value: String,
}

#[derive(Deserialize)]
struct ValueReq {
    value: String,
}

async fn get_storage(Path(key): Path<String>) -> impl IntoResponse {
    let Some(path) = key_to_path(&key) else {
        return (StatusCode::BAD_REQUEST, Json(json!({"error": "bad key"}))).into_response();
    };
    match tokio::fs::read_to_string(&path).await {
        Ok(value) => Json(ValueResp { value }).into_response(),
        Err(_) => (StatusCode::NOT_FOUND, Json(json!({"error": "not found"}))).into_response(),
    }
}

async fn put_storage(Path(key): Path<String>, Json(req): Json<ValueReq>) -> impl IntoResponse {
    let Some(path) = key_to_path(&key) else {
        return (StatusCode::BAD_REQUEST, Json(json!({"error": "bad key"}))).into_response();
    };
    if let Err(e) = validate_value(&key, &req.value) {
        return (StatusCode::BAD_REQUEST, Json(json!({"error": e}))).into_response();
    }
    if let Some(parent) = path.parent() {
        if tokio::fs::create_dir_all(parent).await.is_err() {
            return (StatusCode::INTERNAL_SERVER_ERROR, Json(json!({"error": "mkdir failed"})))
                .into_response();
        }
    }
    // 原子寫入：先寫暫存檔再 rename
    let tmp = path.with_extension("tmp");
    if tokio::fs::write(&tmp, &req.value).await.is_err()
        || tokio::fs::rename(&tmp, &path).await.is_err()
    {
        return (StatusCode::INTERNAL_SERVER_ERROR, Json(json!({"error": "write failed"})))
            .into_response();
    }
    Json(json!({"ok": true})).into_response()
}

async fn delete_storage(Path(key): Path<String>) -> impl IntoResponse {
    let Some(path) = key_to_path(&key) else {
        return (StatusCode::BAD_REQUEST, Json(json!({"error": "bad key"}))).into_response();
    };
    match tokio::fs::remove_file(&path).await {
        Ok(()) => Json(json!({"ok": true})).into_response(),
        Err(_) => (StatusCode::NOT_FOUND, Json(json!({"error": "not found"}))).into_response(),
    }
}

async fn list_logs() -> impl IntoResponse {
    let mut dates = Vec::new();
    let dir = data_dir().join("logs");
    if let Ok(mut rd) = tokio::fs::read_dir(&dir).await {
        while let Ok(Some(entry)) = rd.next_entry().await {
            if let Some(name) = entry.file_name().to_str() {
                if let Some(date) = name.strip_suffix(".json") {
                    if is_valid_date(date) {
                        dates.push(date.to_string());
                    }
                }
            }
        }
    }
    dates.sort();
    Json(json!({ "dates": dates }))
}




// ---- Batch C flagship parity: local AI gate + evidence labelling ----
// Start/stop toggles only this service's AI gate (shared Ollama untouched).
// Load/temperature: >=90C defers, >=85C downshifts (see ai_status.rs);
// unreadable load/temperature is cannot_judge, never "idle/safe".
mod ai_status;
static AI_GATE: std::sync::atomic::AtomicBool =
    std::sync::atomic::AtomicBool::new(true);
async fn ai_status_h() -> axum::Json<serde_json::Value> {
    axum::Json(ai_status::status_json(
        AI_GATE.load(std::sync::atomic::Ordering::Relaxed)))
}
async fn ai_start_h() -> axum::Json<serde_json::Value> {
    AI_GATE.store(true, std::sync::atomic::Ordering::Relaxed);
    ai_status_h().await
}
async fn ai_stop_h() -> axum::Json<serde_json::Value> {
    AI_GATE.store(false, std::sync::atomic::Ordering::Relaxed);
    ai_status_h().await
}
async fn evidence_h() -> axum::Json<serde_json::Value> {
    axum::Json(serde_json::json!({
        "schema": "tw-evidence-label/1",
        "evidence_classes": ["observed","satellite","model","registry",
                             "statistics","cannot_judge"],
        "pmtiles": "cannot_judge",
        "pmtiles_note_zh": "本套非 GIS 圖磚服務，PMTiles 不適用，明示 cannot_judge，不假造",
        "pmtiles_note_en": "Not a GIS tile service; PMTiles not applicable, declared cannot_judge, never fabricated",
        "cannot_judge_note": "cannot_judge 不代表安全/良好；缺資料不臆測",
        "creator": "HHHuang", "license": "MIT"
    }))
}

#[tokio::main]
async fn main() {
    let port: u16 = std::env::var("PORT")
        .ok()
        .and_then(|p| p.parse().ok())
        .unwrap_or(8892);

    let app = Router::new().route("/api/ai/status", axum::routing::get(ai_status_h)).route("/api/ai/start", axum::routing::post(ai_start_h)).route("/api/ai/stop", axum::routing::post(ai_stop_h)).route("/api/evidence", axum::routing::get(evidence_h))
        .route("/", get(|| async { Html(INDEX_HTML) }))
        .route("/api/health", get(|| async { Json(json!({"ok": true})) }))
        .route("/api/logs", get(list_logs))
        .route(
            "/api/storage/{key}",
            get(get_storage).put(put_storage).delete(delete_storage),
        )
        .layer(DefaultBodyLimit::max(MAX_VALUE_BYTES + 64 * 1024));

    let addr = service_core::resolve_bind(std::env::var("BIND_ADDR").ok().as_deref(), None, port);
    let listener = match service_core::runtime::make_listener(&addr).await {
        Ok(v) => v,
        Err(e) => { eprintln!("error: cannot bind {addr}: {e} (address already in use or invalid; set PORT or BIND_ADDR to a free address)"); std::process::exit(1); }
    };
    println!("construction-log listening on http://{addr}");
    let activity = std::sync::Arc::new(service_core::Activity::new());
    let idle_secs = service_core::idle_secs_from_env();
    let app = service_core::runtime::with_activity_tracking(app, activity.clone());
    if let Err(e) = axum::serve(listener, app)
        .with_graceful_shutdown(service_core::runtime::shutdown_signal(activity, idle_secs))
        .await { eprintln!("error: server failed: {e }"); std::process::exit(1); }
}
