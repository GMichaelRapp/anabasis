// The page may call only these commands, and only because capabilities/default.json allows each one by name.
fn main() {
    tauri_build::try_build(tauri_build::Attributes::new().app_manifest(
        tauri_build::AppManifest::new().commands(&["pick_open", "pick_save", "read_file", "write_file", "known", "take_opened"]),
    ))
    .expect("failed to run the Tauri build script");
}
