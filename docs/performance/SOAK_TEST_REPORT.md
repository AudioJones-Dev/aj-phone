# PHŌNĒ — Controlled Resource Soak Test Report (`WP-008`)

**Date:** `2026-12-01`  
**Harness:** Isolated live `ajphone serve --port 7869` running real `kokoro-v1.0.int8.onnx` (`KokoroOnnxEngine` with bounded `SessionOptions`), zero global hooks active.

## Measured Soak Phases

| Phase | Mode / State | Queue | RSS (MB) | Private (MB) | Handles | Threads | Suppressed / Dropped |
|---|---|---|---|---|---|---|---|
| 1. Cold Startup | `manual` / `idle` | `0` | `209.79` | `793.89` | `254` | `3` | `0` / `0` |
| 2. Warm Idle (2s) | `manual` / `idle` | `0` | `213.00` | `794.34` | `330` | `3` | `0` / `0` |
| 3. After 8 Real Kokoro Syntheses | `manual` / `idle` | `0` | `219.92` | `798.37` | `338` | `4` | `1` / `0` |
| 4. After 15-Item Concurrent Flood | `focused` / `synthesizing` | `10` (capped) | `220.25` | `798.54` | `337` | `4` | `4` / `1` |
| 5. After `POST /v1/playback/stop-and-clear` (`1.38 ms`) | `focused` / `idle` | `0` (`10` cleared) | `220.47` | `798.58` | `337` | `4` | `4` / `1` |
| 6. After 5-Item Flood Under Master Mute | `focused` / `muted` | `0` (`5/5` suppressed) | `225.16` | `804.09` | `337` | `4` | `9` / `1` |
| 7. Post-Soak Idle Recovery (2.5s) | `manual` / `idle` | `0` | `217.98` | `798.89` | `338` | `4` | `9` / `1` |
| 8. Emergency Shutdown (`POST /v1/runtime/shutdown`) | Exited cleanly (`SIGTERM`, rc `15`) | `0` | `0` | `0` | `0` | `0` | — |

## Key Conclusions

1. **No Unbounded Memory Growth:** Across 8 full Kokoro ONNX syntheses + a 15-item queue flood + master-mute flood, RSS rose only `+8.2 MB` above cold startup (`209.79 -> 217.98 MB`) and private commit stayed flat within `+5.0 MB` (`793.89 -> 798.89 MB`).
2. **Synthesis Latency Tradeoff (Honest Note):** Disabling `enable_cpu_mem_arena` and capping `intra_op_num_threads=4` increased warm single-call synthesis on a 65-char sentence to **`1,380–1,580 ms`** (vs ~`315–675 ms` with 20 threads + arena). This intentionally prioritizes **bounded workstation memory & zero CPU storm** for INCIDENT-001 stability; tuning `intra_op_num_threads` (e.g. `6`–`8`) can be benchmarked post-acceptance if lower latency is desired.
3. **Queue & Rate Limits Enforced:** 15 rapid events queued `11` (1 active + `10` pending cap, `1,041 B` / `69.37 s`), dropped `1` overflow, and rate-limited `3` (`12/min/session`).
4. **Master Mute Zero Backlog:** `5/5` incoming events returned `("filtered", "master_muted")` with `queue_depth = 0`.
