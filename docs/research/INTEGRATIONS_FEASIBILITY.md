# Target Application Integrations Feasibility (Codex, Claude Code, Browsers, Windows UIA)

**Date:** `2026-12-01`

---

## 1. Codex App Server Investigation (Mandate Section 9.4)

**Reference:** `https://learn.chatgpt.com/docs/app-server`

- **Protocol (Verified via public docs):** Bidirectional **JSON-RPC 2.0 over stdio (JSONL)** designed for embedding Codex into custom clients and IDE extensions.
- **Events & Approvals:**
  - Supports structured turn/item lifecycle events (`completed items`, `completed turns`, streaming deltas, and human-in-the-loop approval requests such as `item/commandExecution/requestApproval` with `approvalId`, `kind`, and command payload).
  - Clients must declare approval capability during initialization (`experimentalApi: true` / approval capability flags) to participate in approval workflows.
- **Critical Architectural Distinction (Mandate Section 9.4):**
  - **Custom Codex Clients (Managed App Server):** A custom client or orchestrator (e.g., ARO) spawns or connects to Codex App Server and forwards completed assistant turns + `agent.approval_required` events directly to PHŌNĒ's `/v1/speak` API or MCP tool with **zero duplicate model calls**.
  - **Existing Codex Desktop App Sessions:** **Do NOT assume App Server can attach to an already-running Codex desktop application session.** Existing desktop sessions are a separate integration surface (Phase 6: official extension/hook if exposed, or opt-in Windows UIA / explicit selected-text capture).
- **Approval Safety Invariant:** PHŌNĒ may *announce* `agent.approval_required` events verbatim at `high` priority, but must **never** send `allow`/`decline` replies back to Codex on the operator's behalf.

---

## 2. Claude Code Integration Investigation

- **Protocol (Verified via public docs):** Claude Code exposes official lifecycle hooks in `~/.claude/settings.json` and `.claude/settings.json`.
- **Key Hook (`Stop`):** Fires whenever Claude completes a turn and passes JSON via `stdin` containing:
  - `session_id`, `cwd`, `transcript_path`, and `last_assistant_message`.
- **Integration Path (Phase 6):** A zero-overhead command hook invokes `ajphone speak --source claude --mode conversational --stdin-claude-hook` (or posts directly to `http://127.0.0.1:7865/v1/speak` with a scoped local pairing token). Zero extra LLM calls, zero screen scraping.

---

## 3. Chromium Browser Extension (Chrome & Edge — Phase 4)

- **Transport:** Manifest V3 extension + Chrome/Edge **Native Messaging** (`HKCU\Software\Google\Chrome\NativeMessagingHosts\com.ajdigital.phone` and Edge equivalent).
- **Security Boundaries:**
  - Webpage JavaScript never sees PHŌNĒ tokens or native messaging ports (isolated content-script world -> background service worker -> native host -> loopback authenticated gateway).
  - Minimum host permissions; explicit operator toggle per domain (`chatgpt.com`, `claude.ai`, `gemini.google.com`).
  - Per-site DOM adapters isolated behind a common interface so a single site's DOM redesign degrades only that adapter.
  - Password fields (`input[type="password"]`) and editable form inputs are explicitly excluded from automatic capture.

---

## 4. Windows Desktop Capture & UI Automation (Phase 3 & Phase 6)

- **P0 Universal Capture (Selected Text):** Global shortcut (`Ctrl+Alt+R`) -> capture foreground app identity -> snapshot clipboard sequence number -> trigger `Ctrl+C` -> read selected text -> restore original clipboard -> submit `user.selected_text` event.
- **P1/P2 Accessibility (UIA):** Following Hex's verified `src/accessibility/uia.rs` design, any Windows UIA reader MUST run on an isolated COM MTA helper thread with `CUIAutomation8`, cached subtrees, a 2000 ms provider timeout, hard node/depth/deadline budgets, and strict password-control exclusion. Continuous screenshots and OCR are explicitly prohibited.
