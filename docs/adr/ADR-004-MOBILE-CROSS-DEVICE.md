# ADR-004: Mobile & Cross-Device Architecture

- **Status:** Accepted
- **Date:** 2026-12-01
- **Decision Makers:** Architecture Amendment (Mobile & Cross-Device)
- **Related Documents:** [ADR-001](ADR-001-UI-FRAMEWORK.md), [ADR-002](ADR-002-SPEECH-CORE-BOUNDARY.md), [ADR-003](ADR-003-SPEECH-RUNTIME.md), [CROSS_DEVICE.md](../CROSS_DEVICE.md), [MOBILE_REFERENCE_ANALYSIS.md](../research/MOBILE_REFERENCE_ANALYSIS.md)

## Context

PHŌNĒ is expanding from a Windows 11 desktop utility into a device-independent auditory communication layer spanning Windows, web browsers, Android, and iOS across three operating modes:
1. **Standalone local speech synthesis** (offline on-device).
2. **Desktop-connected mobile companion** (paired encrypted channel with desktop gateway).
3. **Ecosystem-connected agent communication** (consuming authorized events from AgentOps, ATLAS, AJ Digital OS, AJ Agent OS, ELENCHOS, and KYVERNA/ARO).

The desktop implementation (`services/speech-runtime` + `apps/desktop` + `apps/desktop/src-tauri`) must NOT be restarted or duplicated.

## Decision

1. **Single Canonical Event & Device Contract (`packages/event-contracts`):**
   - Extend `SpeechEvent v1.0` with an optional, backward-compatible `routing` directive (`delivery_policy`, `target_device_id`, `origin_device_id`, `dedup_key`) plus a canonical `DeviceRegistration v1.0` schema (`device_id`, `platform`, `capabilities`, `preferred`, `dnd`, `scopes`).
   - Align envelope metadata (`source_id`, `agent_id`, `session_id`, `event_type`, `metadata.ontos_event_id`) with **ONTOS** event contracts without creating a competing orchestrator.
2. **Mobile Application Stack (Phases 3–5 of Mobile Sequence):**
   - **UI Shell:** **React Native + Expo Development Builds** sharing TypeScript contracts (`@ajdigital/phone-event-contracts`) and **AJDS / `@ajdigital/phone-design-tokens`** semantic tokens. Do **not** require Rune for mobile until mobile packaging, Media3/AVFoundation, and push maturity are verified.
   - **On-Device Speech Engine:** **`sherpa-onnx` (Apache-2.0)** running **Kokoro-82M (Apache-2.0)** via a thin Expo native module (Android JNI / iOS Swift), backed by **Native OS TTS fallback** (`TextToSpeech` / `AVSpeechSynthesizer`) before model download or under thermal/memory pressure. For iOS App Store compliance, mobile Kokoro MUST avoid GPL-3.0 `espeak-ng` static linking (use permissive lexicon/Misaki G2P).
   - **Audio & Lock-Screen Controls:** **Android Media3 (`MediaSessionService`)** and **iOS `AVFoundation` + `MPNowPlayingInfoCenter` / `MPRemoteCommandCenter`** for Bluetooth routing, audio focus/ducking, and lock-screen Play/Pause/Skip/Stop.
   - **Local State:** **SQLite** for paired device registry, voice profiles, and offline queue (zero default transcript retention).
   - **Auth & Remote Notifications (Mode 3 only):** **Clerk** for optional ecosystem user/device identity; **APNs / FCM** strictly for minimal, non-confidential wake/alert signals. Mode 1 (offline standalone) and Mode 2 (direct paired companion) require zero Clerk or cloud dependency.
3. **Cross-Device Duplicate Prevention:**
   - Central routing & claim-lease coordination (`services/speech-runtime/src/phone_runtime/devices.py`) evaluates delivery policies (`desktop_only`, `mobile_only`, `preferred_device`, `all_authorized`, `critical_only`, `do_not_disturb`) and tracks per-event playback claims so a single event is not spoken simultaneously on multiple devices unless explicitly configured as `all_authorized`.

## Consequences

- **Positive:** Zero disruption to the verified desktop vertical slice; one shared contract and policy engine across Windows, web, Android, and iOS; strict privacy and App Store license hygiene.
- **Negative:** Native Expo module bridging for `sherpa-onnx` + Media3/AVFoundation requires dedicated Android/iOS build environments (Xcode/macOS for Phase 5 iOS).
- **Mitigation:** Sequence Android feasibility prototype (Phase 3) and on-device Kokoro benchmark (Phase 4) before iOS (Phase 5).
