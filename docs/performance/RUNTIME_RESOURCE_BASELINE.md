# PHŌNĒ — Runtime Resource Baseline (`WP-008`)

**Date:** `2026-12-01`  
**Host:** Windows 11 Home x64 (`10.0.26300`), Intel Core Ultra 7 265KF (20c), 32 GB RAM  
**Engine Configuration:** Kokoro-82M v1.0 INT8 ONNX CPU via `Kokoro.from_session` with `intra_op_num_threads=4`, `inter_op_num_threads=1`, `enable_cpu_mem_arena=False`, `enable_mem_pattern=False`, explicit PCM buffer release (`del synth` + `gc.collect()`).

## Before (INCIDENT-001 `OBS-005`) vs After (`WP-008` Remediated)

| Metric | Pre-Fix (`OBS-005` PID `72484`) | Post-Fix (`WP-008` Measured Soak) | Change |
|---|---|---|---|
| **Cold Startup RSS (Working Set)** | ~215.6 MB | **`209.79 MB`** (`boot: 1,705.5 ms`) | Stable |
| **Warm Idle RSS** | — | **`213.00 MB`** | Baseline established |
| **Peak Working Set Under Load** | **`935 MiB`** (`957,748 KB`) | **`225.16 MB`** (8 syntheses + 15-item flood) | **-76% reduction** |
| **Post-Soak Idle Recovery RSS** | Did not recover | **`217.98 MB`** | Flat, zero leak |
| **Private Memory (`PagefileUsage`)** | **`1,886 MB`** (`1.84 GiB`) | **`793.89 MB` -> `798.89 MB`** (`+5.0 MB` delta) | **-57% reduction** |
| **Worker Threads** | 20+ ONNX threads (`57.7 min` CPU) | **`3`–`4` threads** (`intra=4, inter=1`) | Strictly bounded |
| **Win32 Handle Count** | `375` | **`330`–`338`** | Zero handle growth |
| **Desktop Release Binary** | `11.12 MB` / `37.69 MB` RSS | **`11.24 MB`** / `~40 MB` RSS | Standalone (`custom-protocol`) |
| **Emergency Stop & Clear** | Not implemented | **`1.38 ms`** HTTP / `31.55 ms` audio abort | Passes `<200 ms` target |

## Enforced Queue & Synthesis Limits (`config.py`)

- `max_queue_size`: **`10`** pending events (reduced from `50`)
- `max_auto_text_chars`: **`900`** chars (~60s automatic speech; `agent.approval_required` exempt from truncation)
- `max_queued_text_bytes`: **`32 KiB`**
- `max_queued_duration_seconds`: **`120.0 s`**
- `per_session_rate_limit_per_minute`: **`12`** events/minute per session
