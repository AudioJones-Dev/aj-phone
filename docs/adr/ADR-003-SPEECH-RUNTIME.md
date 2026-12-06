# ADR-003: Speech Runtime Architecture & Kokoro-82M Inference Strategy

- **Status:** Accepted
- **Date:** 2026-12-01
- **Decision Makers:** Architecture Review (Phase 0)
- **Related Documents:** `docs/research/UI_FEASIBILITY_SPIKES.md`, `docs/research/HEX_LICENSE_REVIEW.md`, `docs/adr/ADR-002-SPEECH-CORE-BOUNDARY.md`

## Context

Mandate Section 6.1 requires comparing three speech runtime architectures:
- **Option A:** Rust-native desktop application with a Python speech sidecar.
- **Option B:** Rust-native desktop application with embedded ONNX inference.
- **Option C:** Shared local service with desktop and browser clients.

## Evidence Evaluated

1. **Kokoro-82M G2P & ONNX Runtime Reality on Windows 11:**
   - Kokoro-82M requires IPA phoneme conversion matching its token vocabulary.
   - Embedded Rust ONNX (`ort` / `kokorox`) requires system-installed `espeak-ng` DLLs (not present on clean Windows 11) plus `onnxruntime.dll` C++ linking and a Rust toolchain (currently absent on this workstation).
   - Python (`3.13.15` + `uv 0.13.7`) with `kokoro-onnx==0.6.1`, `onnxruntime==1.32.0`, `espeakng-loader==0.2.4`, and `sounddevice==0.5.6` installed in 1.8 s with zero system-wide modifications and produced verified CPU INT8 benchmarks on Intel Core Ultra 7 265KF:
     - Model load: **533.3 ms** (`kokoro-v1.0.int8.onnx`, 88.08 MB, 54 voices)
     - Warm short synthesis: **315.3 ms** (RTF 0.125, **< 1000 ms target**)
     - Callback `OutputStream.abort()` cancellation: **31.55 ms** (**< 200 ms target**)
     - Peak working set memory: **258.14 MB**
2. **License Isolation Finding (`docs/research/HEX_LICENSE_REVIEW.md`):**
   - Kokoro-82M weights are **Apache-2.0** and `kokoro-onnx` is **MIT**, **but** `kokoro-onnx` transitively uses `phonemizer` (**GPL-3.0**) and `espeakng-loader` (**GPL-3.0**).
   - Isolating the speech runtime inside its own local service process (`services/speech-runtime`) maintains a clean process boundary from the desktop UI, browser extension, CLI, MCP server, and SDKs, and makes swapping the G2P backend to Apache-2.0 **Misaki** (`hexgrad/misaki`) or a future Rust-native engine strictly internal to one module.

## Decision

Adopt **Option C (Shared Local Speech Service)** implemented initially in **`services/speech-runtime` (Python 3.13 + `uv` + FastAPI + ONNX Runtime CPU + `kokoro-onnx` + `sounddevice`)** behind the versioned HTTP/WebSocket contract defined in `ADR-002`.

- **Default Inference Backend:** CPU (`CPUExecutionProvider`) with `kokoro-v1.0.int8.onnx` (Apache-2.0) stored in `%LOCALAPPDATA%\aj-phone\models\kokoro-v1.0\` and verified via SHA-256 checksums.
- **Fallback / Testing Engine:** Provide a deterministic `NullAudioSink` / `SyntheticTestEngine` strictly for unit tests (never presented as real Kokoro inference), while integration tests run against the actual local Kokoro-82M model.
- **Future Native Migration Path:** Once `rustc` is installed and an Apache-2.0 G2P implementation is validated in Rust, the gateway or inference engine can be migrated to Rust (`crates/phone-core`) transparently without breaking a single API, CLI, UI, SDK, or MCP consumer.

## Prohibited Infrastructure Confirmed Absent

Per Mandate Section 6.2, zero Kubernetes, Redis, cloud databases, hosted inference, user-account servers, vector databases, or extra LLM dependencies are introduced. All state is local (in-memory runtime state + local JSON/SQLite config in `%APPDATA%\aj-phone`).
