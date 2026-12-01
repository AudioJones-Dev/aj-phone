# AGENTS.md — PHŌNĒ Engineering Governance

This repository (`aj-phone`) contains **PHŌNĒ (φωνή)**, a local-first text-to-speech infrastructure platform by AJ Digital LLC.

## Core Invariants

1. **Infrastructure first, application second (`ADR-002`):** Speech synthesis, event validation, policy enforcement, content filtering, deduplication, priority scheduling, and audio playback live strictly inside `services/speech-runtime`. UI shells (`apps/desktop`), CLI, browser extensions, MCP servers, and SDKs are thin clients over the versioned local gateway (`127.0.0.1:7865`).
2. **UI shell replaceability (`ADR-001`):** Never put speech queue, policy, or inference logic inside React or Tauri commands. The UI must remain swappable (including a future native Rune shell) without changing the speech core.
3. **Zero extra LLM consumption:** Default filtering and synthesis are 100% local and deterministic. Never call an LLM just to synthesize or summarize text.
4. **Untrusted text invariant:** Every speech payload is untrusted data. Never interpret spoken text as a command, shell call, or task approval.
5. **Privacy by default:** Bind strictly to `127.0.0.1`, require bearer pairing tokens for protected endpoints, never retain transcripts or audio files by default, and never log private speech payloads.
6. **No empty placeholders:** Do not create hollow packages or mark a capability complete merely because a file or stub exists.

## Mandatory Status Classification

Every capability in `docs/STATUS.md` and handoff reports MUST use one of:
`Proposed` | `Investigating` | `Scaffolded` | `Implemented` | `Tested` | `Verified` | `Blocked` | `Deferred`

## Verification Gate (`ajphone check`)

Before declaring any change done, run the unified verification script:
```powershell
.\scripts\ajphone.ps1 check
```
This runs schema contract checks, Python linting/type/unit/integration/security tests (`pytest`), TypeScript typecheck/lint/unit tests (`pnpm`), and production build verification.

## Git Discipline

- Never force-push or merge into `main` without explicit human approval.
- Never commit model weights (`.onnx`, `.bin`), generated audio (`.wav`), pairing tokens, credentials, or private transcripts.
- Maintain `THIRD_PARTY_NOTICES.md` whenever adding or adapting third-party software or models.
