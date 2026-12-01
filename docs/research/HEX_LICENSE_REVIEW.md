# Hex License & Third-Party Dependency Review

**Reference Repository:** `https://github.com/anomalyco/hex`  
**Verified Commit SHA:** `024ccec21cdce9826c65718f65b52715f0aaa4fd` (`v3.5.2`, `2026-12-01`)  
**Audited Files:** `LICENSE`, `Cargo.toml`, `THIRD_PARTY_NOTICES.md`

---

## 1. Hex Core License (Verified)

- **License:** MIT License (`Cargo.toml` line 6: `license = "MIT"`, root `LICENSE` file).
- **Permissions:** Commercial use, modification, distribution, private use.
- **Conditions:** Copyright notice and MIT permission notice must be included in all copies or substantial portions of reused software.
- **Limitations:** Provided "AS IS", without warranty or liability.

## 2. Hex Third-Party Model & Asset Obligations (Verified)

From `THIRD_PARTY_NOTICES.md`:
- **Parakeet Ultra GGUF weights:** CC BY 4.0 (not shipped in repo; downloaded on demand). **Irrelevant to PHŌNĒ** (STT only).
- **Orukeet GGUF weights:** CC BY-SA 4.0 (ShareAlike applies to adapted model weights). **Irrelevant to PHŌNĒ** (do not bundle or depend on).
- **App icons, branding, audio feedback clips (`assets/`, `resources/audio/`, `app/`):** Must NOT be copied into PHŌNĒ (Mandate Section 3.3).

## 3. Notable Hex Runtime Dependency Licenses (Verified from `Cargo.toml`)

If PHŌNĒ later adapts specific Rust subsystems from Hex, these upstream licenses apply:
- `windows` / `windows-sys` (Microsoft): MIT OR Apache-2.0
- `arboard`: MIT OR Apache-2.0
- `cpal` / `rodio`: Apache-2.0 / MIT OR Apache-2.0
- `clap` / `serde` / `serde_json` / `tokio` / `tracing`: MIT OR Apache-2.0
- `rmcp`: MIT
- `rune` / `rune-kit` (`anomalyco/rune`): MIT (with bundled OFL-1.1 KaTeX fonts if `math` enabled and BSD-3-Clause Chromium cursors — see `RUNE_REFERENCE_ANALYSIS.md`)

## 4. PHŌNĒ Speech Model & Runtime License Review (Verified)

Separate from Hex, PHŌNĒ's own Kokoro-82M speech stack was audited:

| Component | Upstream Provenance | License | Distribution Obligations |
|---|---|---|---|
| **Kokoro-82M Weights** | `hexgrad/Kokoro-82M` / `onnx-community/Kokoro-82M-v1.0-ONNX` / `thewh1teagle/kokoro-onnx` `model-files-v1.0` | **Apache-2.0** | Commercial and private use permitted; preserve Apache-2.0 license & notice when redistributing. PHŌNĒ downloads models locally on user consent into `%LOCALAPPDATA%\aj-phone\models` and does NOT commit weights to git. |
| **`kokoro-onnx` (`0.6.1`)** | `github.com/thewh1teagle/kokoro-onnx` | **MIT** | Preserve MIT copyright/notice in `THIRD_PARTY_NOTICES.md`. |
| **`onnxruntime` (`1.32.0`)** | Microsoft ONNX Runtime | **MIT** | Preserve MIT notice. |
| **`phonemizer` (`3.6.0`)** | `bootphon/phonemizer` | **GPL-3.0-or-later** | **CRITICAL LICENSE FINDING (Verified!):** `kokoro-onnx` depends transitively on `phonemizer` (GPL-3.0) and `espeakng-loader` (bundling `espeak-ng`, GPL-3.0). |
| **`espeakng-loader` (`0.2.4`) / `espeak-ng`** | `espeak-ng` | **GPL-3.0** | **CRITICAL LICENSE FINDING:** Bundling `espeak-ng` / `phonemizer` inside a distributed binary triggers GPL-3.0 copyleft requirements for that combined process! |

### Critical License Mitigation Strategy for PHŌNĒ

Because `kokoro-onnx` currently pulls in `phonemizer` + `espeakng-loader` (GPL-3.0):
1. **Document transparently in `THIRD_PARTY_NOTICES.md` and `ADR-003-SPEECH-RUNTIME.md`.**
2. **Process isolation boundary (`ADR-002`):** Running the speech engine inside an isolated local service/sidecar process (`services/speech-runtime`) over HTTP/WebSocket keeps the PHŌNĒ desktop shell, browser extension, CLI, MCP server, and SDKs strictly separated from GPL-3.0 G2P dependencies.
3. **Production path for permissive-only distribution:** Replace `phonemizer`/`espeak-ng` with **Misaki** (`hexgrad/misaki`, Apache-2.0) or an Apache-2.0/MIT G2P lexicon (CMUdict + neural G2P) before commercial closed-source binary redistribution, or keep PHŌNĒ's speech sidecar open-source under GPL-compatible terms while downloading optional G2P backends at install time.
