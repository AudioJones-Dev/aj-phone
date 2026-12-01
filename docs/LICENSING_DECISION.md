# PHŌNĒ — Runtime Licensing Decision & Misaki Evaluation (`Decision 006` / `ADR-003`)

**Date:** `2026-12-01`  
**Audit Scope:** Complete transitive runtime dependency chain of `services/speech-runtime` (`45` installed Python distributions), `apps/desktop` (React/Tauri 2), and downloaded Kokoro-82M weights.  
**Decision Status:** **Distribution Gate Open (`BLK-002`)** — cleared for private local testing; requires Misaki / Apache-2.0 G2P swap OR GPL-compatible runtime publication before closed-source binary distribution.

---

## 1. Complete Distributed Dependency Chain Audit (`services/speech-runtime`)

Audited via live `importlib.metadata` inspection of all `45` installed distributions in `services/speech-runtime/.venv` (Python `3.13.15`):

| Category | Packages | License | Distribution Impact |
|---|---|---|---|
| **Model Weights** (downloaded outside git) | `kokoro-v1.0.int8.onnx` (88.08 MB), `voices-v1.0.bin` (26.91 MB) | **Apache-2.0** | Permissive; preserve copyright & Apache-2.0 notice. Does **not** override runtime library licenses. |
| **Strong Copyleft (GPL-3.0)** | `phonemizer 3.6.0` (GPL-3.0), `espeakng-loader 0.2.4` (bundles `espeak-ng`, GPL-3.0) | **GPL-3.0** | **BLOCKER for closed-source binary distribution** bundling the Python speech runtime. Safe for private internal/personal workstation use. |
| **Weak Copyleft (LGPL-2.1 / MPL-2.0)** | `soundfile 0.14.0` (BSD-3-Clause Python wrapper bundling `libsndfile` **LGPL-2.1** DLL), `certifi 2026.11.20` (**MPL-2.0**) | **LGPL-2.1 / MPL-2.0** | Compatible with commercial distribution when dynamically linked / relinkable with notices preserved (note: PHŌNĒ only uses `soundfile` for optional `--out-wav` export and can replace it with Python stdlib `wave` to eliminate `libsndfile` entirely!). |
| **Permissive Runtime & Dev (40 packages)** | `kokoro-onnx 0.6.1` (MIT upstream; wheel metadata missing field), `onnxruntime 1.32.0` (MIT), `fastapi 0.165.0` (MIT), `uvicorn 0.55.0` (BSD-3-Clause), `pydantic 2.14.4` (MIT), `sounddevice 0.5.6` (MIT; PortAudio MIT), `numpy 2.5.5` (BSD-3-Clause), `starlette`, `httpx`, `websockets`, `flatbuffers` (Apache-2.0), `protobuf` (BSD-3-Clause), etc. | **MIT / BSD / Apache-2.0 / PSF-2.0** | Permissive; preserve attributions in `THIRD_PARTY_NOTICES.md`. |
| **Desktop & Client Packages** (`apps/desktop`, `packages/*`) | Tauri 2, React, Vite, Zod, `ureq`, `arboard`, `windows` | **MIT / Apache-2.0 / ISC** | Completely isolated from GPL-3.0 runtime over loopback HTTP/WebSocket (`ADR-002` / `ADR-003`). |

---

## 2. Evaluation of Apache-2.0 Replacement Candidates (Including Misaki)

### Candidate A — `hexgrad/misaki` (`misaki[en]`) + `kokoro-onnx` `is_phonemes=True`

| Criterion | Finding |
|---|---|
| **License** | **Apache-2.0** (authoritative Kokoro companion G2P by Hexgrad). |
| **Hidden Copyleft Trap Checked** | `misaki[en]` uses an Apache-2.0/MIT lexicon + `spacy` POS tagger for English, and **optionally** accepts a `fallback=EspeakFallback(...)` for out-of-vocabulary words. Running `G2P(trf=False, british=False, fallback=None)` with a deterministic Apache-2.0 rule/CMU fallback avoids `espeak-ng` completely! |
| **Integration Surface** | `kokoro-onnx` already accepts pre-computed IPA phonemes (`kokoro.create(phonemes, voice=..., is_phonemes=True)`), so `KokoroOnnxEngine` in `services/speech-runtime/src/phone_runtime/engine.py` can swap G2P cleanly without changing ONNX inference or weights. |
| **Language Coverage** | Strong American & British English (`en-us`, `en-gb`) without `espeak-ng`; non-English languages (Japanese `misaki[ja]`, Chinese `misaki[zh]`) have separate permissive dependencies, while European languages currently fall back to `espeak-ng`. |
| **Python 3.13 & Size Tradeoff** | `misaki[en]` depends on `spacy` + `en_core_web_sm` (~100–250 MB extra runtime weight) and requires verifying Python 3.13 wheel availability for `spacy`/`thinc`/`blis` on Windows x64. |

### Candidate B — Separate Open-Source `services/speech-runtime` Process Boundary

Publish `services/speech-runtime` under GPL-3.0-compatible source terms while keeping desktop shells, SDKs, and commercial ecosystem clients strictly across the loopback HTTP/WebSocket API boundary (`ADR-002`).

### Secondary Cleanup (Quick Win)
Replace `soundfile` (`libsndfile` LGPL-2.1) with Python stdlib `wave` for 16-bit PCM WAV export in `services/speech-runtime` during the pre-distribution pass so the entire non-G2P stack is 100% MIT/BSD/Apache-2.0.

---

## 3. Recommended Resolution Path (`BLK-002`)

1. **Private Operational Alpha (`v0.1.0-alpha.1`):** Proceed immediately on local workstation using existing verified `kokoro-onnx` runtime (`506.9–675.8 ms` warm E2E TTFA). Zero legal blocker for personal local use.
2. **Pre-Distribution Qualification Gate (`v0.1.0` Public Binary):**
   - Execute a bounded benchmark comparing **Misaki (`fallback=None` + deterministic OOV fallback)** vs current `phonemizer`/`espeak-ng` on:
     - English pronunciation quality (technical/code terms, acronyms, numbers, punctuation)
     - Cold/warm E2E TTFA latency & memory overhead
     - Windows Python 3.13 packaging footprint
   - Remove `soundfile` (`libsndfile`) in favor of stdlib `wave`.
   - Record owner sign-off choosing **Option 1 (Apache-2.0 Misaki G2P swap)** or **Option 2 (Open GPL-3.0 speech-runtime sidecar)** before cutting any public installer.
