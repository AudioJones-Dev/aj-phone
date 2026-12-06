# PHŌNĒ — Codex Desktop & CLI Integration Assessment (`Decision 004`)

**Date:** `2026-12-01`  
**Installed Local Codex Build:** `OpenAI.Codex_26.1120.6357.0_x64` (`%LOCALAPPDATA%\Programs\OpenAI\Codex\bin\codex.exe`)  
**Status:** Codex CLI / App Server JSONL pipe is **Live-runtime verified**; automatic capture from existing Codex Desktop GUI sessions remains **Unresolved / Investigating** (a newly discovered native `Stop` hook mechanism is ready for opt-in testing).

---

## 1. Honest Capability Breakdown

| Integration Path | Current Classification | Duplicate LLM Calls? | Mechanism & Verification Status |
|---|---|---|---|
| **Codex CLI JSONL Pipe** (`codex exec --json \| ajphone ingest codex-jsonl`) | **Live-runtime verified** | **Zero** | Verified live against `127.0.0.1:7865`: streaming deltas ignored, completed assistant message queued once, approval requests spoken verbatim at `high` priority. |
| **Codex App Server JSON-RPC** (`codex app-server`) | **Automated-test verified** | **Zero** | `adapt_codex_app_server_event` parses JSON-RPC `item/completed` and approval events cleanly (`test_adapters_phase6.py`). |
| **Codex `hooks.json` `Stop` Hook & `config.toml` `notify`** *(Newly Discovered)* | **Investigating** *(Candidate for Desktop + CLI)* | **Zero** | Local inspection of `%USERPROFILE%\.codex\config.toml` (read-only) confirmed `hooks = true` is enabled and Codex `26.1120` registers `session_start`, `session_end`, and **`stop`** hooks (`[hooks.state."codex@openai-codex:hooks/hooks.json:stop:0:0"]`) plus a top-level `notify` command array. This is the cleanest zero-LLM path for automatic Desktop + CLI completion playback, but has **not** yet been tested live against a Codex Desktop turn. |
| **Existing Interactive Codex Desktop Session (No Hook Installed)** | **Deferred / Unsupported** | N/A | Without installing an opt-in hook, PHŌNĒ does **not** inject into or scrape Codex Desktop's UI or SQLite state (`state_5.sqlite` / `logs_2.sqlite`). |
| **Manual Selected-Text Fallback (`Ctrl+Alt+R`)** | **Implemented** *(awaiting interactive test)* | **Zero** | Highlight any Codex Desktop response and press `Ctrl+Alt+R` to read aloud via PHŌNĒ with generation-safe clipboard restoration. |

---

## 2. Candidate Zero-LLM Codex Hook Path (Requires Explicit Owner Approval Before Editing `~/.codex/hooks.json`)

Do **not** auto-edit `%USERPROFILE%\.codex\hooks.json` or `config.toml`. When the owner approves testing Codex Desktop automatic capture:

1. Inspect the exact JSON payload Codex `26.1120` passes on `stdin` to a `Stop` hook by logging schema keys only (never storing private transcripts).
2. Add a thin `codex-hook` normalization path in `adapters.py` if its stdin schema differs from `claude-hook`.
3. Verify in a live Codex Desktop session that:
   - Completed turns are spoken **exactly once** (zero duplicate triggers with `notify`).
   - Streaming partials are ignored.
   - Zero extra model calls are triggered.

Until that live test passes, PHŌNĒ claims **Codex CLI / App Server JSONL integration + manual `Ctrl+Alt+R` fallback**, and explicitly does **not** claim universal automatic Codex Desktop integration.
