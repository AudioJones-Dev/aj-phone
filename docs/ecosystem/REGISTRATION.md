# PHŌNĒ — AJ Digital Ecosystem Registration (`WP-008`)

**Service ID:** `aj-phone`  
**Version:** `0.1.0`  
**Canonical Manifest:** `docs/ecosystem/SERVICE_MANIFEST.json`  
**Deployment Model:** Independently deployable local-first speech service (`http://127.0.0.1:7865`)

---

## 1. Architectural Boundary Within AJ Digital Ecosystem

PHŌNĒ is a **pure auditory communication utility**:
- **Consumes** authorized speech events and notifications from **AgentOps**, **ATLAS**, **KYVERNA**, **ELENCHOS**, **ONTOS**, Claude Code, Codex, Antigravity, browsers, and local SDKs.
- **Never acts as** an agent orchestrator, workflow engine, or approval authority.
- **Never executes** approvals, commands, or shell calls derived from spoken payloads (every payload is untrusted text).
- **Remains 100% independently deployable** — zero runtime dependency on AgentOps, ATLAS, KYVERNA, ELENCHOS, or cloud services.

---

## 2. Service Registration Summary

| Field | Value |
|---|---|
| **Service ID** | `aj-phone` |
| **Health Endpoint** | `GET http://127.0.0.1:7865/health` (unauthenticated, returns engine/model/state summary without leaking tokens or transcripts) |
| **API Contract** | `packages/event-contracts/openapi.json` (20 versioned paths) |
| **Event Schema** | `packages/event-contracts/schemas/speech-event.v1.json` |
| **Device Contract** | `packages/event-contracts/schemas/device-registration.v1.json` |
| **ONTOS Alignment** | Pinned consumer of `ontos:event` & `ontos:principal` (`v0.1.0`, validated against `AudioJones-Dev/ontos@7889752`) |
| **Authentication** | Local Bearer token (`%APPDATA%\aj-phone\local-pairing.json`) + per-device scoped revocable tokens |
| **MCP Endpoint** | Local stdio server (`ajphone mcp`, 9 tools) |

---

## 3. Integration Examples

### A. Claude Code `Stop` Hook (`~/.claude/settings.json`)

```json
{
  "hooks": {
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "uv --directory C:/Users/AJDigital/Documents/GitHub/aj-phone/services/speech-runtime run ajphone ingest claude-hook"
          }
        ]
      }
    ]
  }
}
```

### B. Codex App Server / CLI JSONL Stream

```powershell
# Pipe Codex JSON-RPC / JSONL events (ignores streaming deltas, speaks completed turns + high-priority approvals verbatim)
codex exec --json "Run test suite" | uv --directory services\speech-runtime run ajphone ingest codex-jsonl
```

### C. ONTOS CloudEvents 1.0 Envelope (`AgentOps` / `ATLAS` / `KYVERNA` / `ELENCHOS`)

```json
{
  "specversion": "1.0",
  "id": "0195f1a2-7c00-7000-8000-000000000001",
  "source": "urn:aj:atlas:runtime:primary",
  "type": "com.ajdigital.atlas.task.completed",
  "time": "2026-12-01T15:00:00Z",
  "classification": "internal",
  "data": {
    "summary": "ATLAS nightly audit completed with zero critical findings.",
    "priority": "normal"
  }
}
```

Ingest via CLI:
```powershell
Get-Content event.json | uv --directory services\speech-runtime run ajphone ingest ontos
```
*(Note: envelopes with `"classification": "restricted"` are suppressed by default unless explicitly opted in.)*

### D. Python SDK (`packages/sdk-python`)

```python
from ajphone import PhoneClient

client = PhoneClient.from_local_pairing()
client.speak(
    "KYVERNA policy gate requires human review in the control plane.",
    source_id="kyverna",
    priority="high",
)
```

### E. TypeScript / JavaScript SDK (`@ajdigital/phone-sdk`)

```ts
import { PhoneClient } from "@ajdigital/phone-sdk";

const phone = new PhoneClient({
  endpoint: "http://127.0.0.1:7865",
  token: process.env.PHONE_TOKEN!,
});

await phone.speak({
  source_id: "agentops",
  event_type: "agent.task.completed",
  priority: "normal",
  text: "AgentOps deployment verification passed.",
});
```

### F. MCP Server Registration (Claude / Antigravity / Cursor)

```json
{
  "mcpServers": {
    "aj-phone": {
      "command": "uv",
      "args": [
        "--directory",
        "C:/Users/AJDigital/Documents/GitHub/aj-phone/services/speech-runtime",
        "run",
        "ajphone",
        "mcp"
      ]
    }
  }
}
```

---

## 4. Compatibility & Known Limitations

1. **ONTOS Provisional Boundary:** `ontos:event` `v0.1.0` is currently marked `status: "proposed"` in `AudioJones-Dev/ontos`. PHŌNĒ pins `0.1.0` and maps both strict CloudEvents 1.0 (`specversion`, `source`, `type`, `classification`, `data`) and legacy internal event dicts without breaking callers.
2. **GPL-3.0 Isolation Boundary:** `kokoro-onnx` transitively pulls `phonemizer`/`espeakng-loader` (GPL-3.0), strictly isolated inside `services/speech-runtime` (`ADR-003`). Ecosystem clients talk exclusively over loopback HTTP/WebSocket/MCP and remain MIT-clean.
3. **No Automatic Codex Desktop Capture:** Codex CLI/App Server JSON-RPC works via `ajphone ingest codex-jsonl`; automatic attachment to an already-running Codex desktop GUI session is not exposed by Codex and is documented honestly as unsupported.
