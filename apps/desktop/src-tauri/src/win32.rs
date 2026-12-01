//! Windows native helpers: non-activating overlay styling (`WS_EX_NOACTIVATE`,
//! pattern verified from `anomalyco/rune` `crates/rune/src/overlay.rs`) and
//! generation-safe selected-text capture with clipboard restoration (pattern
//! verified from `anomalyco/hex` `src/windows/paste.rs`).

use std::path::Path;

pub fn sanitize_process_name(full_path: &str) -> Option<String> {
    Path::new(full_path)
        .file_stem()
        .and_then(|s| s.to_str())
        .map(|s| s.to_ascii_lowercase())
        .filter(|s| !s.is_empty())
}

pub fn should_restore_clipboard(seq_before_copy: u32, seq_after_copy: u32, seq_now: u32) -> bool {
    seq_after_copy != seq_before_copy && seq_now == seq_after_copy
}

#[cfg(windows)]
mod platform {
    use super::{sanitize_process_name, should_restore_clipboard};
    use std::mem::size_of;
    use std::thread;
    use std::time::{Duration, Instant};
    use windows_sys::Win32::Foundation::{CloseHandle, HWND};
    use windows_sys::Win32::System::DataExchange::GetClipboardSequenceNumber;
    use windows_sys::Win32::System::Threading::{
        OpenProcess, QueryFullProcessImageNameW, PROCESS_QUERY_LIMITED_INFORMATION,
    };
    use windows_sys::Win32::UI::Input::KeyboardAndMouse::{
        SendInput, INPUT, INPUT_0, INPUT_KEYBOARD, KEYBDINPUT, KEYEVENTF_KEYUP, VK_C, VK_CONTROL,
    };
    use windows_sys::Win32::UI::WindowsAndMessaging::{
        GetForegroundWindow, GetWindowLongPtrW, GetWindowThreadProcessId, SetWindowLongPtrW,
        SetWindowPos, ShowWindow, GWL_EXSTYLE, HWND_TOPMOST, SWP_NOACTIVATE, SWP_NOMOVE,
        SWP_NOSIZE, SW_SHOWNOACTIVATE, WS_EX_NOACTIVATE, WS_EX_TOOLWINDOW, WS_EX_TOPMOST,
    };

    /// Configures an overlay HWND as a topmost tool window that never steals focus.
    pub fn apply_non_activating_overlay_style(hwnd_raw: isize) {
        let hwnd = hwnd_raw as HWND;
        unsafe {
            let ex = GetWindowLongPtrW(hwnd, GWL_EXSTYLE);
            let desired = ex
                | (WS_EX_NOACTIVATE as isize)
                | (WS_EX_TOPMOST as isize)
                | (WS_EX_TOOLWINDOW as isize);
            SetWindowLongPtrW(hwnd, GWL_EXSTYLE, desired);
            SetWindowPos(
                hwnd,
                HWND_TOPMOST,
                0,
                0,
                0,
                0,
                SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE,
            );
        }
    }

    pub fn show_overlay_no_activate(hwnd_raw: isize) {
        let hwnd = hwnd_raw as HWND;
        apply_non_activating_overlay_style(hwnd_raw);
        unsafe {
            ShowWindow(hwnd, SW_SHOWNOACTIVATE);
        }
    }

    pub fn foreground_app_name() -> Option<String> {
        unsafe {
            let hwnd = GetForegroundWindow();
            if hwnd.is_null() {
                return None;
            }
            let mut pid: u32 = 0;
            GetWindowThreadProcessId(hwnd, &mut pid);
            if pid == 0 {
                return None;
            }
            let handle = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, 0, pid);
            if handle.is_null() {
                return None;
            }
            let mut buf = [0u16; 1024];
            let mut len = buf.len() as u32;
            let ok = QueryFullProcessImageNameW(handle, 0, buf.as_mut_ptr(), &mut len);
            CloseHandle(handle);
            if ok == 0 || len == 0 {
                return None;
            }
            let path = String::from_utf16_lossy(&buf[..len as usize]);
            sanitize_process_name(&path)
        }
    }

    fn send_ctrl_c() {
        let key_input = |vk: u16, flags: u32| INPUT {
            r#type: INPUT_KEYBOARD,
            Anonymous: INPUT_0 {
                ki: KEYBDINPUT {
                    wVk: vk,
                    wScan: 0,
                    dwFlags: flags,
                    time: 0,
                    dwExtraInfo: 0,
                },
            },
        };
        let inputs = [
            key_input(VK_CONTROL, 0),
            key_input(VK_C, 0),
            key_input(VK_C, KEYEVENTF_KEYUP),
            key_input(VK_CONTROL, KEYEVENTF_KEYUP),
        ];
        unsafe {
            SendInput(
                inputs.len() as u32,
                inputs.as_ptr(),
                size_of::<INPUT>() as i32,
            );
        }
    }

    /// Captures selected text from the active foreground app via Ctrl+C while
    /// preserving the operator's prior clipboard text when generation-safe.
    pub fn capture_selected_text() -> Result<(String, Option<String>), String> {
        let app_name = foreground_app_name();
        let mut clipboard = arboard::Clipboard::new().map_err(|e| e.to_string())?;
        let previous_text = clipboard.get_text().ok();
        let seq_before = unsafe { GetClipboardSequenceNumber() };

        send_ctrl_c();

        let deadline = Instant::now() + Duration::from_millis(250);
        let mut seq_after = seq_before;
        while Instant::now() < deadline {
            seq_after = unsafe { GetClipboardSequenceNumber() };
            if seq_after != seq_before {
                break;
            }
            thread::sleep(Duration::from_millis(12));
        }

        let captured = clipboard
            .get_text()
            .map_err(|e| format!("failed to read clipboard: {e}"))?;

        if let Some(prev) = previous_text {
            let seq_now = unsafe { GetClipboardSequenceNumber() };
            if should_restore_clipboard(seq_before, seq_after, seq_now) {
                let _ = clipboard.set_text(prev);
            }
        }

        let trimmed = captured.trim().to_string();
        if trimmed.is_empty() {
            return Err("No selected text captured".into());
        }
        Ok((trimmed, app_name))
    }
}

#[cfg(windows)]
pub use platform::{
    apply_non_activating_overlay_style, capture_selected_text, show_overlay_no_activate,
};

#[cfg(not(windows))]
pub fn apply_non_activating_overlay_style(_hwnd_raw: isize) {}

#[cfg(not(windows))]
pub fn show_overlay_no_activate(_hwnd_raw: isize) {}

#[cfg(not(windows))]
pub fn capture_selected_text() -> Result<(String, Option<String>), String> {
    let mut clipboard = arboard::Clipboard::new().map_err(|e| e.to_string())?;
    let text = clipboard.get_text().map_err(|e| e.to_string())?;
    Ok((text, None))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn extracts_lowercase_process_stem() {
        assert_eq!(
            sanitize_process_name(r"C:\Program Files\Microsoft VS Code\Code.exe"),
            Some("code".into())
        );
        assert_eq!(sanitize_process_name(""), None);
    }

    #[test]
    fn restores_clipboard_only_when_unmodified_since_copy() {
        assert!(should_restore_clipboard(10, 11, 11));
        assert!(!should_restore_clipboard(10, 10, 10));
        assert!(!should_restore_clipboard(10, 11, 12));
    }
}
