use std::fs;
use std::net::TcpListener;
use std::path::{Path, PathBuf};
use std::process::{Child, Command, Stdio};
use std::sync::Mutex;
use std::time::{Duration, Instant};

use tauri::{Emitter, Manager, RunEvent, State};

struct SidecarState {
    child: Mutex<Option<Child>>,
    api_url: Mutex<String>,
}

fn find_free_port() -> u16 {
    TcpListener::bind("127.0.0.1:0")
        .expect("failed to bind ephemeral port")
        .local_addr()
        .expect("failed to read local addr")
        .port()
}

fn project_root() -> PathBuf {
    if cfg!(debug_assertions) {
        PathBuf::from(env!("CARGO_MANIFEST_DIR"))
            .parent()
            .expect("project root")
            .to_path_buf()
    } else {
        std::env::current_exe()
            .ok()
            .and_then(|p| p.parent().map(|d| d.to_path_buf()))
            .unwrap_or_else(|| PathBuf::from("."))
    }
}

fn resolve_python(project_root: &Path) -> PathBuf {
    let venv_python = project_root.join("backend/.venv/bin/python");
    if venv_python.exists() {
        return venv_python;
    }
    PathBuf::from("python3")
}

/// Dev: Python + run_sidecar.py. Release: bundled PyInstaller binary next to the app.
fn resolve_backend(project_root: &Path) -> Result<(PathBuf, Vec<String>), String> {
    if cfg!(debug_assertions) {
        let python = resolve_python(project_root);
        let script = project_root.join("backend/run_sidecar.py");
        if !script.exists() {
            return Err(format!(
                "No se encontró run_sidecar.py en {}",
                script.display()
            ));
        }
        return Ok((python, vec![script.to_string_lossy().into_owned()]));
    }

    let mut sidecar = std::env::current_exe()
        .map_err(|e| e.to_string())?
        .parent()
        .ok_or_else(|| "No se pudo resolver el directorio del ejecutable".to_string())?
        .to_path_buf();

    #[cfg(windows)]
    sidecar.push("micv-backend.exe");
    #[cfg(not(windows))]
    sidecar.push("micv-backend");

    if !sidecar.exists() {
        return Err(format!(
            "No se encontró el backend embebido en {}. Recompila con: npm run tauri:build",
            sidecar.display()
        ));
    }

    Ok((sidecar, Vec::new()))
}

fn wait_for_health(api_url: &str) -> Result<(), String> {
    let client = reqwest::blocking::Client::builder()
        .timeout(Duration::from_secs(2))
        .build()
        .map_err(|e| e.to_string())?;

    let health_url = format!("{api_url}/api/health");
    // PyInstaller cold start can be slow the first time.
    let deadline = Instant::now() + Duration::from_secs(90);

    while Instant::now() < deadline {
        if let Ok(resp) = client.get(&health_url).send() {
            if resp.status().is_success() {
                return Ok(());
            }
        }
        std::thread::sleep(Duration::from_millis(400));
    }

    Err("El backend no respondió a tiempo.".into())
}

fn spawn_sidecar(app: &tauri::App) -> Result<String, String> {
    let root = project_root();
    let (program, prefix_args) = resolve_backend(&root)?;

    let data_dir = app
        .path()
        .app_data_dir()
        .map_err(|e| e.to_string())?;
    fs::create_dir_all(&data_dir).map_err(|e| e.to_string())?;

    let port = find_free_port();
    let mut cmd = Command::new(&program);
    cmd.args(&prefix_args)
        .arg("--port")
        .arg(port.to_string())
        .arg("--data-dir")
        .arg(&data_dir)
        .stdout(Stdio::null())
        .stderr(Stdio::null());

    // Own process group so we can kill PyInstaller bootloader + child together.
    #[cfg(unix)]
    {
        use std::os::unix::process::CommandExt;
        unsafe {
            cmd.pre_exec(|| {
                libc::setpgid(0, 0);
                Ok(())
            });
        }
    }

    if cfg!(debug_assertions) {
        cmd.current_dir(&root);
    }

    let child = cmd.spawn().map_err(|e| {
        format!(
            "No se pudo iniciar el backend ({program}): {e}. \
             En desarrollo: ./scripts/setup.sh. En release: npm run build:sidecar",
            program = program.display()
        )
    })?;

    let api_url = format!("http://127.0.0.1:{port}");
    wait_for_health(&api_url)?;

    let state = app.state::<SidecarState>();
    *state.child.lock().unwrap() = Some(child);
    *state.api_url.lock().unwrap() = api_url.clone();

    Ok(api_url)
}

fn kill_sidecar(state: &SidecarState) {
    if let Some(mut child) = state.child.lock().unwrap().take() {
        #[cfg(unix)]
        {
            let pid = child.id() as i32;
            unsafe {
                // Kill entire process group (PyInstaller onefile spawns a child).
                libc::kill(-pid, libc::SIGTERM);
            }
            let _ = child.wait();
        }
        #[cfg(not(unix))]
        {
            let _ = child.kill();
            let _ = child.wait();
        }
    }
}

#[tauri::command]
fn get_api_url(state: State<SidecarState>) -> Result<String, String> {
    let url = state.api_url.lock().unwrap().clone();
    if url.is_empty() {
        return Err("Backend no disponible.".into());
    }
    Ok(url)
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let sidecar_state = SidecarState {
        child: Mutex::new(None),
        api_url: Mutex::new(String::new()),
    };

    let app = tauri::Builder::default()
        .plugin(tauri_plugin_dialog::init())
        .plugin(tauri_plugin_fs::init())
        .plugin(tauri_plugin_opener::init())
        .manage(sidecar_state)
        .setup(|app| {
            let api_url = spawn_sidecar(app)?;
            app.emit("backend-ready", api_url.clone())
                .map_err(|e| e.to_string())?;
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![get_api_url])
        .build(tauri::generate_context!())
        .expect("error while building tauri application");

    app.run(|app_handle, event| {
        if matches!(event, RunEvent::Exit) {
            let state = app_handle.state::<SidecarState>();
            kill_sidecar(&state);
        }
    });
}
