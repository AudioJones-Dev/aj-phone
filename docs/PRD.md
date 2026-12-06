# PHŌNĒ — Product Requirements Document (PRD)

**Product:** PHŌNĒ (φωνή) — *Give every agent a voice.*  
**Organization:** AJ Digital LLC  
**Version:** `0.1.0`  
**Target Platform:** Windows 11 x64 initially; cross-platform architecture  
**Status:** Authoritative Bootstrap Baseline (`2026-12-01`)

---

## 1. Problem & Vision

Modern AI engineering workflows involve multiple concurrent agents (Codex, Claude Code, Antigravity, Gemini, ChatGPT, ARO) producing long asynchronous responses, status updates, and human-in-the-loop approval prompts. While local speech-to-text tools like **Hex** solve human-to-computer voice input, operators still must visually monitor terminals, IDEs, and browser tabs to receive agent output.

**PHŌNĒ** is the complementary auditory output infrastructure: **Hex is the ears; PHŌNĒ is the voice.** It operates independently even when Hex is not installed, runs offline on local hardware using Kokoro-82M, consumes zero extra LLM tokens, and exposes a single speech gateway to desktop apps, browsers, CLIs, MCP servers, and SDKs.

## 2. Primary Use Cases

| ID | Use Case | Target Phase |
|---|---|---|
| **UC-001** | Hands-free AI engineering: dictate via Hex, hear agent responses via PHŌNĒ without staring at monitors | Phase 2–6 |
| **UC-002** | System-wide selected-text reading (`Ctrl+Alt+R`) with clipboard preservation | Phase 3 |
| **UC-003** | Automatic AI response reading from approved web/desktop apps with deduplication | Phase 4 & 6 |
| **UC-004** | Priority agent notifications (approvals, errors, completions) | Phase 2 & 5 |
| **UC-005** | Multi-agent voice identity (distinct Kokoro voice profiles per agent) | Phase 2 & 6 |
| **UC-006** | Long-form document/article reading with sentence-aware streaming & interruption | Phase 2–3 |
| **UC-007** | Third-party developer integration via REST API, CLI (`ajphone`), MCP, and JS/Python SDKs | Phase 2 & 5 |
| **UC-008** | Fully offline operation after local model provisioning | Phase 2 |
| **UC-009** | Bidirectional coordination with Hex (`PausedByHex` during dictation to prevent acoustic feedback) | Phase 7 |

## 3. Non-Goals (Explicit Boundaries)

- PHŌNĒ is **not** an AI reasoning engine or conversational voice bot.
- PHŌNĒ is **not** a replacement for Hex (speech-to-text).
- PHŌNĒ is **not** an autonomous execution system (it announces approval prompts but never approves actions).
- PHŌNĒ must **not** use continuous screenshots, OCR, or screen recording for default capture.
- PHŌNĒ must **not** introduce Kubernetes, Redis, cloud databases, hosted TTS by default, or mandatory accounts.

## 4. Functional Requirements Summary

- **FR-001 Manual Speech:** Global shortcut selected-text capture with clipboard preservation.
- **FR-002 Automatic Speech:** Opt-in per-application completed-response reading; skip user prompts, hidden reasoning, tool logs, and duplicates.
- **FR-003 Playback Controls:** Play, pause, resume, stop (`< 200 ms`), skip, replay, mute, volume, speed, voice, and output device selection.
- **FR-004 Priority Queue:** Priority levels (`critical > high > normal > low > deferred`), FIFO within equal priority, deduplication, TTL expiration, bounded depth, per-source throttling, cancellation, and engine-failure recovery.
- **FR-005 / FR-006 / FR-007 Profiles:** Configurable voice profiles, application profiles, and agent profiles (`atlas`, `codex`, `claude`, `elenchos`, `antigravity`, `gemini`, `aro`, custom).
- **FR-008 Deterministic Filtering:** `verbatim`, `conversational`, and `notifications` modes; deterministic stripping of Markdown syntax, fenced code blocks, raw JSON, stack traces, long file paths, URLs, hidden reasoning tags, and best-effort secret redaction. Approval prompts are never paraphrased.
- **FR-009 Long-Form Reading:** Sentence-aware chunking for progressive synthesis and mid-message interruption without corrupting queue state.
- **FR-010 Hex Coordination:** Cooperative observation of Hex's official `POST /control` `status` (`capture.state`, `meeting.state`) with manual fallback.
- **FR-011 Local Diagnostics:** Engine/model/adapter health, synthesis & cancellation latency, queue depth, dropped/failed counters, and audio device state — with zero private transcript retention by default.
