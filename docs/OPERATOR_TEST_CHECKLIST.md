# PHŌNĒ — Private Operational Testing & Operator Sign-Off Checklist (`Decision 003`)

**Release Candidate:** `v0.1.0-alpha.1` (Private Operational Qualification — **Feature Freeze Active**)  
**Branch:** `bootstrap/phone-foundation`  
**Important Boundary:** Passing automated checks (`49/49`) and synthetic live-daemon probes do **not** replace interactive human desktop verification. This checklist separates **Automated / Synthetic Pre-Checks** from **Human Operator Verification**.

---

## Measured Baseline (Pre-Operator Live Runtime Probe)

Measured live on Windows 11 (`10.0.26300`, Focusrite USB Audio, Kokoro-82M INT8 CPU):

| Metric | Measured Result | Scope |
|---|---|---|
| Cold daemon boot to `/health` | `1,730–2,632 ms` | Live `ajphone serve` |
| **True End-to-End Time-to-First-Audible-Speech** (`POST /v1/speak` -> filter -> queue -> Kokoro synth -> playback start) | **Cold:** `1,215.35 ms` · **Warm:** `506.87–675.83 ms` (`http_enqueue: 3.39–16.59 ms`) | Live HTTP + WS + `SoundDeviceAudioPlayer` |
| Warm Kokoro synthesis only | `315.3 ms` (RTF `0.125`) | Engine only |
| Playback cancellation (`POST /v1/playback/stop`) | `1.04–4.49 ms` HTTP / `31.55 ms` audio stream abort | Live audio stream |
| Speech runtime loaded RSS | `215.59 MB` | Live Python + ONNX Runtime |
| Tauri 2 release desktop binary (`aj-phone-desktop.exe`) | `11.12 MB` on disk / `37.69 MB` main-process RSS | Compiled release binary |
| Hex 3.5.2 observer polling overhead | `10.51 ms` p50 / `11.11 ms` p95 (`15.62 ms` CPU / 15 polls; `0` idle polling) | Live Hex PID `25992` port `57155` |

---

## Pre-Flight: Explicit Permission Gate

> **DO NOT** run steps 9, 10b, or 11 automatically without explicit owner approval — they modify global user harness files (`~/.claude/settings.json`, `~/.codex/hooks.json`) or Windows Chrome/Edge Native Messaging registry keys.

Start the local runtime in Terminal 1:
```powershell
uv --directory services\speech-runtime run ajphone serve
```

Launch the desktop app in Terminal 2 (or install per-user first via `.\packaging\windows\install-windows.ps1 -Action Install`):
```powershell
.\apps\desktop\src-tauri\target\release\aj-phone-desktop.exe
```

---

## Interactive 12-Item Operator Sign-Off Matrix

Mark each row `PASS` / `FAIL` / `DEFERRED` with observed notes during real daily operation:

| # | Test Scenario | Reproducible Operator Procedure | Automated Pre-Check Status | Operator Result | Observed Notes |
|---|---|---|---|---|---|
| **1** | **Application startup** | Launch `ajphone serve` then `aj-phone-desktop.exe`. Confirm Control Center opens in AJDS dark theme (`#080808`/`#E8FF5A`), auto-pairs via `%APPDATA%\aj-phone\local-pairing.json` (zero manual token paste), and displays `● Operational · kokoro-onnx`. | Live binary launch + CDP live-UI screenshot verified | `[ ] PASS / [ ] FAIL` | |
| **2** | **Local Kokoro speech synthesis** | Click **Speak** in Overview quick test. Confirm natural audible speech starts within ~1 s, voice switches cleanly on **Voices** tab (`default`, `coder`, `alerts`, `reviewer`), and **Stop** halts audio immediately. | Live E2E TTFA `506.9–675.8 ms` warm verified | `[ ] PASS / [ ] FAIL` | |
| **3** | **Bluetooth headset playback** | Pair/connect Bluetooth headset in Windows. Select headset in **Audio** tab (or set Windows default output). Trigger **Speak** and verify clean, glitch-free speech over Bluetooth (note HFP/A2DP profile behavior). | `16` audio devices enumerated; Bluetooth hardware not tested | `[ ] PASS / [ ] FAIL` | |
| **4** | **Audio device switching** | Switch output device between Focusrite / Speakers / Bluetooth headset in **Audio** tab; unplug/disconnect active device mid-session and confirm clean recovery/fallback without crashing `ajphone serve`. | `GET /v1/audio/devices` & `/v1/playback/settings` verified | `[ ] PASS / [ ] FAIL` | |
| **5** | **System tray controls** | Verify PHŌNĒ tray icon appears in Windows notification area. Right-click tray icon and verify **Show Control Center**, **Pause/Resume**, **Stop**, **Mute**, and **Quit** actions execute cleanly. | Compiled in `apps/desktop/src-tauri` (`tray-icon`); not GUI-clicked | `[ ] PASS / [ ] FAIL` | |
| **6** | **Global shortcuts** | While focused in VS Code / browser / terminal, press `Ctrl+Alt+P` (Pause/Resume), `Ctrl+Alt+S` (Stop), `Ctrl+Alt+N` (Skip), `Ctrl+Alt+M` (Mute). Confirm Floating HUD updates without stealing window focus (`WS_EX_NOACTIVATE`). | Registered in Tauri Rust code; not interactively pressed | `[ ] PASS / [ ] FAIL` | |
| **7** | **Selected-text reading** | Highlight a sentence in Notepad / VS Code / Codex Desktop / browser and press `Ctrl+Alt+R`. Confirm PHŌNĒ reads it aloud AND your previous clipboard contents are restored untouched. | Generation-safe clipboard restore unit-tested (`3/3` Rust tests) | `[ ] PASS / [ ] FAIL` | |
| **8** | **Hex recording coordination** | Start a long PHŌNĒ utterance, then activate **Hex 3.5.2** dictation (`Alt+Space` / configured Hex hotkey). Confirm: (a) PHŌNĒ pauses immediately, (b) stays paused while dictating, (c) PHŌNĒ audio is NOT captured as dictated text, (d) resumes per policy after dictation ends, (e) manual pause is NOT reversed by Hex, (f) rapid start/stop stays consistent. | Live Hex discovery (`10.51 ms` p50) + state-machine unit tests | `[ ] PASS / [ ] FAIL` | |
| **9** | **Claude Code `Stop` hook** *(Opt-in)* | With explicit approval, add the `Stop` hook snippet from `docs/ecosystem/REGISTRATION.md` to `~/.claude/settings.json`. Run a Claude Code turn and confirm the completed response is spoken **exactly once** with code blocks filtered. | Live `ajphone ingest claude-hook` + dedup verified | `[ ] PASS / [ ] FAIL` | |
| **10** | **Codex CLI response playback** | Run `codex exec --json "Summarize repository status in two sentences." \| uv --directory services\speech-runtime run ajphone ingest codex-jsonl`. Confirm streaming deltas are silent and only the completed response (plus any approval request verbatim) is spoken. *(Optional opt-in: test `~/.codex/hooks.json` `Stop` hook per `docs/CODEX_INTEGRATION_ASSESSMENT.md`.)* | Live `ajphone ingest codex-jsonl` verified | `[ ] PASS / [ ] FAIL` | |
| **11** | **Chrome & Edge extension installation** *(Opt-in)* | With explicit approval: (a) register Native Messaging manifest via `uv --directory services\speech-runtime run ajphone native-host --install-manifest`, (b) load unpacked `apps/browser-extension/dist` in `chrome://extensions` and `edge://extensions`, (c) confirm popup connects to `127.0.0.1:7865`. | Live `ajphone native-host` framed stdio & `403` origin guard verified | `[ ] PASS / [ ] FAIL` | |
| **12** | **ChatGPT Web automatic response reading** | Open `https://chatgpt.com` (and optionally `claude.ai` / `gemini.google.com`) with extension enabled for that domain. Send a prompt; verify completed assistant response is spoken once, streaming partial text is not re-read, password/banking tabs remain blocked, and selected-text context menu works. | Extension Vitest unit tests (`3/3`) only; live DOM unverified | `[ ] PASS / [ ] FAIL` | |

---

## Operator Sign-Off Summary

- **Operator:** `_______________________`
- **Date:** `_______________________`
- **Private Operational Alpha Verdict:** `[ ] Approved for daily private use` / `[ ] Issues logged below`
- **Blocking Issues Observed:** *(list here before advancing to public release qualification)*
