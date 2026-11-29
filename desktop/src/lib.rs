//! Anabasis desktop (3.0 alpha): the same app the browser runs, in a window of its own, with the system's own
//! Open and Save dialogs.
//!
//! The page can ask this side for six things and nothing else (see capabilities/default.json):
//!   pick_open, pick_save    show the system's Open or Save dialog
//!   read_file, write_file   read or write a file the writer picked in one of those dialogs
//!   known                   whether a file picked earlier can still be used
//!   take_opened             files opened from the Finder or Explorer
//!
//! The page never handles paths. Each file the writer picks is given a random token, and every read or write
//! names a token. A token this side didn't hand out is refused, so a script that got into the page still couldn't
//! reach any other file on the computer. Tokens are remembered (in the app's own settings folder) so the recent
//! files list and autosave keep working after a restart.

use base64::{engine::general_purpose::STANDARD, Engine};
use serde::{Deserialize, Serialize};
use std::{fs, io::Write, path::PathBuf, sync::Mutex};
use tauri::{AppHandle, Emitter, Manager, State, WebviewUrl, WebviewWindowBuilder};
use tauri_plugin_dialog::DialogExt;

/// The most files remembered; the oldest are forgotten first.
const MAX_GRANTS: usize = 64;
/// No project, PDF or export Anabasis reads or writes should be anywhere near this.
const MAX_BYTES: u64 = 512 * 1024 * 1024;

#[derive(Default, Serialize, Deserialize)]
struct Grants {
    /// token -> path, oldest first
    list: Vec<(String, PathBuf)>,
    /// tokens of files opened from the Finder or Explorer, waiting for the page to take them
    #[serde(skip)]
    opened: Vec<String>,
    #[serde(skip)]
    store: Option<PathBuf>,
}

impl Grants {
    fn path_of(&self, token: &str) -> Option<PathBuf> {
        self.list.iter().find(|(t, _)| t == token).map(|(_, p)| p.clone())
    }
    /// Hand out a token for a file the writer chose. The same file keeps the same token.
    fn grant(&mut self, path: PathBuf) -> Picked {
        let name = path.file_name().map(|n| n.to_string_lossy().into_owned()).unwrap_or_default();
        let token = match self.list.iter().position(|(_, p)| *p == path) {
            Some(i) => {
                let entry = self.list.remove(i);
                let t = entry.0.clone();
                self.list.push(entry);
                t
            }
            None => {
                let t = uuid::Uuid::new_v4().simple().to_string();
                self.list.push((t.clone(), path));
                if self.list.len() > MAX_GRANTS {
                    self.list.remove(0);
                }
                t
            }
        };
        self.save();
        Picked { token, name }
    }
    fn save(&self) {
        if let Some(store) = &self.store {
            if let Ok(json) = serde_json::to_vec(&self.list) {
                let _ = write_atomic(store, &json);
            }
        }
    }
}

#[derive(Serialize, Clone)]
struct Picked {
    token: String,
    name: String,
}

#[derive(Deserialize)]
struct Filter {
    name: String,
    extensions: Vec<String>,
}

/// Write next to the file first, then swap it into place in one step, so a crash or a full disk mid-save never
/// leaves a half-written project, and a sync service never uploads one.
fn write_atomic(path: &PathBuf, bytes: &[u8]) -> std::io::Result<()> {
    let name = path.file_name().map(|n| n.to_string_lossy().into_owned()).unwrap_or_else(|| "file".into());
    let tmp = path.with_file_name(format!(".{name}.anabasis-saving"));
    {
        let mut f = fs::File::create(&tmp)?;
        f.write_all(bytes)?;
        f.sync_all()?;
    }
    fs::rename(&tmp, path).map_err(|e| {
        let _ = fs::remove_file(&tmp);
        e
    })
}

fn dialog_with_filters(app: &AppHandle, filters: &[Filter]) -> tauri_plugin_dialog::FileDialogBuilder<tauri::Wry> {
    let mut d = app.dialog().file();
    for f in filters.iter().take(8) {
        let exts: Vec<&str> = f.extensions.iter().take(16).map(|s| s.as_str()).filter(|s| s.chars().all(|c| c.is_ascii_alphanumeric())).collect();
        if !exts.is_empty() {
            d = d.add_filter(&f.name, &exts);
        }
    }
    d
}

#[tauri::command]
async fn pick_open(app: AppHandle, state: State<'_, Mutex<Grants>>, filters: Vec<Filter>) -> Result<Option<Picked>, String> {
    let picked = dialog_with_filters(&app, &filters).blocking_pick_file();
    match picked {
        Some(fp) => {
            let path = fp.into_path().map_err(|e| e.to_string())?;
            Ok(Some(state.lock().unwrap().grant(path)))
        }
        None => Ok(None),
    }
}

#[tauri::command]
async fn pick_save(app: AppHandle, state: State<'_, Mutex<Grants>>, suggested: String, filters: Vec<Filter>) -> Result<Option<Picked>, String> {
    let suggested: String = suggested.chars().filter(|c| !matches!(c, '/' | '\\' | ':' | '\0')).take(120).collect();
    let picked = dialog_with_filters(&app, &filters).set_file_name(&suggested).blocking_save_file();
    match picked {
        Some(fp) => {
            let path = fp.into_path().map_err(|e| e.to_string())?;
            Ok(Some(state.lock().unwrap().grant(path)))
        }
        None => Ok(None),
    }
}

#[tauri::command]
fn read_file(state: State<'_, Mutex<Grants>>, token: String) -> Result<String, String> {
    let path = state.lock().unwrap().path_of(&token).ok_or("That file isn’t one you opened in Anabasis.")?;
    let meta = fs::metadata(&path).map_err(|e| e.to_string())?;
    if meta.len() > MAX_BYTES {
        return Err("That file is too large to open.".into());
    }
    let bytes = fs::read(&path).map_err(|e| e.to_string())?;
    Ok(STANDARD.encode(bytes))
}

#[tauri::command]
fn write_file(state: State<'_, Mutex<Grants>>, token: String, data: String) -> Result<(), String> {
    let path = state.lock().unwrap().path_of(&token).ok_or("That file isn’t one you chose in Anabasis.")?;
    if data.len() as u64 > MAX_BYTES / 3 * 4 {
        return Err("That is too much to save in one file.".into());
    }
    let bytes = STANDARD.decode(data).map_err(|e| e.to_string())?;
    write_atomic(&path, &bytes).map_err(|e| e.to_string())
}

#[tauri::command]
fn known(state: State<'_, Mutex<Grants>>, token: String) -> bool {
    state.lock().unwrap().path_of(&token).is_some()
}

#[tauri::command]
fn take_opened(state: State<'_, Mutex<Grants>>) -> Vec<Picked> {
    let mut g = state.lock().unwrap();
    let tokens: Vec<String> = g.opened.drain(..).collect();
    tokens
        .into_iter()
        .filter_map(|t| g.path_of(&t).map(|p| Picked { name: p.file_name().map(|n| n.to_string_lossy().into_owned()).unwrap_or_default(), token: t }))
        .collect()
}

/// A project file handed to Anabasis by the system (double-click, "Open with", the Dock icon, the command line).
fn opened_file(app: &AppHandle, path: PathBuf) {
    let ok_ext = path.extension().map(|e| e.eq_ignore_ascii_case("anabasis") || e.eq_ignore_ascii_case("json")).unwrap_or(false);
    if !ok_ext || !path.is_file() {
        return;
    }
    let state = app.state::<Mutex<Grants>>();
    {
        let mut g = state.lock().unwrap();
        let p = g.grant(path);
        g.opened.push(p.token);
    }
    let _ = app.emit("anb-opened", ());
    if let Some(w) = app.get_webview_window("main") {
        let _ = w.unminimize();
        let _ = w.set_focus();
    }
}

/// Only the app itself is shown in the window. A link to anywhere else opens in the writer's own browser.
fn stays_in_app(url: &tauri::Url) -> bool {
    match url.scheme() {
        "tauri" | "about" | "data" | "blob" => true,
        "http" | "https" => matches!(url.host_str(), Some("tauri.localhost")),
        _ => false,
    }
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let mut builder = tauri::Builder::default();
    #[cfg(any(target_os = "macos", windows, target_os = "linux"))]
    {
        // a second launch (double-clicking another project) hands its file to the window already open
        builder = builder.plugin(tauri_plugin_single_instance::init(|app, argv, _cwd| {
            for a in argv.into_iter().skip(1) {
                opened_file(app, PathBuf::from(a));
            }
        }));
    }
    builder
        .plugin(tauri_plugin_dialog::init())
        .plugin(tauri_plugin_opener::init())
        .manage(Mutex::new(Grants::default()))
        .invoke_handler(tauri::generate_handler![pick_open, pick_save, read_file, write_file, known, take_opened])
        .setup(|app| {
            // remembered files, so the recent list and autosave survive a restart
            let store = app.path().app_config_dir()?.join("files.json");
            if let Some(dir) = store.parent() {
                fs::create_dir_all(dir)?;
            }
            {
                let state = app.state::<Mutex<Grants>>();
                let mut g = state.lock().unwrap();
                if let Ok(bytes) = fs::read(&store) {
                    if let Ok(list) = serde_json::from_slice::<Vec<(String, PathBuf)>>(&bytes) {
                        g.list = list.into_iter().take(MAX_GRANTS).collect();
                    }
                }
                g.store = Some(store);
            }
            WebviewWindowBuilder::new(app, "main", WebviewUrl::default())
                .title("Anabasis")
                .inner_size(1360.0, 900.0)
                .min_inner_size(900.0, 600.0)
                .on_navigation(|url| {
                    if stays_in_app(url) {
                        return true;
                    }
                    if matches!(url.scheme(), "http" | "https" | "mailto") {
                        let _ = tauri_plugin_opener::open_url(url.as_str(), None::<&str>);
                    }
                    false
                })
                .build()?;
            // Windows and Linux pass a double-clicked file on the command line
            #[cfg(any(windows, target_os = "linux"))]
            for a in std::env::args().skip(1) {
                opened_file(app.handle(), PathBuf::from(a));
            }
            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("Anabasis couldn’t start")
        .run(|_app, _event| {
            // macOS hands double-clicked files over as an event, not on the command line
            #[cfg(target_os = "macos")]
            if let tauri::RunEvent::Opened { urls } = _event {
                for u in urls {
                    if let Ok(p) = u.to_file_path() {
                        opened_file(_app, p);
                    }
                }
            }
        });
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_token_reaches_only_the_file_it_was_given_for() {
        let mut g = Grants::default();
        let p = g.grant(PathBuf::from("/tmp/book.anabasis"));
        assert_eq!(g.path_of(&p.token), Some(PathBuf::from("/tmp/book.anabasis")));
        assert_eq!(g.path_of("made-up-token"), None);
        assert_eq!(g.path_of(""), None);
    }

    #[test]
    fn the_same_file_keeps_its_token() {
        let mut g = Grants::default();
        let a = g.grant(PathBuf::from("/tmp/a.json"));
        let b = g.grant(PathBuf::from("/tmp/a.json"));
        assert_eq!(a.token, b.token);
        assert_eq!(g.list.len(), 1);
    }

    #[test]
    fn the_oldest_files_are_forgotten_first() {
        let mut g = Grants::default();
        let first = g.grant(PathBuf::from("/tmp/0.json"));
        for i in 1..=MAX_GRANTS {
            g.grant(PathBuf::from(format!("/tmp/{i}.json")));
        }
        assert_eq!(g.list.len(), MAX_GRANTS);
        assert_eq!(g.path_of(&first.token), None);
    }

    #[test]
    fn a_save_replaces_the_file_whole_and_leaves_nothing_behind() {
        let dir = std::env::temp_dir().join(format!("anb-test-{}", uuid::Uuid::new_v4().simple()));
        fs::create_dir_all(&dir).unwrap();
        let f = dir.join("Field Notes.anabasis");
        fs::write(&f, b"old").unwrap();
        write_atomic(&f, b"new contents").unwrap();
        assert_eq!(fs::read(&f).unwrap(), b"new contents");
        assert_eq!(fs::read_dir(&dir).unwrap().count(), 1);
        fs::remove_dir_all(&dir).unwrap();
    }

    #[test]
    fn links_to_the_web_leave_the_app() {
        assert!(stays_in_app(&"tauri://localhost/index.html".parse().unwrap()));
        assert!(stays_in_app(&"http://tauri.localhost/".parse().unwrap()));
        assert!(stays_in_app(&"about:srcdoc".parse().unwrap()));
        assert!(!stays_in_app(&"https://doi.org/10.1000/1".parse().unwrap()));
        assert!(!stays_in_app(&"http://tauri.localhost.evil.example/".parse().unwrap()));
        assert!(!stays_in_app(&"file:///etc/passwd".parse().unwrap()));
    }
}
