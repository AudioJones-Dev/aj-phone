# PHŌNĒ (φωνή)

**Universal local-first text-to-speech infrastructure for AI agents, desktop applications, and general computer interaction.**  
*Give every agent a voice.* — AJ Digital LLC

> **Hex is the ears. PHŌNĒ is the voice.** PHŌNĒ runs offline with Kokoro-82M ONNX, consumes zero additional LLM tokens, and works independently even when Hex is not installed.

## Architecture Highlights

- **Infrastructure first (`ADR-002`):** Shared authenticated loopback speech gateway (`127.0.0.1:7865`) with OpenAPI REST + WebSocket events.
- **Kokoro-82M local CPU synthesis (`ADR-003`):** Verified 315 ms warm synthesis latency (RTF 0.125), 31.5 ms audio cancellation latency, 54 built-in voices, zero GPU VRAM required by default.
- **Replaceable UI Shell (`ADR-001`):** Minimal, dark-mode-native Control Center & Floating Speech Overlay (`apps/desktop`) built over semantic design tokens (`packages/design-tokens`), ready for Tauri 2 native wrapping and future Rune native shells without rewriting speech core.
- **Privacy & Security by Default (`docs/SECURITY.md`):** Loopback-only binding, bearer pairing tokens with priority-escalation guards, DNS rebinding protection, best-effort secret redaction, and zero default transcript retention.

## Repository Layout

- `packages/event-contracts/` — Versioned Speech Event JSON Schema (`v1.0`), TypeScript types, and runtime validators.
- `packages/design-tokens/` — Semantic Dark/Light/System design tokens and accessibility contrast checks.
- `services/speech-runtime/` — Python (`uv`) FastAPI speech gateway, policy engine, deterministic content filter, TTL deduplicator, bounded priority scheduler, pure playback state machine, Kokoro-82M engine, SHA-256 model manager, `sounddevice` audio playback, and `ajphone` CLI.
- `apps/desktop/` — React + TypeScript Control Center and Floating Speech Overlay UI.
- `scripts/` — `ajphone.ps1` CLI & unified `ajphone check` engineering gate.
- `docs/` — Phase 0 Hex & Rune research, ADRs, PRD, SPEC, Architecture, Security, API, UX, Acceptance, Status, and Handoff.

## Quick Start (Windows 11)

```powershell
# 1. Verify environment & run full test suite
.\scripts\ajphone.ps1 check

# 2. Start the local speech runtime service (127.0.0.1:7865)
.\scripts\ajphone.ps1 serve

# 3. Speak via CLI (in another terminal)
.\scripts\ajphone.ps1 speak "PHŌNĒ local speech infrastructure is online."

# 4. Launch Desktop Control Center UI
corepack pnpm --filter @ajdigital/phone-desktop dev
```
