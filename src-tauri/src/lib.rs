use serde::{Deserialize, Serialize};
use std::fs;
use std::path::{Path, PathBuf};
use std::sync::Mutex;
use std::time::{SystemTime, UNIX_EPOCH};
use tauri::{AppHandle, Manager, State, WebviewWindow};
use tauri_plugin_dialog::DialogExt;
use tauri_plugin_window_state::StateFlags;

struct StartupFile(Mutex<Option<PathBuf>>);

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
pub struct FileReadResult {
    pub path: String,
    pub name: String,
    pub content: String,
    pub mtime_ms: u64,
}

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
pub struct FileStatResult {
    pub exists: bool,
    pub mtime_ms: u64,
}

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
pub struct FileWriteResult {
    pub mtime_ms: u64,
}

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
pub struct FilePickResult {
    pub path: String,
    pub name: String,
}

#[derive(Serialize, Deserialize, Clone)]
#[serde(rename_all = "camelCase")]
pub struct RecentFileEntry {
    pub id: String,
    pub path: String,
    pub name: String,
    pub kind: String,
    pub last_opened_at: u64,
}

#[derive(Serialize, Deserialize, Default, Clone)]
#[serde(rename_all = "camelCase")]
pub struct DesktopMeta {
    pub active_file_path: Option<String>,
    pub last_dir: Option<String>,
    pub recent_files: Vec<RecentFileEntry>,
}

fn system_time_to_ms(t: SystemTime) -> u64 {
    t.duration_since(UNIX_EPOCH)
        .map(|d| d.as_millis() as u64)
        .unwrap_or(0)
}

fn file_mtime_ms(path: &Path) -> u64 {
    fs::metadata(path)
        .and_then(|m| m.modified())
        .map(system_time_to_ms)
        .unwrap_or(0)
}

fn file_name_str(path: &Path) -> String {
    path.file_name()
        .map(|n| n.to_string_lossy().into_owned())
        .unwrap_or_else(|| path.to_string_lossy().into_owned())
}

fn read_file_internal(path: &Path) -> Result<FileReadResult, String> {
    if !path.exists() {
        return Err("NOT_FOUND".to_string());
    }
    let content = fs::read_to_string(path).map_err(|e| format!("Не удалось прочитать файл: {e}"))?;
    let mtime_ms = file_mtime_ms(path);
    Ok(FileReadResult {
        path: path.to_string_lossy().into_owned(),
        name: file_name_str(path),
        content,
        mtime_ms,
    })
}

fn meta_file_path(app: &AppHandle) -> Result<PathBuf, String> {
    let dir = app
        .path()
        .app_config_dir()
        .map_err(|e| format!("Не удалось определить папку конфигурации: {e}"))?;
    fs::create_dir_all(&dir).map_err(|e| format!("Не удалось создать папку конфигурации: {e}"))?;
    Ok(dir.join("neomap-meta.json"))
}

#[tauri::command]
fn get_startup_file(state: State<'_, StartupFile>) -> Result<Option<FileReadResult>, String> {
    let maybe_path = state
        .0
        .lock()
        .map_err(|_| "Mutex poisoned".to_string())?
        .take();
    match maybe_path {
        Some(p) if p.is_file() => Ok(Some(read_file_internal(&p)?)),
        _ => Ok(None),
    }
}

#[tauri::command]
fn read_text_file(path: String) -> Result<FileReadResult, String> {
    read_file_internal(Path::new(&path))
}

#[tauri::command]
fn write_text_file(path: String, content: String) -> Result<FileWriteResult, String> {
    let p = Path::new(&path);
    if let Some(parent) = p.parent() {
        if !parent.as_os_str().is_empty() && !parent.exists() {
            fs::create_dir_all(parent)
                .map_err(|e| format!("Не удалось создать папку для файла: {e}"))?;
        }
    }
    fs::write(p, content.as_bytes()).map_err(|e| format!("Не удалось записать файл: {e}"))?;
    Ok(FileWriteResult {
        mtime_ms: file_mtime_ms(p),
    })
}

#[tauri::command]
fn stat_file(path: String) -> FileStatResult {
    let p = Path::new(&path);
    if !p.exists() {
        return FileStatResult {
            exists: false,
            mtime_ms: 0,
        };
    }
    FileStatResult {
        exists: true,
        mtime_ms: file_mtime_ms(p),
    }
}

#[tauri::command]
fn load_desktop_meta(app: AppHandle) -> DesktopMeta {
    let Ok(path) = meta_file_path(&app) else {
        return DesktopMeta::default();
    };
    let Ok(raw) = fs::read_to_string(&path) else {
        return DesktopMeta::default();
    };
    serde_json::from_str(&raw).unwrap_or_default()
}

#[tauri::command]
fn save_desktop_meta(app: AppHandle, meta: DesktopMeta) -> Result<(), String> {
    let path = meta_file_path(&app)?;
    let raw = serde_json::to_string_pretty(&meta)
        .map_err(|e| format!("Не удалось сериализовать метаданные: {e}"))?;
    fs::write(&path, raw.as_bytes())
        .map_err(|e| format!("Не удалось сохранить метаданные: {e}"))?;
    Ok(())
}

#[tauri::command]
async fn open_file_dialog(
    app: AppHandle,
    window: WebviewWindow,
    default_dir: Option<String>,
) -> Result<Option<FileReadResult>, String> {
    let picked = tauri::async_runtime::spawn_blocking(move || {
        let mut builder = app
            .dialog()
            .file()
            .set_parent(&window)
            .set_title("Открыть файл в NeoMap")
            .add_filter(
                "NeoMap проекты и XML",
                &["json", "neomap", "xml", "txt", "md"],
            )
            .add_filter("NeoMap проект (.json)", &["json", "neomap"])
            .add_filter("XML-промпт (.xml, .txt, .md)", &["xml", "txt", "md"]);
        if let Some(dir) = default_dir {
            let p = PathBuf::from(dir);
            if p.is_dir() {
                builder = builder.set_directory(p);
            }
        }
        builder.blocking_pick_file()
    })
    .await
    .map_err(|e| format!("Ошибка диалога открытия: {e}"))?;

    match picked {
        Some(fp) => {
            let path_buf = fp
                .into_path()
                .map_err(|e| format!("Недопустимый путь файла: {e}"))?;
            Ok(Some(read_file_internal(&path_buf)?))
        }
        None => Ok(None),
    }
}

#[tauri::command]
async fn save_file_dialog(
    app: AppHandle,
    window: WebviewWindow,
    suggested_name: Option<String>,
    default_dir: Option<String>,
    prefer_xml: bool,
) -> Result<Option<FilePickResult>, String> {
    let picked = tauri::async_runtime::spawn_blocking(move || {
        let mut builder = app
            .dialog()
            .file()
            .set_parent(&window)
            .set_title("Сохранить проект NeoMap");
        if prefer_xml {
            builder = builder
                .add_filter("XML-промпт (.xml)", &["xml"])
                .add_filter(
                    "NeoMap проект — схема, цвета и стрелки (.neomap.json)",
                    &["json", "neomap"],
                );
        } else {
            builder = builder
                .add_filter(
                    "NeoMap проект — схема, цвета и стрелки (.neomap.json)",
                    &["json", "neomap"],
                )
                .add_filter("XML-промпт (.xml)", &["xml"]);
        }
        if let Some(name) = suggested_name {
            if !name.trim().is_empty() {
                builder = builder.set_file_name(name);
            }
        }
        if let Some(dir) = default_dir {
            let p = PathBuf::from(dir);
            if p.is_dir() {
                builder = builder.set_directory(p);
            }
        }
        builder.blocking_save_file()
    })
    .await
    .map_err(|e| format!("Ошибка диалога сохранения: {e}"))?;

    match picked {
        Some(fp) => {
            let path_buf = fp
                .into_path()
                .map_err(|e| format!("Недопустимый путь файла: {e}"))?;
            Ok(Some(FilePickResult {
                path: path_buf.to_string_lossy().into_owned(),
                name: file_name_str(&path_buf),
            }))
        }
        None => Ok(None),
    }
}

#[tauri::command]
async fn export_xml_dialog(
    app: AppHandle,
    window: WebviewWindow,
    suggested_name: Option<String>,
    default_dir: Option<String>,
    content: String,
) -> Result<Option<FilePickResult>, String> {
    let picked = tauri::async_runtime::spawn_blocking(move || {
        let mut builder = app
            .dialog()
            .file()
            .set_parent(&window)
            .set_title("Экспорт XML-промпта")
            .add_filter("XML-промпт (.xml)", &["xml"])
            .add_filter("Текст / Markdown (.txt, .md)", &["txt", "md"]);
        if let Some(name) = suggested_name {
            if !name.trim().is_empty() {
                builder = builder.set_file_name(name);
            }
        }
        if let Some(dir) = default_dir {
            let p = PathBuf::from(dir);
            if p.is_dir() {
                builder = builder.set_directory(p);
            }
        }
        builder.blocking_save_file()
    })
    .await
    .map_err(|e| format!("Ошибка диалога экспорта: {e}"))?;

    match picked {
        Some(fp) => {
            let path_buf = fp
                .into_path()
                .map_err(|e| format!("Недопустимый путь файла: {e}"))?;
            fs::write(&path_buf, content.as_bytes())
                .map_err(|e| format!("Не удалось записать XML-файл: {e}"))?;
            Ok(Some(FilePickResult {
                path: path_buf.to_string_lossy().into_owned(),
                name: file_name_str(&path_buf),
            }))
        }
        None => Ok(None),
    }
}

#[tauri::command]
fn set_window_title(window: WebviewWindow, title: String) -> Result<(), String> {
    window
        .set_title(&title)
        .map_err(|e| format!("Не удалось обновить заголовок окна: {e}"))
}

#[tauri::command]
fn reveal_in_explorer(path: String) -> Result<(), String> {
    let p = Path::new(&path);
    if !p.exists() {
        return Err("Файл не найден на диске".to_string());
    }
    #[cfg(target_os = "windows")]
    {
        std::process::Command::new("explorer")
            .arg(format!("/select,{}", path))
            .spawn()
            .map_err(|e| format!("Не удалось открыть Проводник: {e}"))?;
    }
    #[cfg(target_os = "macos")]
    {
        std::process::Command::new("open")
            .args(["-R", &path])
            .spawn()
            .map_err(|e| format!("Не удалось открыть Finder: {e}"))?;
    }
    #[cfg(target_os = "linux")]
    {
        let dir = p.parent().unwrap_or(p);
        std::process::Command::new("xdg-open")
            .arg(dir)
            .spawn()
            .map_err(|e| format!("Не удалось открыть файловый менеджер: {e}"))?;
    }
    Ok(())
}

fn find_startup_file_arg() -> Option<PathBuf> {
    for arg in std::env::args_os().skip(1) {
        let s = arg.to_string_lossy();
        if s.starts_with('-') {
            continue;
        }
        let p = PathBuf::from(&arg);
        if p.is_file() {
            return Some(p);
        }
    }
    None
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let startup_path = find_startup_file_arg();

    tauri::Builder::default()
        .plugin(tauri_plugin_dialog::init())
        .plugin(
            tauri_plugin_window_state::Builder::default()
                .with_state_flags(
                    StateFlags::SIZE
                        | StateFlags::POSITION
                        | StateFlags::MAXIMIZED
                        | StateFlags::FULLSCREEN,
                )
                .build(),
        )
        .setup(|app| {
            if let Some(win) = app.get_webview_window("main") {
                let _ = win.set_decorations(false);
            }
            Ok(())
        })
        .manage(StartupFile(Mutex::new(startup_path)))
        .invoke_handler(tauri::generate_handler![
            get_startup_file,
            read_text_file,
            write_text_file,
            stat_file,
            load_desktop_meta,
            save_desktop_meta,
            open_file_dialog,
            save_file_dialog,
            export_xml_dialog,
            set_window_title,
            reveal_in_explorer,
        ])
        .run(tauri::generate_context!())
        .expect("error while running NeoMap");
}
