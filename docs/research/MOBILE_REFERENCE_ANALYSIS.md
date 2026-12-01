# Mobile Reference Implementations Analysis

**Date:** `2026-12-01`  
**Scope:** Evaluate `sherpa-onnx`, `openmobiletts`, `Hex` mobile, `Rune` mobile, and `Kokoro-82M` on Android and iOS for maturity, licensing, platform support, and model redistribution obligations.

---

## 1. Reference Comparison Matrix

| Reference | Source / Provenance | License | Platform Support | Maturity | Relevance to PHŌNĒ Mobile |
|---|---|---|---|---|---|
| **`k2-fsa/sherpa-onnx`** | `https://github.com/k2-fsa/sherpa-onnx` | **Apache-2.0** | Android (C++/JNI/Kotlin/Java), iOS (C++/Swift, CPU/CoreML), Windows, macOS, Linux | **Production-Mature** | **Primary Mobile Inference Candidate.** Native on-device Kokoro-82M ONNX execution without cloud calls; supports Android system TTS engine mode and clean React Native / Expo native module bridging. |
| **`chrissotraidis/openmobiletts`** | `https://github.com/chrissotraidis/openmobiletts` | **Apache-2.0** | Android implemented; iOS/iPadOS **Planned** | **Emerging (Android working)** | **Architectural Reference.** Validates running Kokoro-82M locally on Android via `sherpa-onnx` with a local HTTP/app architecture. Not adopted directly as a dependency because iOS is unbuilt and PHŌNĒ needs its own shared cross-device event/policy core. |
| **`anomalyco/hex` Mobile** | Cloned `024ccec21cdce9826c65718f65b52715f0aaa4fd` (`android/`, `ios/`) | **MIT** | Native Kotlin + Jetpack Compose (Android); Native Swift + Live Activities + Keyboard Extension (`ios/`) | **Production** | **Key Insight:** Anomaly built Hex's mobile apps in **native Kotlin/Swift**, NOT Rune, and enforces SHA-256 checksum verification for downloaded speech models (`android/app/build.gradle.kts`). Validates keeping PHŌNĒ's mobile UI shell independent of Rune. |
| **`anomalyco/rune` Mobile** | Cloned `73a372dd63b81b3a5f06264f066bd3d06ba4afd7` (`ANDROID.md`, `crates/rune/src/platform/android/`) | **MIT** | Android S1 `SurfaceView`/`ANativeWindow` JNI host; iOS `CAMetalLayer` embed | **Early / Experimental** | **Do Not Require for Mobile.** Lacks Gradle/Play Store packaging workflow, Media3/AVFoundation audio session integration, APNs/FCM push support, and Expo/Clerk ecosystem bindings. |
| **`hexgrad/Kokoro-82M`** | `https://huggingface.co/hexgrad/Kokoro-82M` | **Apache-2.0** | Cross-platform ONNX (`int8` ~88 MB + `voices` ~27 MB = ~115 MB) | **Production** | **Canonical Local Voice Model.** Small enough (~115 MB quantized) for on-demand download over Wi-Fi into app-private storage (never bundled inside App Store/Play Store base APK/IPA unless opt-in). |

---

## 2. Mobile Platform Constraints (Explicitly Verified)

1. **No Unrestricted Cross-Application Capture:** Neither Android nor iOS allows an ordinary app to silently scrape arbitrary third-party app text or chat transcripts. Mobile capture MUST use OS-sanctioned flows: Android Share Sheet (`ACTION_SEND`) / `ACTION_PROCESS_TEXT` selection menu, iOS Share Extension, clipboard opt-in read, document picker, or authorized ecosystem events (AgentOps / ATLAS / desktop gateway).
2. **Push Notifications Do NOT Guarantee Immediate Background Speech:**
   - **iOS:** Standard APNs notifications cannot reliably wake an app to start audible `AVAudioSession` playback in the background without an active audio session (and VoIP PushKit is strictly restricted by Apple to real CallKit voice calls).
   - **Android:** High-priority FCM wakes a foreground service only under Doze/OEM battery limits; audible playback requires a visible **Media3 `MediaSessionService`** foreground notification.
   - **Design Consequence:** Push notifications carry **minimal, privacy-safe alert metadata** (event ID, source/agent label, priority, approval flag — never confidential transcripts!) and trigger playback when the app is active, foregrounded, or holding an explicit user-started listening session.
3. **Model Redistribution & G2P Licensing:**
   - Kokoro-82M weights are **Apache-2.0** and `sherpa-onnx` is **Apache-2.0**.
   - Ensure mobile Kokoro builds use permissive lexicon/Misaki G2P or document any `espeak-ng` (GPL-3.0) data packaging requirements before App Store / Play Store distribution (Apple App Store TOS conflicts with GPL-3.0 static linking — **critical constraint for Phase 4–5 iOS builds!**).
