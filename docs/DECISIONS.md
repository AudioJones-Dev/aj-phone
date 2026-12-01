# PHŌNĒ Architectural Decisions Log

| ID | Date | Title | Status | Summary |
|---|---|---|---|---|
| [ADR-001](adr/ADR-001-UI-FRAMEWORK.md) | 2026-12-01 | Desktop UI Framework & Interchangeable Shell | Accepted | Start with React + TypeScript + Vite (`apps/desktop`) with Tauri 2 native Windows shell planned for Phase 3; keep speech core UI-agnostic so a native Rune shell remains viable in Phase 9+. |
| [ADR-002](adr/ADR-002-SPEECH-CORE-BOUNDARY.md) | 2026-12-01 | Speech Core Boundary & Protocol Invariant | Accepted | All consumers (desktop UI, browser extension, CLI, MCP, SDKs) talk to one authenticated loopback HTTP/WebSocket gateway (`127.0.0.1:7865`) using versioned `schema_version = "1.0"` contracts. |
| [ADR-003](adr/ADR-003-SPEECH-RUNTIME.md) | 2026-12-01 | Speech Runtime & Kokoro-82M Inference | Accepted | Shared local Python/uv FastAPI service using `kokoro-onnx` + ONNX Runtime CPU INT8 (verified 315 ms warm latency, 31.5 ms cancel, 258 MB RSS) with process isolation for GPL-3.0 G2P (`espeakng-loader`) until Apache-2.0 Misaki G2P replaces it. |
| [ADR-004](adr/ADR-004-MOBILE-CROSS-DEVICE.md) | 2026-12-01 | Mobile & Cross-Device Architecture | Accepted | Extend PHŌNĒ to Android/iOS via React Native + Expo Dev Builds, `sherpa-onnx` (Apache-2.0) Kokoro + OS TTS fallback, Android Media3, iOS AVFoundation, optional Clerk/APNs/FCM for Mode 3, and unified cross-device routing/dedup over the existing speech core. |
| DEC-004 | 2026-12-01 | Windows Storage Layout | Accepted | Follow Hex's verified split: roaming user config/profiles in `%APPDATA%\aj-phone`, machine-local models/logs in `%LOCALAPPDATA%\aj-phone` (never committed to git). |
| DEC-005 | 2026-12-01 | Hex Bidirectional Coordination | Accepted | Keep Hex and PHŌNĒ independent; use Hex's official documented `%APPDATA%\hex\local-api.json` + `POST /control` `status` query (`capture.state`, `meeting.state`) in Cooperative mode only while PHŌNĒ is speaking. |
| DEC-006 | 2026-12-01 | Global Shortcut Defaults | Accepted | Verified `Ctrl+Alt+R/P/S/N/M` free of collisions on Windows 11 and non-overlapping with Hex (`Left Alt`, `Ctrl+Alt+V`). All bindings remain user-editable. |
