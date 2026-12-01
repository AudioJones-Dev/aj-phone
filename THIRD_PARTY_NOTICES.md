# Third-Party Notices & Attribution Manifest

PHŌNĒ (AJ Digital LLC) preserves all required copyright notices and license obligations for referenced architectures, downloaded models, and runtime dependencies.

## 1. Architectural & Research References (No Source Copied in Bootstrap Wave)

- **Hex** (`https://github.com/anomalyco/hex`, audited at commit `024ccec21cdce9826c65718f65b52715f0aaa4fd`, `v3.5.2`) — MIT License, Copyright Anomaly Innovations, Inc. Used as architectural, CLI, local-API, per-user Windows installer layout, and UX reference only; no branding, icons, audio assets, or source files copied.
- **Rune** (`https://github.com/anomalyco/rune`, pinned at commit `73a372dd63b81b3a5f06264f066bd3d06ba4afd7`) — MIT License, Copyright (c) 2026 Anomaly. Referenced for Win32 overlay flags (`WS_EX_NOACTIVATE`) and agent-native verification, and consumed as a Cargo git dependency strictly inside the isolated feasibility prototype `prototypes/rune-desktop`.
- **sherpa-onnx** (`https://github.com/k2-fsa/sherpa-onnx`) — Apache License 2.0. Evaluated as the primary mobile on-device Kokoro-82M runtime candidate (`ADR-004`).
- **OpenMobileTTS** (`https://github.com/chrissotraidis/openmobiletts`) — Apache License 2.0. Audited as an Android `sherpa-onnx` + Kokoro architectural reference only.

## 2. Speech Models (Downloaded Locally on User Consent — Not Committed to Git)

- **Kokoro-82M v1.0 ONNX (`kokoro-v1.0.int8.onnx`, `voices-v1.0.bin`)**
  - Upstream model: `https://huggingface.co/hexgrad/Kokoro-82M` and `https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX`
  - ONNX release bundle: `https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0`
  - License: **Apache License 2.0**

## 3. Speech Runtime Key Dependencies (`services/speech-runtime`)

- **kokoro-onnx** (`0.6.1`) — MIT License (`https://github.com/thewh1teagle/kokoro-onnx`)
- **onnxruntime** (`1.32.0`) — MIT License (`https://github.com/microsoft/onnxruntime`)
- **FastAPI / Uvicorn / Pydantic** — MIT / BSD-3-Clause
- **sounddevice / soundfile / NumPy** — MIT / BSD-3-Clause
- **phonemizer** (`3.6.0`) & **espeakng-loader** (`0.2.4`, bundling `espeak-ng`) — **GNU General Public License v3.0 (GPL-3.0)**
  - *Compliance Note (`ADR-003`):* These G2P packages are isolated strictly inside the separate local `services/speech-runtime` process over loopback HTTP/WebSocket and are NOT linked into `apps/desktop` or client packages. Planned replacement with Apache-2.0 Misaki G2P is tracked prior to commercial binary distribution.

## 4. Frontend, Native Shell & Packaging Dependencies (`apps/desktop`, `prototypes/rune-desktop`, `packages/*`)

- **React, Vite, TypeScript, Vitest, Lucide React, Zod** — MIT / Apache-2.0 / ISC Licenses.
- **Tauri 2 (`tauri`, `tauri-plugin-global-shortcut`, `tauri-plugin-single-instance`), `ureq`, `arboard`, `serde`, `windows`** — MIT / Apache-2.0 Licenses.
- **Inno Setup 6 (`packaging/windows/ajphone.iss`)** — Inno Setup License (external installer compiler; not bundled in repository).
