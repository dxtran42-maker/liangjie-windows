// LiangJie desktop shell.
//
// W0 keeps the shell minimal: it hosts the React interface and opens external
// links. The local FastAPI server is started separately during development
// (see scripts/dev.ps1); bundling and auto-starting it ships in W5.

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_opener::init())
        .run(tauri::generate_context!())
        .expect("error while running the LiangJie application");
}
