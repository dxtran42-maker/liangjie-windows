// LiangJie desktop shell.
//
// Hosts the React interface and, in the installed app, starts the bundled
// local server (resources/server/liangjie-server.exe) with no console window,
// then stops it when LiangJie closes. During development (debug builds) the
// server is started separately by scripts/dev.ps1, so nothing is spawned here.

use std::process::{Child, Command};
use std::sync::Mutex;

use tauri::{Manager, RunEvent};

/// The running server, kept so it can be stopped when the app exits.
struct ServerProcess(Mutex<Option<Child>>);

fn start_server(app: &tauri::AppHandle) -> Option<Child> {
    if cfg!(debug_assertions) {
        return None;
    }
    let dir = app.path().resource_dir().ok()?.join("server");
    let exe = dir.join(if cfg!(windows) { "liangjie-server.exe" } else { "liangjie-server" });
    if !exe.exists() {
        return None;
    }
    let mut command = Command::new(exe);
    command.current_dir(&dir);
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        const CREATE_NO_WINDOW: u32 = 0x0800_0000;
        command.creation_flags(CREATE_NO_WINDOW);
    }
    // If another copy of the server already holds the port, this one exits by
    // itself and the app uses the running one.
    command.spawn().ok()
}

fn stop_server(app: &tauri::AppHandle) {
    if let Some(state) = app.try_state::<ServerProcess>() {
        if let Ok(mut guard) = state.0.lock() {
            if let Some(mut child) = guard.take() {
                let _ = child.kill();
                let _ = child.wait();
            }
        }
    }
}

// The remembered sign-in token, kept in Windows Credential Manager ("LiangJie / sign-in").
const VAULT_SERVICE: &str = "LiangJie";
const VAULT_ACCOUNT: &str = "sign-in";

fn vault_entry() -> Result<keyring::Entry, String> {
    keyring::Entry::new(VAULT_SERVICE, VAULT_ACCOUNT).map_err(|e| e.to_string())
}

#[tauri::command]
fn token_get() -> Result<Option<String>, String> {
    match vault_entry()?.get_password() {
        Ok(token) => Ok(Some(token)),
        Err(keyring::Error::NoEntry) => Ok(None),
        Err(e) => Err(e.to_string()),
    }
}

#[tauri::command]
fn token_set(token: String) -> Result<(), String> {
    vault_entry()?.set_password(&token).map_err(|e| e.to_string())
}

#[tauri::command]
fn token_delete() -> Result<(), String> {
    match vault_entry()?.delete_credential() {
        Ok(()) | Err(keyring::Error::NoEntry) => Ok(()),
        Err(e) => Err(e.to_string()),
    }
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_opener::init())
        .invoke_handler(tauri::generate_handler![token_get, token_set, token_delete])
        .setup(|app| {
            let child = start_server(app.handle());
            app.manage(ServerProcess(Mutex::new(child)));
            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("error while building the LiangJie application")
        .run(|app, event| {
            if let RunEvent::Exit = event {
                stop_server(app);
            }
        });
}
