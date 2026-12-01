# PHŌNĒ — Operator Emergency Controls Reference (`WP-005`)

You never need to hunt for or terminate a Python PID to silence PHŌNĒ. Every emergency control works deterministically with zero LLM calls:

| Action | Desktop Control Center | System Tray | Global Shortcut | CLI (`ajphone`) | Local API (`127.0.0.1:7865`) |
|---|---|---|---|---|---|
| **Stop & Clear Queue** | Header **Stop & Clear** button | **Stop & Clear Queue** | `Ctrl + Alt + S` | `ajphone stop --clear` | `POST /v1/playback/stop-and-clear` |
| **Stop Current Only** | Currently Speaking **Stop** | — | — | `ajphone stop` | `POST /v1/playback/stop` |
| **Master Mute / Unmute** | Header **Master Mute** button (turns solid `#FF4545` when muted) | **Master Mute / Unmute** | `Ctrl + Alt + M` | `ajphone mute` / `ajphone unmute` | `POST /v1/playback/settings {"muted": true}` |
| **Disable Auto Playback (Manual Mode)** | Header **Auto: OFF** or **Listening Modes -> Manual** | **Disable Automatic Reading** | — | `ajphone mode manual` | `POST /v1/mode {"listening_mode":"manual"}` |
| **Emergency Runtime Shutdown** | Tray **Shutdown Speech Runtime** | **Shutdown Speech Runtime** | — | `ajphone shutdown` | `POST /v1/runtime/shutdown` |

## Process Lifecycle Distinction

- **Closing the Control Center window (`X`):** Hides the window to the Windows System Tray so global shortcuts and manual reading remain ready.
- **Tray -> Exit Desktop Shell:** Exits `aj-phone-desktop.exe` while leaving `ajphone serve` running (if needed for CLI/hooks).
- **Tray -> Shutdown Speech Runtime (or `ajphone shutdown`):** Clears the queue, halts audio immediately, and cleanly terminates `ajphone serve` on port `7865`.
