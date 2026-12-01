mod gateway;
mod win32;

use tauri::menu::{Menu, MenuItem, PredefinedMenuItem};
use tauri::tray::{MouseButton, MouseButtonState, TrayIconBuilder, TrayIconEvent};
use tauri::{AppHandle, Manager, WindowEvent};
use tauri_plugin_global_shortcut::{Code, GlobalShortcutExt, Modifiers, Shortcut, ShortcutState};

#[tauri::command]
fn get_gateway_bootstrap() -> gateway::GatewayBootstrap {
    gateway::load_gateway_bootstrap()
}

#[tauri::command]
fn show_overlay(app: AppHandle) -> Result<(), String> {
    let Some(win) = app.get_webview_window("overlay") else {
        return Err("overlay window not found".into());
    };
    #[cfg(windows)]
    if let Ok(hwnd) = win.hwnd() {
        win32::show_overlay_no_activate(hwnd.0 as isize);
        return Ok(());
    }
    win.show().map_err(|e| e.to_string())
}

#[tauri::command]
fn hide_overlay(app: AppHandle) -> Result<(), String> {
    let Some(win) = app.get_webview_window("overlay") else {
        return Err("overlay window not found".into());
    };
    win.hide().map_err(|e| e.to_string())
}

#[tauri::command]
fn trigger_selected_text_read() -> Result<(), String> {
    let (text, fg) = win32::capture_selected_text()?;
    gateway::speak_selected_text(&text, fg.as_deref())
}

fn focus_main_window(app: &AppHandle) {
    if let Some(win) = app.get_webview_window("main") {
        let _ = win.unminimize();
        let _ = win.show();
        let _ = win.set_focus();
    }
}

fn toggle_overlay_window(app: &AppHandle) {
    if let Some(win) = app.get_webview_window("overlay") {
        if win.is_visible().unwrap_or(false) {
            let _ = win.hide();
        } else {
            let _ = show_overlay(app.clone());
        }
    }
}

fn setup_tray(app: &tauri::App) -> tauri::Result<()> {
    let open = MenuItem::with_id(app, "open", "Open Control Center", true, None::<&str>)?;
    let overlay = MenuItem::with_id(app, "overlay", "Toggle Speech Overlay", true, None::<&str>)?;
    let sep1 = PredefinedMenuItem::separator(app)?;
    let mute = MenuItem::with_id(app, "mute", "Master Mute / Unmute (Ctrl+Alt+M)", true, None::<&str>)?;
    let stop_clear = MenuItem::with_id(app, "stop_clear", "Stop & Clear Queue (Ctrl+Alt+S)", true, None::<&str>)?;
    let disable_auto = MenuItem::with_id(app, "disable_auto", "Disable Automatic Reading (Manual Mode)", true, None::<&str>)?;
    let read_sel = MenuItem::with_id(app, "read", "Read Selected Text (Ctrl+Alt+R)", true, None::<&str>)?;
    let pause = MenuItem::with_id(app, "pause", "Pause / Resume (Ctrl+Alt+P)", true, None::<&str>)?;
    let sep2 = PredefinedMenuItem::separator(app)?;
    let shutdown_rt = MenuItem::with_id(app, "shutdown_runtime", "Shutdown Speech Runtime (127.0.0.1:7865)", true, None::<&str>)?;
    let quit = MenuItem::with_id(app, "quit", "Exit Desktop Shell (Keep Runtime)", true, None::<&str>)?;

    let menu = Menu::with_items(
        app,
        &[
            &open,
            &overlay,
            &sep1,
            &mute,
            &stop_clear,
            &disable_auto,
            &read_sel,
            &pause,
            &sep2,
            &shutdown_rt,
            &quit,
        ],
    )?;

    let mut builder = TrayIconBuilder::with_id("phone-tray")
        .menu(&menu)
        .tooltip("PHŌNĒ — Local Speech Infrastructure (Manual Mode Default)")
        .on_menu_event(|app, event| match event.id().as_ref() {
            "open" => focus_main_window(app),
            "overlay" => toggle_overlay_window(app),
            "read" => {
                std::thread::spawn(|| {
                    let _ = trigger_selected_text_read();
                });
            }
            "pause" => {
                std::thread::spawn(|| {
                    let _ = gateway::toggle_pause_or_resume();
                });
            }
            "stop_clear" => {
                std::thread::spawn(|| {
                    let _ = gateway::post_playback("stop-and-clear");
                });
            }
            "disable_auto" => {
                std::thread::spawn(|| {
                    let _ = gateway::disable_automatic_reading();
                });
            }
            "mute" => {
                std::thread::spawn(|| {
                    let _ = gateway::toggle_mute();
                });
            }
            "shutdown_runtime" => {
                std::thread::spawn(|| {
                    let _ = gateway::shutdown_runtime();
                });
                app.exit(0);
            }
            "quit" => app.exit(0),
            _ => {}
        })
        .on_tray_icon_event(|tray, event| {
            if let TrayIconEvent::Click {
                button: MouseButton::Left,
                button_state: MouseButtonState::Up,
                ..
            } = event
            {
                focus_main_window(tray.app_handle());
            }
        });

    if let Some(icon) = app.default_window_icon().cloned() {
        builder = builder.icon(icon);
    }
    builder.build(app)?;
    Ok(())
}

fn setup_shortcuts(app: &tauri::App) {
    let mods = Modifiers::CONTROL | Modifiers::ALT;
    let bindings = [
        (Shortcut::new(Some(mods), Code::KeyR), "read"),
        (Shortcut::new(Some(mods), Code::KeyP), "pause"),
        (Shortcut::new(Some(mods), Code::KeyS), "stop"),
        (Shortcut::new(Some(mods), Code::KeyN), "skip"),
        (Shortcut::new(Some(mods), Code::KeyM), "mute"),
    ];

    for (shortcut, action) in bindings {
        let act = action.to_string();
        let _ = app
            .global_shortcut()
            .on_shortcut(shortcut, move |_app, _shortcut, event| {
                if event.state() != ShortcutState::Pressed {
                    return;
                }
                let kind = act.clone();
                std::thread::spawn(move || match kind.as_str() {
                    "read" => {
                        let _ = trigger_selected_text_read();
                    }
                    "pause" => {
                        let _ = gateway::toggle_pause_or_resume();
                    }
                    "stop" => {
                        let _ = gateway::post_playback("stop-and-clear");
                    }
                    "skip" => {
                        let _ = gateway::post_playback("skip");
                    }
                    "mute" => {
                        let _ = gateway::toggle_mute();
                    }
                    _ => {}
                });
            });
    }
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_single_instance::init(|app, _args, _cwd| {
            focus_main_window(app);
        }))
        .plugin(tauri_plugin_global_shortcut::Builder::new().build())
        .setup(|app| {
            setup_tray(app)?;
            setup_shortcuts(app);
            if let Some(main_win) = app.get_webview_window("main") {
                let _ = main_win.center();
                let _ = main_win.show();
                let _ = main_win.set_focus();
            }
            #[cfg(windows)]
            if let Some(overlay) = app.get_webview_window("overlay") {
                if let Ok(hwnd) = overlay.hwnd() {
                    win32::apply_non_activating_overlay_style(hwnd.0 as isize);
                }
            }
            Ok(())
        })
        .on_window_event(|window, event| {
            // Hide main window to tray on close rather than killing the background utility.
            if window.label() == "main" {
                if let WindowEvent::CloseRequested { api, .. } = event {
                    let _ = window.hide();
                    api.prevent_close();
                }
            }
        })
        .invoke_handler(tauri::generate_handler![
            get_gateway_bootstrap,
            show_overlay,
            hide_overlay,
            trigger_selected_text_read
        ])
        .run(tauri::generate_context!())
        .expect("error while running PHŌNĒ desktop shell");
}
