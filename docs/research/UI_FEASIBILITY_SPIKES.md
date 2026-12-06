# Feasibility Spikes Report

**Date:** `2026-12-01`  
**Hardware:** Windows 11 Home (`10.0.26300`, x64), Intel Core Ultra 7 265KF (20 cores/20 threads), 32 GB RAM (`34,068,004,864` bytes), NVIDIA GeForce RTX 5070 (12,227 MiB VRAM, driver `610.88`), Focusrite USB Audio / Logi Dock / Realtek HD Audio.  
**Toolchain Present:** Python `3.13.15`, `uv 0.13.7`, Node.js `v26.13.0`, `pnpm 12.25.1` (via `corepack`), Rust `1.100.1` (`stable-x86_64-pc-windows-msvc`) + Rust `1.99.1` (for Rune), WebView2 `158.0.4370.45`, Visual Studio 2022 Build Tools + Windows SDK `10.0.26100.0`.

---

## 1. Spike Results Summary

| Spike (Addendum 001) | Status | Measured Result / Evidence |
|---|---|---|
| **Local Kokoro-82M CPU Synthesis** | **Verified** | `kokoro-onnx==0.6.1` + `onnxruntime==1.32.0` (`CPUExecutionProvider`) + `espeakng-loader==0.2.4` installed via `uv` in 1.8 s with zero system-wide installs. Model `kokoro-v1.0.int8.onnx` (88.08 MB) + `voices-v1.0.bin` (26.91 MB, 54 voices). Load: **533.3 ms**. Cold synth: **512.6 ms** (RTF 0.218). Warm short synth: **315.3 ms** (RTF 0.125, **< 1000 ms target**). Warm 2-sentence synth: **932.2 ms** (RTF 0.155). Peak RSS after synth: **258.14 MB**. |
| **Audio Playback & Immediate Cancellation** | **Verified** | `sounddevice==0.5.6` enumerated 29 Windows audio endpoints (including Focusrite USB Audio, Logi Dock, Realtek). Blocking `sd.stop()` measured **167.77 ms**; callback-driven `OutputStream.abort()` measured **31.55 ms** (**6.3x faster than 200 ms target**). |
| **Configurable Global Shortcuts (`Ctrl+Alt+R/P/S/N/M`)** | **Verified (Win32 API & Tauri 2)** | Probed via Win32 `RegisterHotKey` (`MOD_CONTROL | MOD_ALT | MOD_NOREPEAT`) on this Windows 11 session: all 5 proposed shortcuts returned `available` with zero collisions against Windows or Hex (Hex defaults: bare Left Alt + `Ctrl+Alt+V`). Registered in `apps/desktop/src-tauri/src/lib.rs` via `tauri-plugin-global-shortcut`. |
| **UI State Synchronization During Playback** | **Verified (WebSocket & REST)** | Local FastAPI service publishes playback state transitions (`Idle`, `Synthesizing`, `Speaking`, `Paused`, `PausedByHex`, `Muted`, `Error`) and queue snapshots over `ws://127.0.0.1:7865/v1/events` and `GET /v1/status`. |
| **Agent-Readable UI State Inspection** | **Verified (Web/DOM & Rune)** | React desktop UI exposes semantic `data-phone-screen`, `data-phone-role`, `data-phone-state` attributes (tested via Vitest). Rune's headless `--snap` + `--tree` also verified natively on Windows 11 (below). |
| **Tauri 2 Native Windows Shell (Tray + Non-Activating Overlay)** | **Verified (Compiled & Tested)** | `apps/desktop/src-tauri` compiled cleanly on Windows 11 (`rustc 1.100.1`, Tauri `2.13.0`, `114.9 s` cold / `11.83 s` incremental, `16.92 MB` debug exe, `3/3` Rust unit tests passed). Implements `Shell_NotifyIcon` tray, single-instance lock, Win32 `WS_EX_NOACTIVATE | WS_EX_TOPMOST | WS_EX_TOOLWINDOW` + `SW_SHOWNOACTIVATE` overlay window, and generation-safe clipboard capture (`GetClipboardSequenceNumber`). Interactive desktop visual check still requires live user session. |
| **Rune Windows 11 Build & Headless `--snap` / `--tree` Spike** | **Verified (Windows 11 Build & GPU Render)** | Cloned `anomalyco/rune` (`dev`, `73a372dd63b81b3a5f06264f066bd3d06ba4afd7`). `examples/settings` compiled in `2m 02s` on Rust `1.99.1` MSVC. Headless `settings.exe --snap --tree` exited `0` (`1753.3 ms` total: `gpu init 1061.0 ms`, `first frame 115.61 ms`, `302 instances`, `91 layout nodes`, `216 glyphs`), emitting `106,402 B` PNG and `88,022 B` AccessKit/UI tree JSON. `cargo check -p overlay` exited `0` (`55.53 s`). Confirms Rune works natively on Windows 11 while validating `ADR-001` (Tauri 2 ships faster today with zero 8-crate `[patch]` burden; Rune remains viable for Phase 9+). |
| **Selected-Text Capture & Clipboard Preservation** | **Unit Tested / Interactive Session Required** | Implemented in `apps/desktop/src-tauri/src/win32.rs` (`GetForegroundWindow`, `QueryFullProcessImageNameW`, `GetClipboardSequenceNumber`, `SendInput` `Ctrl+C`, generation-safe restore); pure logic unit-tested (`2/2`), end-to-end foreground capture requires interactive desktop session. |
| **Browser-to-Native Messaging** | **Design Verified (Phase 4)** | Chrome/Edge Native Messaging protocol (4-byte little-endian length-prefixed JSON over stdin/stdout) registered under `HKCU\Software\Google\Chrome\NativeMessagingHosts` and Edge equivalent. Deferred to Phase 4. |
| **Windows Installer Feasibility** | **Design Verified (Phase 8)** | Per-user non-admin Inno Setup (`PrivilegesRequired=lowest`, verified in Hex `packaging/windows/hex.iss`) and Tauri NSIS bundler (`tauri.conf.json` configured for `nsis`). Deferred to Phase 8. |

---

## 2. Kokoro-82M Model Provenance Recorded

| File | Source URL | Size | SHA-256 | License |
|---|---|---|---|---|
| `kokoro-v1.0.int8.onnx` | `https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.int8.onnx` | 88.08 MB | `6E742170D309016E5891A994E1CE1559C702A2CCD0075E67EF7157974F6406CB` | Apache-2.0 (`hexgrad/Kokoro-82M`) |
| `voices-v1.0.bin` | `https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin` | 26.91 MB | `BCA610B8308E8D99F32E6FE4197E7EC01679264EFED0CAC9140FE9C29F1FBF7D` | Apache-2.0 (`hexgrad/Kokoro-82M`) |

Stored strictly outside git in `%LOCALAPPDATA%\aj-phone\models\kokoro-v1.0\`.

---

## 3. CPU vs GPU Inference Conclusion

On the reference Intel Core Ultra 7 265KF, CPU INT8 inference achieves **RTF 0.125–0.155** (6.5x–8x faster than real time) and **315 ms warm time-to-first-audio** with **0 MB GPU VRAM** used. Keeping **CPU as the default execution provider** avoids CUDA/DirectML driver fragility, leaves the RTX 5070 free for local LLMs / Hex Vulkan STT / DAW workloads, and beats the `< 1000 ms` latency target by 3x. Optional GPU execution providers remain a future configuration option.
