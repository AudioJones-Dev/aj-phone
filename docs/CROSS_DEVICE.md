# PHŌNĒ — Cross-Device & Mobile Architecture (`CROSS_DEVICE.md`)

**Version:** `1.0`  
**Date:** `2026-12-01`  
**Governing ADR:** [ADR-004](adr/ADR-004-MOBILE-CROSS-DEVICE.md)

---

## 1. Architectural Separation (7 Strict Layers)

PHŌNĒ keeps one canonical architecture across Windows, Web, Android, and iOS by separating:

1. **Event Production:** Agents (Codex, Claude Code, Antigravity), Ecosystem services (AgentOps, ATLAS, AJ Digital OS, AJ Agent OS, ELENCHOS, KYVERNA/ARO), Browser extensions, OS share sheets.
2. **Event Transport:** Loopback HTTP/WebSocket on desktop (`127.0.0.1:7865`), encrypted paired tunnel (Tailscale / mTLS / authenticated relay) for desktop-to-mobile companion, minimal APNs/FCM wake envelopes for mobile alerts.
3. **Device Registration:** Authenticated device pairing with scoped, revocable per-device credentials (`POST /v1/devices/register`, `DELETE /v1/devices/{device_id}`).
4. **Device Routing:** Deterministic policy resolver evaluating delivery policy, Do Not Disturb, online status, and preferred device while enforcing cross-device claim deduplication.
5. **Speech Synthesis:** Local-first on the target device (Desktop: `kokoro-onnx` CPU; Mobile: `sherpa-onnx` Kokoro-82M with OS TTS fallback).
6. **Audio Playback:** Platform-native playback & Bluetooth/lock-screen media session (Desktop: `sounddevice` / WASAPI; Android: Media3; iOS: AVFoundation).
7. **Human Authorization:** Strictly **outside** PHŌNĒ. Consequential approvals are announced audibly by PHŌNĒ and executed exclusively inside the governing service (AgentOps, ATLAS, Codex, etc.).

---

## 2. Three Operating Modes

| Mode | Connectivity | Cloud / Clerk Required? | Typical Flow |
|---|---|---|---|
| **1. Standalone Local** | 100% Offline | No | Local shared text, documents, and notes synthesized directly on-device via Kokoro-82M (`sherpa-onnx` / `kokoro-onnx`) or OS TTS fallback. |
| **2. Desktop-Connected Companion** | Encrypted private LAN / Tailscale | No | Mobile pairs with operator's desktop gateway via scoped revocable token (QR/pairing code); desktop routes eligible events to mobile without exposing an unrestricted public endpoint. |
| **3. Ecosystem-Connected** | Encrypted TLS + Clerk + APNs/FCM | Yes (opt-in) | Consumes authorized ONTOS-aligned events from AgentOps, ATLAS, AJ Digital OS, AJ Agent OS, ELENCHOS, and KYVERNA/ARO; routes to desktop or mobile per delivery policy. |

---

## 3. Delivery Policies & Duplicate Speech Prevention

Every speech event may carry an optional `routing.delivery_policy`:

| Policy | Routing Behavior |
|---|---|
| `desktop_only` | Route only to online desktop devices; never wake mobile. |
| `mobile_only` | Route only to online/push-capable mobile devices; desktop skips local playback. |
| `preferred_device` | Route to the operator's currently active/preferred online device (or `target_device_id`); fall back to another online authorized device only if preferred is offline. |
| `all_authorized` | Fan out to all eligible online devices (subject to DND). |
| `critical_only` | Deliver only when `priority == "critical"` or `event_type in {"agent.approval_required", "system.alert"}`; suppress non-critical traffic. |
| `do_not_disturb` | Suppress all speech except explicitly authorized `critical` alerts if DND override is enabled; otherwise drop/defer silently. |

### Cross-Device Deduplication Protocol
- Every routed event computes a canonical `dedup_key` (explicit `routing.dedup_key` or `sha256(source_id | session_id | cleaned_text)`).
- When a device claims an event (`POST /v1/devices/{device_id}/claim`), the router records a TTL playback lease (`claimed_by: device_id`).
- Any sibling device attempting to speak the same `dedup_key` under non-`all_authorized` policy receives `already_claimed` and suppresses duplicate speech.

---

## 4. Push Notification Privacy Rule

APNs and FCM payloads MUST **never** include raw confidential assistant responses, source code, or transcripts. Minimal push payload schema:
```json
{
  "event_id": "evt_123456",
  "source_id": "atlas",
  "event_type": "agent.approval_required",
  "priority": "high",
  "title": "ATLAS · Approval required",
  "requires_fetch": true
}
```
The mobile client fetches the encrypted payload over an authenticated channel only when authorized and unlocked/active.
